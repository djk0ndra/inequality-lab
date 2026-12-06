"""Paired 2³ design and within-seed contrasts for diagnostic experiments."""

from itertools import combinations, product
from math import fsum, sqrt

import numpy as np

from .config import Scenario
from .research import run_research
from .scenarios import paired

FACTORS = ("cash", "ownership", "consumption")
OUTCOMES = ("real_output", "real_consumption", "mean_employment", "median_real_wealth",
            "income_gini", "cash_gini", "book_gini")
CONTROLS = frozenset({
    "population.cash_gini_target", "ownership.family", "ownership.owner_fraction",
    "ownership.concentration", "behavior.anchors",
})
LEVELS = {
    "cash": {"−": .20, "+": .70},
    "ownership": {"−": "equal", "+": "concentrated"},
    "consumption": {"−": [[0., .8], [1., .8]], "+": [[0., .98], [1., .62]]},
}


def design(seed, households=1000, firms=10, months=36):
    base = Scenario(households=households, firms=firms, months=months,
                    population={"target_gini": None, "cash_gini_target": .20},
                    numerical={"seed": seed, "snapshot_every": 0})
    arms = {}
    for levels in product((-1, 1), repeat=3):
        c, a, b = levels
        code = "".join("+" if level == 1 else "−" for level in levels)
        arms[code] = {
            "population.cash_gini_target": LEVELS["cash"][code[0]],
            "ownership.family": LEVELS["ownership"][code[1]],
            "ownership.owner_fraction": .25 if a == 1 else 1.,
            "ownership.concentration": 1.4 if a == 1 else base.ownership.concentration,
            "behavior.anchors": LEVELS["consumption"][code[2]],
        }
    return paired(base, arms, CONTROLS)


def _diagnostic_run(config):
    configuration, digest = config.snapshot()
    try:
        result = run_research(config, individual=False)
    except ValueError as error:
        return dict(status="rejected", failure=str(error), outcomes={}, diagnostics={},
                    configuration_sha256=digest, configuration=configuration, opening=None)
    opening, *monthly = result["periods"]
    final = monthly[-1] if monthly else {}
    outcomes = {}
    if result["status"] == "completed":
        outcomes.update(
            real_output=fsum(p["gdp_real"] for p in monthly),
            real_consumption=fsum(p["consumption"] / p["cpi"] for p in monthly),
            mean_employment=fsum(p["employment"] for p in monthly) / len(monthly),
            median_real_wealth=final["median_real_book_wealth"],
            income_gini=final["income_gini"], cash_gini=final["cash_gini"], book_gini=final["book_gini"],
        )
    checks = ("cash", "goods", "gdp_expenditure", "gdp_income", "consolidated_wealth")
    diagnostics = dict(verified_months=len(monthly), inactive_months=sum(p["inactive"] for p in monthly),
                       no_trade_months=sum(p["no_trade"] for p in monthly),
                       max_no_trade=max((p["no_trade_streak"] for p in monthly), default=0),
                       max_idle=max((p["idle_streak"] for p in monthly), default=0),
                       cash_blocked=sum(p["blocked_payroll_slots"] for p in monthly),
                       unemployment_last=final.get("unemployment"),
                       residuals={key: max((p["accounting_residuals"][key] for p in monthly), default=None)
                                  for key in checks})
    return dict(status=result["status"], failure=result["failure"], opening=opening, outcomes=outcomes,
                diagnostics=diagnostics, configuration_sha256=digest, configuration=configuration)


def summarize(records):
    groups = {}
    for row in records:
        groups.setdefault(row["seed"], {})[row["arm"]] = row
    results = []
    all_arms = {"".join(levels) for levels in product("−+", repeat=3)}
    for outcome in OUTCOMES:
        blocks = [
            arms for arms in groups.values()
            if set(arms) == all_arms and all(r["status"] == "completed" and r["outcomes"].get(outcome) is not None
                                             for r in arms.values())
        ]
        for degree in (1, 2, 3):
            for positions in combinations(range(3), degree):
                values = [
                    fsum(float(np.prod([1 if name[i] == "+" else -1 for i in positions]))
                         * row["outcomes"][outcome] for name, row in block.items()) / 4
                    for block in blocks
                ]
                n = len(values)
                mean = None if not n else fsum(values) / n
                se = None if n < 2 else float(np.std(values, ddof=1) / sqrt(n))
                results.append(dict(outcome=outcome, contrast="×".join(FACTORS[i] for i in positions),
                                    blocks=n, mean=mean, mcse=se,
                                    ci95=None if se is None else [mean - 1.96 * se, mean + 1.96 * se],
                                    seed_range=None if not n else [min(values), max(values)]))
    return results


def experiment(count, master_seed, *, households=1000, firms=10, months=36, progress=None):
    if count < 1:
        raise ValueError("at least one independent seed is required")
    seeds = [int(seq.generate_state(1, dtype=np.uint64)[0])
             for seq in np.random.SeedSequence(master_seed).spawn(count)]
    rows = []
    for seed in seeds:
        for arm, config in design(seed, households, firms, months).items():
            rows.append(dict(seed=seed, arm=arm, **_diagnostic_run(config)))
            if progress:
                progress(len(rows), 8 * count)
    return dict(master_seed=master_seed, seeds=seeds, factors=list(FACTORS), levels=LEVELS,
                treatments=sorted(CONTROLS), results=rows, contrasts=summarize(rows),
                uncertainty="Normal approximation, estimate ± 1.96 within-seed Monte Carlo standard errors")
