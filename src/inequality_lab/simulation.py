"""Headless scheduler. Publish only reconciled economic boundaries."""

from dataclasses import dataclass
from enum import StrEnum
from math import fsum

import numpy as np

from .accounting import AccountingError, Ledger, reconcile
from .analytics import class_labels, concentration, gini, midranks
from .config import Scenario
from .markets import hire, plan, shop
from .rules import cash_draw, consumption_budget, dividend, propensity
from .state import State, initialize, seal
from .ownership import apply_claims, membership


class Stage(StrEnum):
    PLANNING = "planning"
    LABOR = "labor and payroll"
    SHOPPING = "shopping"
    DIVIDENDS = "dividends"
    RECONCILIATION = "reconciliation"
    MEASUREMENT = "measurement"


SCHEDULE = {
    Stage.PLANNING: (("Обновление ожиданий", "F-01"), ("Ценообразование", "F-02"),
                     ("План выпуска и вакансии", "L-01")),
    Stage.LABOR: (("Рынок труда", "L-02"), ("Производство и зарплаты", "F-03")),
    Stage.SHOPPING: (("Формирование бюджета", "H-03"), ("Рынок товаров", "G-01")),
    Stage.DIVIDENDS: (("Прибыль и дивиденды", "A-01"),),
    Stage.RECONCILIATION: (("Проверка инвариантов и фиксация балансов", "B-01"),),
    Stage.MEASUREMENT: (("Обновление оценки богатства", "A-02"), ("Классификация", "S-01"),
                        ("Макроэкономическая агрегация", "M-01")),
}


class PeriodError(RuntimeError):
    def __init__(self, month, stage, reason):
        self.month, self.stage = month, stage
        super().__init__(f"month {month}, {stage}: {reason}")


@dataclass(frozen=True, slots=True)
class Observation:
    summary: dict
    people: dict
    firms: dict


def _propensity(economy, state, opening_price):
    config = economy.scenario
    rule = config.behavior
    equity = state.firm_cash + state.prices * state.inventory
    wealth = state.household_cash + apply_claims(economy.ownership, equity)
    match rule.argument:
        case "wealth_rank":
            signal = midranks(wealth)
        case "real_wealth":
            signal = wealth / (opening_price / config.base_price)
        case "lagged_real_income":
            signal = np.zeros(config.households) if state.income is None else state.income / (opening_price / config.base_price)
        case "resilience":
            signal = state.household_cash / (opening_price * config.measurement.essentials)
    return propensity(rule, signal, economy.offsets)

def observe(economy, state, *, research=False):
    config = economy.scenario
    posted_mean = float(state.prices.mean())
    cpi = posted_mean / config.base_price
    stock_value = state.prices * state.inventory
    equity = state.firm_cash + stock_value
    adjusted_equity = state.firm_cash + config.measurement.stock_haircut * np.minimum(
        state.prices, config.base_price) * state.inventory
    claims = apply_claims(economy.ownership, equity)
    people = {
        "cash": state.household_cash,
        "wealth": state.household_cash + claims,
        "adjusted_wealth": state.household_cash + apply_claims(economy.ownership, adjusted_equity),
        "income": state.income,
        "employer": state.employer,
    }
    measurement = config.measurement
    key = measurement.classes.measure.replace("disposable_income", "income")
    resilience = state.household_cash / (posted_mean * measurement.essentials)
    criterion = resilience if key == "resilience" else people[key]
    if criterion is not None and key != "resilience":
        criterion = criterion / cpi
    relative, absolute = class_labels(criterion, measurement.classes)
    people.update(relative_class=relative, absolute_class=absolute, resilience=resilience)
    firms = {
        "cash": state.firm_cash, "inventory": state.inventory, "price": state.prices,
        "forecast": state.forecast, "first_requests": state.requests, "equity": equity,
        "capacity": economy.capacity, "productivity": economy.productivity,
        "employees": np.bincount(state.employer[state.employer >= 0], minlength=config.firms),
    }
    firms["size_class"] = np.searchsorted(measurement.size_cuts, firms["employees"], side="right")
    size_counts = np.bincount(firms["size_class"], minlength=3).tolist()
    group_count = len(measurement.classes.labels)
    summary = {
        "month": state.month, "cpi": cpi,
        "income_gini": None if state.income is None else gini(state.income),
        "cash_gini": gini(people["cash"]), "book_gini": gini(people["wealth"]),
        "adjusted_book_gini": gini(people["adjusted_wealth"]),
        "relative_class_counts": None if relative is None else np.bincount(relative, minlength=group_count).tolist(),
        "absolute_class_counts": None if absolute is None else np.bincount(absolute, minlength=group_count).tolist(),
        "firm_size_counts": size_counts,
        "median_real_book_wealth": float(np.median(people["wealth"]) / cpi),
        "median_real_income": None if state.income is None else float(np.median(state.income) / cpi),
        "cash_households": fsum(state.household_cash), "cash_firms": fsum(state.firm_cash),
        "inventory_value": fsum(stock_value),
    }
    if research:
        linked, owners, hhi = membership(economy.ownership, config.firms)
        people.update(claim_value=claims, firms_owned=linked)
        firms.update(owner_count=owners, ownership_hhi=hhi)
        summary.update(claim_gini=gini(claims), no_ownership_share=float(np.mean(linked == 0)),
                       mean_within_firm_ownership_hhi=float(hhi.mean()))
    return Observation(summary, people, firms)


def step(economy, opening, *, research=False):
    config = economy.scenario
    month = opening.month + 1
    stage = Stage.PLANNING
    try:
        planned = plan(economy, opening)
        stage = Stage.LABOR
        jobs = hire(economy, opening, planned)
        ledger = Ledger.open(opening)
        ledger.payroll_and_output(jobs.employees, jobs.employer[jobs.employees], jobs.wages, jobs.output)

        stage = Stage.SHOPPING
        previous_price = float(opening.prices.mean())
        tendency = _propensity(economy, opening, previous_price)
        wage_signal = ledger.wages
        old_cash = opening.household_cash
        spendable = ledger.household_cash
        if config.wage_timing == "after_shopping":
            wage_signal = opening.last_wages if opening.last_wages is not None else np.zeros(config.households)
            spendable = opening.household_cash
            old_cash = np.maximum(spendable - wage_signal, 0)
        draw = cash_draw(config.behavior.draw_rate, old_cash, config.behavior.buffer, previous_price)
        budget = consumption_budget(spendable, config.behavior.needs, previous_price, tendency, wage_signal, draw)
        requests, stockouts, repeat_orders, unspent = shop(economy, month, planned.prices, budget, ledger)

        stage = Stage.DIVIDENDS
        surplus_before_payout = planned.prices * jobs.output - ledger.payroll
        cash_margin = ledger.revenue - ledger.payroll
        distributions = dividend(economy.payout, surplus_before_payout, cash_margin,
                                 ledger.firm_cash, economy.reserve)
        ledger.dividends(distributions, economy.ownership, config.numerical.atol, config.numerical.rtol)

        stage = Stage.RECONCILIATION
        formation, gain, surplus, nominal, expenditure, income_gdp, residuals = reconcile(
            economy, opening, ledger, planned.prices, jobs.output)
        real = config.base_price * fsum(jobs.output)
        traded = fsum(ledger.sales)
        inactive = not len(jobs.employees) and not real and not traded
        income = ledger.wages + ledger.dividend_income
        close = seal(State(
            month, ledger.household_cash, ledger.firm_cash, ledger.inventory, planned.prices,
            planned.forecast, requests, planned.slots, jobs.vacant, jobs.employer,
            income=income, last_wages=ledger.wages, real_gdp=real,
            idle_streak=opening.idle_streak + 1 if inactive else 0,
            no_trade_streak=opening.no_trade_streak + 1 if not traded else 0,
        ))

        stage = Stage.MEASUREMENT
        observation = observe(economy, close, research=research)
        previous_cpi = previous_price / config.base_price
        old_employed = opening.employer >= 0
        changed = opening.employer != jobs.employer
        headcount = observation.firms["employees"]
        hhi, cr4 = concentration(ledger.revenue)
        observation.summary.update(
            gdp_nominal=nominal, gdp_real=real, gdp_expenditure=expenditure, gdp_income=income_gdp,
            real_growth=None if not opening.real_gdp else real / opening.real_gdp - 1,
            consumption=fsum(ledger.spending), inventory_formation=fsum(formation), inventory_holding_gain=fsum(gain),
            operating_surplus=fsum(surplus), wage_bill=fsum(ledger.wages), dividend_total=fsum(distributions),
            gdp_wage_share=fsum(ledger.wages) / nominal if nominal > 0 else None,
            inflation=observation.summary["cpi"] / previous_cpi - 1 if opening.month else None,
            employment=len(jobs.employees), unemployment=1 - len(jobs.employees) / config.households,
            mean_real_wage=fsum(jobs.wages) / len(jobs.employees) / observation.summary["cpi"] if len(jobs.employees) else None,
            labor_productivity=fsum(jobs.output) / len(jobs.employees) if len(jobs.employees) else None,
            hhi=hhi, cr4=cr4, output=fsum(jobs.output), traded_units=traded,
            unit_value=fsum(ledger.revenue) / traded if traded else None,
            blocked_payroll_slots=int(planned.blocked.sum()), blocked_payroll_firms=int(np.count_nonzero(planned.blocked)),
            firms_below_viability=int(planned.unviable.sum()), stranded_liquidity=fsum(opening.firm_cash[headcount == 0]),
            idle_capacity=fsum(economy.capacity - jobs.output), unsold_inventory=fsum(ledger.inventory),
            unmet_demand=fsum(unspent), first_stockouts=stockouts, repeat_orders=repeat_orders,
            stocked_firm_share=float(np.count_nonzero(ledger.inventory > config.numerical.atol) / config.firms),
            employment_turnover=float((old_employed & changed).sum() / old_employed.sum()) if old_employed.any() else None,
            hires_from_nonemployment=int(np.count_nonzero(~old_employed & (jobs.employer >= 0))),
            employer_switches=int(np.count_nonzero(old_employed & changed & (jobs.employer >= 0))),
            separations_to_nonemployment=int(np.count_nonzero(old_employed & (jobs.employer < 0))),
            renewed_contracts=jobs.renewals, economic_layoffs=jobs.layoffs,
            voluntary_searches=jobs.voluntary_attempts, unplaced_searchers=jobs.unmatched_searchers,
            unfilled_vacancies=int(jobs.vacant.sum()),
            price_floor_firms=int((planned.prices <= config.goods.price_min).sum()),
            price_ceiling_firms=int((planned.prices >= config.goods.price_max).sum()),
            no_trade=not bool(traded), inactive=inactive, no_trade_streak=close.no_trade_streak,
            idle_streak=close.idle_streak, mean_consumption_propensity=float(tendency.mean()),
            accounting_residuals=residuals,
        )
        observation.people.update(wages=ledger.wages, dividend_income=ledger.dividend_income,
                                  spending=ledger.spending, saving=income - ledger.spending)
        observation.firms.update(output=jobs.output, planned_output=planned.output, potential_output=jobs.potential,
                                 sales=ledger.sales, revenue=ledger.revenue, payroll=ledger.payroll,
                                 surplus=surplus, dividends=distributions)
        if research:
            full_demand_slots = np.minimum(config.households, np.ceil(
                economy.capacity / (economy.productivity * economy.skills.mean()))).astype(int)
            observation.summary.update(
                demand_slots=full_demand_slots.sum().item() - planned.requested.sum().item(),
                viability_slots=planned.requested[planned.unviable].sum().item(),
                desired_slots=planned.requested.sum().item(), posted_slots=planned.slots.sum().item(),
                capacity_utilization=fsum(jobs.output) / fsum(economy.capacity),
                dividend_gini=gini(ledger.dividend_income),
                mean_real_income=float(income.mean()) / observation.summary["cpi"],
                mean_real_book_wealth=float(observation.people["wealth"].mean()) / observation.summary["cpi"],
            )
            observation.firms.update(holding_gain=gain, requested_slots=planned.requested,
                                     funded_slots=planned.funded, posted_slots=planned.slots,
                                     viability_block=planned.unviable)
        return close, observation
    except (AccountingError, ArithmeticError, ValueError) as exc:
        raise PeriodError(month, stage, str(exc)) from exc


def _snapshot(observation):
    def values(data):
        return {key: None if array is None else array.tolist() for key, array in data.items()}
    return {"month": observation.summary["month"], "households": values(observation.people),
            "firms": values(observation.firms)}


@dataclass(frozen=True, slots=True)
class Result:
    configuration: str
    config_sha256: str
    periods: tuple[dict, ...]
    snapshots: tuple[dict, ...]
    tilt: float | None
    failure: dict | None

    @property
    def status(self):
        return "failed" if self.failure else "completed"


def run(config: Scenario, *, observe_month=None, keep_snapshots=True):
    snapshot, digest = config.snapshot()
    config = Scenario.model_validate_json(snapshot)
    economy, state, tilt = initialize(config)
    opening = observe(economy, state, research=observe_month is not None)
    periods = [opening.summary]
    snapshots = [_snapshot(opening)] if keep_snapshots else []
    failure = None
    if observe_month:
        observe_month(economy, opening)
    for month in range(1, config.months + 1):
        try:
            state, observation = (step(economy, state, research=True) if observe_month else step(economy, state))
        except PeriodError as exc:
            failure = {"month": exc.month, "stage": exc.stage, "message": str(exc)}
            break
        periods.append(observation.summary)
        if observe_month:
            observe_month(economy, observation)
        cadence = config.numerical.snapshot_every
        if keep_snapshots and (month == config.months or (cadence and month % cadence == 0)):
            snapshots.append(_snapshot(observation))
    if keep_snapshots and state.month != snapshots[-1]["month"]:
        snapshots.append(_snapshot(observation))
    return Result(snapshot, digest, tuple(periods), tuple(snapshots), tilt, failure)
