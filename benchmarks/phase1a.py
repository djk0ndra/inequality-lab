"""Reproduce the Phase 1A controlled runs and isolated process measurements."""

import argparse
import json
import resource
import subprocess
import sys
from pathlib import Path
from statistics import mean, median
from time import perf_counter

from inequality_lab.__main__ import provenance, write_new
from inequality_lab.config import Scenario
from inequality_lab.scenarios import paired
from inequality_lab.simulation import run


def summarize(config):
    result = run(config)
    months = result.periods[1:]
    summary = {
        "status": result.status, "failure": result.failure, "configuration_sha256": result.config_sha256,
        "configuration": json.loads(result.configuration),
        "opening": {k: result.periods[0][k] for k in ("cash_gini", "book_gini", "adjusted_book_gini")},
        "verified_months": len(months),
    }
    if not months:
        return summary
    totals = ("blocked_payroll_slots", "economic_layoffs", "renewed_contracts", "voluntary_searches")
    means = ("unemployment", "idle_capacity", "unmet_demand", "stranded_liquidity",
             "unsold_inventory", "price_floor_firms", "price_ceiling_firms")
    turnovers = [period["employment_turnover"] for period in months if period["employment_turnover"] is not None]
    summary.update(
        cumulative_real_gdp=sum(m["gdp_real"] for m in months),
        cumulative_output=sum(m["output"] for m in months),
        cumulative_consumption=sum(m["consumption"] for m in months),
        mean_turnover=mean(turnovers) if turnovers else None,
        maxima={key: max(period["accounting_residuals"][key] for period in months)
                for key in months[0]["accounting_residuals"]},
        totals={key: sum(period[key] for period in months) for key in totals},
        means={key: mean(period[key] for period in months) for key in means},
        final={key: months[-1][key] for key in (
            "gdp_real", "gdp_nominal", "inflation", "unemployment", "income_gini", "cash_gini",
            "book_gini", "adjusted_book_gini", "hhi", "cpi", "firm_size_counts")},
        inactive_months=sum(period["inactive"] for period in months),
        no_trade_months=sum(period["no_trade"] for period in months),
        longest_no_trade=max(period["no_trade_streak"] for period in months),
    )
    return summary


def benchmarks():
    samples = {}
    for n, f, months, repetitions in ((1000, 10, 36, 3), (10000, 100, 36, 3),
                                       (10000, 100, 360, 1), (100000, 100, 36, 1)):
        trials = []
        for _ in range(repetitions):
            child = subprocess.run([sys.executable, __file__, "--worker", str(n), str(f), str(months)],
                                   capture_output=True, check=True, text=True)
            trials.append(json.loads(child.stdout))
        samples[f"{n}x{f}x{months}"] = {
            "trials": trials, "median_seconds": median(t["seconds"] for t in trials),
            "max_peak_rss_bytes": max(t["peak_rss_bytes"] for t in trials),
        }
    return samples


ARMS = {
    "baseline": {},
    "gini_020": {"population.target_gini": .20},
    "gini_075": {"population.target_gini": .75},
    "retention": {"labor.retention": .95, "labor.voluntary_search": .05},
    "firm_cash_005": {"firm_cash_share": .05},
    "firm_cash_020": {"firm_cash_share": .20},
    "no_firm_cash": {"firm_cash_share": 0.},
    "forecast_025": {"initial_utilization": .25},
    "forecast_095": {"initial_utilization": .95},
    "no_initial_forecast": {"initial_utilization": 0.},
    "price_008": {"base_price": 8.},
    "price_016": {"base_price": 16.},
    "wage_delay": {"wage_timing": "after_shopping"},
    "fixed_prices": {"business.price_pressure.center": 0., "business.price_cost.center": 0.},
    "heterogeneous": {
        "business.capacity.family": "uniform", "business.capacity.low": .75, "business.capacity.high": 1.25,
        "business.productivity.family": "uniform", "business.productivity.low": .8, "business.productivity.high": 1.2,
        "business.wage_multiplier.family": "uniform", "business.wage_multiplier.low": .85, "business.wage_multiplier.high": 1.15,
        "business.liquidity_weight.family": "uniform", "business.liquidity_weight.low": .50, "business.liquidity_weight.high": 1.50,
        "business.payout.family": "uniform", "business.payout.low": .25, "business.payout.high": .75,
        "business.reserve.family": "uniform", "business.reserve.high": 40.,
        "business.demand_speed.family": "uniform", "business.demand_speed.low": .15, "business.demand_speed.high": .50,
        "business.price_pressure.family": "uniform", "business.price_pressure.low": .01, "business.price_pressure.high": .05,
        "business.price_cost.family": "uniform", "business.price_cost.low": .08, "business.price_cost.high": .22,
    },
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", nargs=3, type=int, metavar="N")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.worker:
        n, f, months = args.worker
        config = Scenario(households=n, firms=f, months=months)
        start = perf_counter()
        result = run(config)
        duration = perf_counter() - start
        if result.failure:
            raise RuntimeError(result.failure)
        # Darwin reports bytes and Linux reports KiB.
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        print(json.dumps({"seconds": duration, "peak_rss_bytes": rss if sys.platform == "darwin" else rss * 1024,
                          "verified_months": len(result.periods) - 1}))
        return
    allowed = frozenset(key for arm in ARMS.values() for key in arm)
    data = {"provenance": provenance(), "runs": {}, "benchmarks": benchmarks()}
    for seed in (42, 43, 44, 45):
        base = Scenario(numerical={"seed": seed})
        data["runs"][str(seed)] = {name: summarize(config)
                                  for name, config in paired(base, ARMS, allowed).items()}
    encoded = json.dumps(data, allow_nan=False, ensure_ascii=False, separators=(",", ":")) + "\n"
    if args.output:
        write_new(args.output, encoded)
    else:
        print(encoded, end="")


if __name__ == "__main__":
    main()
