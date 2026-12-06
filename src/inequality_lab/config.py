"""Immutable input schema and parameter descriptions shared by all clients."""

import json
from hashlib import sha256
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

INITIAL = "Initial conditions"
BEHAVIOR = "Behavioral coefficients"
LIMIT = "Institutional restrictions"
MEASURE = "Measurement conventions"
NUMERIC = "Numerical settings"


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)


def param(default, symbol, meaning, unit, rule, **bounds):
    return Field(
        default, description=meaning,
        json_schema_extra={"symbol": symbol, "unit": unit, "rule": rule},
        **bounds,
    )


class Profile(Frozen):
    family: Literal["constant", "uniform", "lognormal"] = param(
        "constant", "family", "Opening distribution family", "choice", "Draw once by firm ID")
    center: float = param(1.0, "c", "Constant or lognormal median", "attribute unit", "c exp(spread Z)")
    spread: float = param(.2, "σ", "Lognormal log spread", "fraction", "Draw multiplier", ge=0, le=4)
    low: float = param(0, "l", "Uniform minimum or lognormal lower clip", "attribute unit", "Draw support")
    high: float = param(2, "u", "Uniform maximum or lognormal upper clip", "attribute unit", "Draw support")

    @model_validator(mode="after")
    def valid_support(self):
        if self.low > self.high:
            raise ValueError("profile bounds must be ordered")
        if self.family == "lognormal" and not (0 < self.center and self.low <= self.center <= self.high):
            raise ValueError("lognormal median must be positive and within bounds")
        return self


def profile(center, low, high):
    return Profile(center=center, low=low, high=high)


class Business(Frozen):
    capacity: Profile = param(profile(1, .1, 3), "cap", "Relative monthly capacity", "N/F goods/month", "Caps output")
    productivity: Profile = param(profile(1, .1, 3), "A", "Output per effective worker", "goods/efficiency-month", "Multiplies effective labor")
    wage_multiplier: Profile = param(profile(1, .1, 3), "v", "Productivity-adjusted offer multiplier", "fraction", "Scales wage offer")
    liquidity_weight: Profile = param(profile(1, 0, 3), "l", "Relative share of initial firm liquidity", "weight", "Normalize over firms")
    payout: Profile = param(profile(.5, 0, 1), "d", "Dividend share", "fraction", "Multiplies distributable surplus")
    reserve: Profile = param(profile(0, 0, 100), "B", "Liquidity retained after payout", "CU", "Caps disbursement")
    demand_speed: Profile = param(profile(.30, 0, 1), "ρ", "Request smoothing speed", "fraction", "Weight on prior requests")
    price_pressure: Profile = param(profile(.025, 0, .2), "κ", "Capacity pressure price response", "fraction", "Log price gain")
    price_cost: Profile = param(profile(.15, 0, 1), "ξ", "Price response to wage costs", "fraction", "Log cost gap gain")

    @model_validator(mode="after")
    def valid_attributes(self):
        for key in type(self).model_fields:
            value = getattr(self, key)
            domain = (value.center,) if value.family == "constant" else (value.low, value.high)
            if min(domain) < 0 or max(domain) > 1e9:
                raise ValueError(f"{key} must be within [0, 1e9]")
            if key in {"capacity", "productivity", "wage_multiplier"} and min(domain) < .000001:
                raise ValueError(f"{key} must be at least 0.000001")
            if key in {"payout", "demand_speed", "price_pressure", "price_cost"} and max(domain) > 1:
                raise ValueError(f"{key} must be within [0, 1]")
        return self


class Population(Frozen):
    weight_family: Literal["uniform", "gamma", "lognormal", "pareto", "joined_tail"] = param(
        "lognormal", "family", "Cash weight distribution", "choice", "Draw positive base weights")
    log_spread: float = param(1., "σ", "Cash lognormal log spread", "fraction", "Initial draw", gt=0, le=6)
    uniform_low: float = param(.5, "a", "Cash uniform lower weight", "weight", "Initial draw", gt=0, le=1e6)
    uniform_high: float = param(1.5, "b", "Cash uniform upper weight", "weight", "Initial draw", gt=0, le=1e6)
    gamma_shape: float = param(2., "k", "Cash gamma shape", "fraction", "Initial draw", ge=.05, le=100)
    pareto_shape: float = param(2.5, "a", "Cash Pareto tail exponent", "fraction", "u exp(E/a)", ge=.05, le=100)
    tail_threshold: float = param(2., "u", "Cash Pareto minimum and join point", "weight", "Split body from tail", ge=.001, le=1e6)
    tail_mass: float = param(.1, "τ", "Joined distribution probability of Pareto tail", "fraction", "Mixture selection", ge=0, le=1)
    target_gini: float | None = param(.45, "G*", "Target initial book Gini. Null uses raw draws", "fraction", "Calibrate rank-preserving cash tilt", ge=0, lt=1)
    cash_gini_target: float | None = param(None, "G_M*", "Target initial household cash Gini",
                                          "fraction", "Calibrate cash independently of equity", ge=0, lt=1)
    fixed_book_wealth: tuple[float, ...] | None = param(
        None, "b_0*", "Fixed initial individual book wealth by household ID", "CU/person",
        "Derive cash as book wealth minus opening claims in a feasible matched intervention")
    skill_low: float = param(.8, "h_min", "Minimum worker efficiency", "efficiency", "Uniform skill draw", ge=.001, le=100)
    skill_high: float = param(1.2, "h_max", "Maximum worker efficiency", "efficiency", "Uniform skill draw", ge=.001, le=100)

    @model_validator(mode="after")
    def ordered(self):
        if self.skill_low > self.skill_high or self.uniform_low > self.uniform_high:
            raise ValueError("worker skill and cash weight bounds must be ordered")
        return self


class Ownership(Frozen):
    family: Literal["equal", "concentrated", "lognormal", "pareto", "custom"] = param(
        "equal", "A family", "Distribution of fixed firm shares", "choice", "Initialize normalized claim columns")
    owner_fraction: float = param(1., "π_A", "Eligible population share for generated ownership",
                                  "fraction", "Pool size is ceil(π_A N)", gt=0, le=1)
    min_owners: int | None = param(None, "k_min", "Minimum firm owners. Null uses the other bound or entire pool",
                                  "persons/firm", "Lower bound of owner count draw", ge=1, le=100000)
    max_owners: int | None = param(None, "k_max", "Maximum firm owners. Null uses the other bound or entire pool",
                                  "persons/firm", "Upper bound of owner count draw", ge=1, le=100000)
    concentration: float = param(2., "η_A", "Power on descending rank in concentrated portfolios",
                                 "fraction", "Weights are proportional to descending rank raised to −η_A", gt=0, le=12)
    log_spread: float = param(1., "σ_A", "Log spread of lognormal ownership weights",
                              "fraction", "Generate lognormal share weights", gt=0, le=6)
    pareto_shape: float = param(2., "α_A", "Pareto exponent of ownership weights",
                                "fraction", "Generate Pareto share weights", ge=.1, le=50)
    rank_target: float | None = param(None, "ρ_s*", "Target Spearman correlation between opening cash and book claims",
                                     "correlation", "Reassign anonymous portfolios by cash rank or check explicit owners", ge=-1, le=1)
    rank_tolerance: float = param(.01, "ε_ρ", "Tolerance for achieved ownership rank correlation",
                                  "correlation", "Reject unachieved target", ge=1e-8, le=.1)
    entries: tuple[tuple[int, int, float], ...] = param(
        (), "A_ij", "Custom ownership triples, zero-based household, firm and share",
        "IDs and fraction", "Verify complete fixed columns with nonnegative shares")

    @model_validator(mode="after")
    def valid_settings(self):
        if self.min_owners is not None and self.max_owners is not None and self.min_owners > self.max_owners:
            raise ValueError("minimum firm owners exceeds maximum")
        if self.family == "custom" and not self.entries:
            raise ValueError("custom ownership requires entries")
        if self.family != "custom" and self.entries:
            raise ValueError("custom entries require the custom ownership family")
        return self


class Behavior(Frozen):
    argument: Literal["wealth_rank", "real_wealth", "lagged_real_income", "resilience"] = param(
        "wealth_rank", "x", "Opening consumption signal", "signal-dependent", "Linear interpolation abscissa")
    anchors: tuple[tuple[float, float], ...] = param(
        ((0., .8), (1., .8)), "(x,y)", "Ordered consumption anchors", "signal unit and fraction", "Linear interpolation with constant tails")
    enabled: bool = param(True, "on", "Enable signal effect", "boolean", "Select curve or constant")
    constant: float = param(.8, "θ₀", "Spending fraction when curve is disabled", "fraction", "Multiply available wage income", ge=0, le=1)
    offset: float = param(.04, "ε", "Half-width of persistent individual deviation", "fraction", "Sample once, then clip propensity", ge=0, le=1)
    needs: float = param(0., "n_min", "Desired necessities floor", "goods/month", "Multiply by last basket price", ge=0, le=1e6)
    buffer: float = param(1., "buffer", "Cash reserve threshold for drawdown", "goods", "Multiply by last basket price", ge=0, le=1e6)
    draw_rate: float = param(.02, "δ_m", "Monthly draw from excess cash", "fraction", "Multiply cash above buffer", ge=0, le=1)

    @model_validator(mode="after")
    def ordered(self):
        if len(self.anchors) < 2:
            raise ValueError("a behavior curve needs at least two anchors")
        x, y = zip(*self.anchors, strict=True)
        if any(b <= a for a, b in zip(x, x[1:])) or min(x) < 0 or max(x) > 1e12:
            raise ValueError("behavior anchors must be ordered within the signal domain")
        if self.argument == "wealth_rank" and max(x) > 1:
            raise ValueError("rank anchors must be within [0,1]")
        if any(not 0 <= value <= 1 for value in y):
            raise ValueError("consumption anchor ordinates must be within [0,1]")
        return self


class Labor(Frozen):
    wage: float = param(10., "w₀", "Base wage", "CU/efficiency-month", "Base of firm's wage offer", gt=0, le=1e6)
    reservation: float = param(8., "r", "Reservation wage", "CU/contract", "Accept only offers at or above it", ge=0, le=1e6)
    tightness_gain: float = param(.04, "γ", "Wage response to vacancies", "fraction", "Multiply prior unfilled fraction", ge=0, le=1)
    search: float = param(1., "s", "Search probability when unplaced", "fraction", "Random matching participation", ge=0, le=1)
    retention: float = param(0., "r_c", "Incumbent renewal probability", "fraction", "Funded renewal lottery", ge=0, le=1)
    voluntary_search: float = param(0., "s_v", "Probability incumbent leaves to search", "fraction", "Before renewal lottery", ge=0, le=1)
    sample: int = param(3, "k_L", "Employers sampled per round", "firms", "Sample available vacancies", ge=1, le=32)
    rounds: int = param(3, "R_L", "Labor matching rounds", "rounds", "Maximum attempts", ge=1, le=32)


class Goods(Frozen):
    sample: int = param(3, "k_G", "Sellers sampled per round", "firms", "Sample offers", ge=1, le=32)
    rounds: int = param(3, "R_G", "Goods matching rounds", "rounds", "Maximum attempts", ge=1, le=32)
    price_sensitivity: float = param(2., "β", "Buyer relative price sensitivity", "fraction", "Log probability weights", ge=0, le=100)
    price_min: float = param(1., "p_min", "Price floor", "CU/good", "Clip posted price", ge=.000001, le=1e6)
    price_max: float = param(120., "p_max", "Price ceiling", "CU/good", "Clip posted price", ge=.000001, le=1e6)
    markup: float = param(.2, "μ", "Cost reference markup", "fraction", "Scale wage cost target", gt=-1, le=100)
    stock_months: float = param(.15, "ν", "Target goods inventory", "months of expected demand", "Stock target = νe", ge=0, le=12)


Measure = Literal["wealth", "cash", "adjusted_wealth", "income", "disposable_income", "resilience"]
DEFAULT_LABELS = ("Vulnerable", "Working", "Lower middle", "Upper middle", "Affluent", "Elite")
THRESHOLDS = {
    "wealth": (25., 60., 100., 180., 400.),
    "adjusted_wealth": (25., 60., 100., 180., 400.),
    "cash": (10., 40., 80., 150., 350.),
    "income": (2., 5., 9., 15., 30.),
    "disposable_income": (2., 5., 9., 15., 30.),
    "resilience": (1., 2., 4., 8., 16.),
}


class Classes(Frozen):
    measure: Measure = param("wealth", "m", "Class criterion", "choice", "Select measured closing variable")
    labels: tuple[str, ...] = param(DEFAULT_LABELS, "labels", "Distinct ordered analytical names", "text", "Label consecutive bins")
    percentiles: tuple[float, ...] = param((.2, .5, .75, .9, .99), "q", "Relative interior cuts", "fraction", "Bin midranks in [0,1]")
    thresholds: tuple[float, ...] = param(THRESHOLDS["wealth"], "b", "Absolute interior cuts", "base CU or months", "Bin levels in criterion units")

    @model_validator(mode="after")
    def validate_cuts(self):
        cleaner = tuple(label.strip() for label in self.labels)
        if not cleaner or not all(cleaner) or len(set(cleaner)) != len(cleaner):
            raise ValueError("class labels must be nonblank and distinct")
        for cuts in (self.percentiles, self.thresholds):
            if len(cuts) != len(cleaner) - 1 or any(a >= b for a, b in zip(cuts, cuts[1:])):
                raise ValueError("each cut set must increase and have one fewer cut than labels")
        if any(not 0 < x < 1 for x in self.percentiles) or any(x < 0 for x in self.thresholds):
            raise ValueError("class cuts fall outside the criterion domain")
        return self


def class_preset(count: int, measure: Measure = "wealth") -> Classes:
    if count == 6:
        return Classes(measure=measure, thresholds=THRESHOLDS[measure])
    if count not in (3, 5, 10):
        raise ValueError("class presets are available for 3, 5, 6 and 10 groups")
    cuts = tuple(i / count for i in range(1, count))
    # Scale evenly around the reference midpoint in the selected measure.
    middle = THRESHOLDS[measure][2]
    return Classes(measure=measure, labels=tuple(f"Group {i + 1}" for i in range(count)),
                   percentiles=cuts, thresholds=tuple(2 * middle * cut for cut in cuts))


class Measurement(Frozen):
    classes: Classes = param(Classes(), "classes", "Analytical social stratification", "group", "Compute two independent class labels")
    essentials: float = param(1., "g_e", "Reference essential monthly basket", "goods/month", "Scale cash resilience signal and series", gt=0, le=1e6)
    stock_haircut: float = param(.5, "a_I", "Fraction of lower inventory valuation retained", "fraction", "Alternative inventory wealth only", ge=0, le=1)
    size_cuts: tuple[int, int] = param((10, 50), "L_cut", "Medium and large employment thresholds", "workers", "Group firms by realized employment")

    @model_validator(mode="after")
    def ordered(self):
        if not 0 < self.size_cuts[0] < self.size_cuts[1]:
            raise ValueError("firm size cuts must be positive and increasing")
        return self


class Numerical(Frozen):
    seed: int = param(42, "seed", "Master random seed", "integer", "Initialize keyed streams", ge=0, lt=2**64)
    snapshot_every: int = param(12, "Δs", "Individual snapshot interval. Zero retains boundaries only", "month", "Store opening, periodic and final distributions", ge=0, le=10000)
    gini_tolerance: float = param(.0001, "ε_G", "Initial Gini calibration tolerance", "fraction", "Reject infeasible or inaccurate targets", ge=1e-10, le=.01)
    atol: float = param(1e-9, "ε_a", "Absolute accounting tolerance", "CU or goods", "Validate residual by unit", gt=0, le=1e-6)
    rtol: float = param(1e-12, "ε_r", "Relative accounting tolerance", "fraction", "Scale reconciliation residual", gt=0, le=1e-9)


class Scenario(Frozen):
    schema_version: Literal[2] = param(2, "v_cfg", "Scenario schema version", "version",
                                      "Migrate Phase 1 snapshots to equal ownership")
    households: int = param(1000, "N", "Number of working adults", "person", "Fixed labor force", ge=1, le=100000)
    firms: int = param(10, "F", "Number of firms", "firm", "Fixed seller count", ge=1, le=10000)
    months: int = param(36, "T", "Run horizon", "month", "Number of verified steps", ge=1, le=10000)
    cash_per_person: float = param(100., "M/N", "Endowed settlement tokens per person", "CU/person", "Initialize conserved cash M", ge=0, le=1e9)
    firm_cash_share: float = param(.1, "φ", "Initial share of cash allotted to firms", "fraction", "Split money into household and firm envelopes", ge=0, le=1)
    base_price: float = param(12., "p₀", "Initial posted price and volume reference price", "CU/good", "Initialize offers and real output index", gt=0, le=1e6)
    initial_utilization: float = param(.70, "u₀", "Starting forecast as share of capacity", "fraction", "Initialize forecast e", ge=0, le=1)
    wage_timing: Literal["before_shopping", "after_shopping"] = param(
        "before_shopping", "lag_w", "When wages become spendable", "choice", "Earmark current wages in delay variant")
    population: Population = Population()
    ownership: Ownership = Ownership()
    business: Business = Business()
    behavior: Behavior = Behavior()
    labor: Labor = Labor()
    goods: Goods = Goods()
    measurement: Measurement = Measurement()
    numerical: Numerical = Numerical()

    @model_validator(mode="before")
    @classmethod
    def migrate(cls, value):
        if isinstance(value, dict) and value.get("schema_version") == 1:
            value = value | {"schema_version": 2}
        return value

    @model_validator(mode="after")
    def consistency(self):
        if not self.goods.price_min <= self.base_price <= self.goods.price_max:
            raise ValueError("initial price must be within posted price bounds")
        target = self.population.target_gini
        cash_target = self.population.cash_gini_target
        fixed = self.population.fixed_book_wealth
        if sum(value is not None for value in (target, cash_target, fixed)) > 1:
            raise ValueError("choose only one initialization target: book Gini, cash Gini or fixed individual wealth")
        if fixed is not None and (len(fixed) != self.households or any(value < 0 for value in fixed)):
            raise ValueError("fixed individual wealth needs one nonnegative value per household")
        if cash_target is not None and (not self.cash_per_person or self.firm_cash_share == 1
                                        or cash_target > (self.households - 1) / self.households):
            raise ValueError("initial cash Gini target infeasible with given cash")
        if target is not None and (not self.cash_per_person or target > (self.households - 1) / self.households):
            raise ValueError("initial book Gini target infeasible for the endowed population")
        ownership = self.ownership
        equal_all = (ownership.family == "equal" and ownership.owner_fraction == 1
                     and ownership.min_owners is None and ownership.max_owners is None)
        if target is not None and equal_all and target > (1 - self.firm_cash_share) * (self.households - 1) / self.households:
            raise ValueError("initial book Gini target infeasible with given cash and equal claims")
        if ownership.rank_target is not None and fixed is not None:
            raise ValueError("choose fixed individual wealth or a separate rank target")
        return self

    def snapshot(self) -> tuple[str, str]:
        encoded = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return encoded, sha256(encoded.encode()).hexdigest()
