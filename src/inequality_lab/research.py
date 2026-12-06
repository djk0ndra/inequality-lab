"""Observation and comparison of verified periods with no economic feedback."""

from dataclasses import fields
from math import fsum

import numpy as np

from . import RESEARCH_VERSION
from .__main__ import provenance
from .analytics import midranks
from .config import Scenario
from .scenarios import changes, paired
from .ownership import SparseClaims, apply_claims, rank_correlation
from .simulation import run


FLOW_NAMES = ("wages", "dividend_income", "spending", "retained_earnings", "revaluation")


def run_research(config, progress=None, *, individual=True):
    accumulations, snapshots = {}, {}
    last_month = 0
    ownership = None
    opening_relation = None

    def observe(economy, observation):
        nonlocal last_month, ownership, opening_relation
        last_month = observation.summary["month"]
        if not last_month:
            ownership = economy.ownership
            opening_relation = rank_correlation(observation.people["cash"], observation.people["claim_value"])
            observation.summary["mean_real_book_wealth"] = float(observation.people["wealth"].mean())
            if individual:
                accumulations.update({key: np.zeros(config.households) for key in FLOW_NAMES})
        elif individual:
            for key in FLOW_NAMES[:3]:
                accumulations[key] += observation.people[key]
            firms = observation.firms
            accumulations["retained_earnings"] += apply_claims(ownership, firms["surplus"] - firms["dividends"])
            accumulations["revaluation"] += apply_claims(ownership, firms["holding_gain"])
        if individual:
            cadence = config.numerical.snapshot_every
            if not last_month or last_month == config.months or (cadence and last_month % cadence == 0):
                snapshots[last_month] = {key: values.tolist() for key, values in accumulations.items()}
        if progress:
            progress(last_month, config.months)

    result = run(config, observe_month=observe, keep_snapshots=individual)
    data = {field.name: getattr(result, field.name) for field in fields(result)}
    data["status"] = result.status
    data["provenance"] = provenance() | {"research_version": RESEARCH_VERSION}
    if individual:
        if last_month not in snapshots:
            snapshots[last_month] = {key: values.tolist() for key, values in accumulations.items()}
        for item in data["snapshots"]:
            item["cumulative"] = snapshots[item["month"]]
        data["ownership"] = None if isinstance(ownership, SparseClaims) else ownership.tolist()
        data["ownership_structure"] = {
            "family": config.ownership.family, "rank_target": config.ownership.rank_target,
            "cash_claim_spearman": opening_relation, "sparse": isinstance(ownership, SparseClaims),
        }
    return data


def period_metrics(data):
    """Unit-aware presentation series derived exclusively from stored periods."""
    rows = []
    for raw in data["periods"]:
        item = dict(raw)
        wage_share = item.get("gdp_wage_share")
        item["surplus_share"] = None if wage_share is None else 1 - wage_share
        item["real_consumption"] = None if "consumption" not in item else item["consumption"] / item["cpi"]
        rows.append(item)
    return rows


def fractional_shares(values):
    ordered = np.sort(values)
    wealth = np.r_[0., np.cumsum(ordered)]
    total = float(wealth[-1])
    if not total:
        return {"top_1": None, "top_10": None, "bottom_50": None}
    q = np.interp([.99, .9, .5], np.linspace(0, 1, len(wealth)), wealth) / total
    return {"top_1": 1 - q[0], "top_10": 1 - q[1], "bottom_50": q[2]}


def wealth_bridge(opening, closing, group_count, group_key):
    """Aggregate by opening groups. Display subcomponents of equity only once."""
    start, end = opening["households"], closing["households"]
    if start[group_key] is None:
        return None
    groups = np.asarray(start[group_key])
    raw = {key: np.asarray(closing["cumulative"][key]) - np.asarray(opening["cumulative"][key])
           for key in FLOW_NAMES}
    raw["actual_change"] = np.asarray(end["wealth"]) - np.asarray(start["wealth"])
    raw["equity_change"] = ((np.asarray(end["wealth"]) - np.asarray(end["cash"]))
                            - (np.asarray(start["wealth"]) - np.asarray(start["cash"])))
    raw["equity_residual"] = raw["equity_change"] - raw["retained_earnings"] - raw["revaluation"]
    raw["residual"] = raw["actual_change"] - (raw["wages"] + raw["dividend_income"] - raw["spending"] + raw["equity_change"])
    raw["people"] = np.ones_like(groups)
    return {key: np.bincount(groups, weights=values, minlength=group_count) for key, values in raw.items()}


def transitions(source, destination, groups):
    if source is None or destination is None:
        return None
    origin = np.asarray(source, dtype=int)
    end = np.asarray(destination, dtype=int)
    if origin.shape != end.shape or not origin.size:
        return None
    matrix = np.bincount(origin * groups + end, minlength=groups**2).reshape(groups, groups)
    row_sums = matrix.sum(axis=1, keepdims=True)
    probability = np.divide(matrix, row_sums, where=row_sums > 0,
                            out=np.full(matrix.shape, np.nan))
    return {
        "counts": matrix,
        "probability": probability,
        "up": np.count_nonzero(end > origin) / len(origin),
        "down": np.count_nonzero(end < origin) / len(origin),
        "same": np.count_nonzero(end == origin) / len(origin),
    }


def quantile_groups(values, groups):
    if values is None:
        return None
    return np.minimum((midranks(np.asarray(values)) * groups).astype(int), groups - 1)


DEMONSTRATIONS = {
    "Начальное неравенство": {
        "Низкое": {"population.target_gini": .20},
        "Среднее": {"population.target_gini": .45},
        "Высокое": {"population.target_gini": .75},
    },
    "Склонность к потреблению": {
        "Плоская": {"behavior.argument": "wealth_rank", "behavior.enabled": True, "behavior.anchors": [[0, .8], [1, .8]]},
        "Убывающая": {"behavior.argument": "wealth_rank", "behavior.enabled": True, "behavior.anchors": [[0, .98], [1, .62]]},
    },
    "Трудовые отношения": {
        "Полный rematching": {"labor.retention": 0., "labor.voluntary_search": 0.},
        "Продление": {"labor.retention": .95, "labor.voluntary_search": .05},
    },
    "Стартовая ликвидность": {
        "5% у фирм": {"firm_cash_share": .05},
        "20% у фирм": {"firm_cash_share": .20},
    },
    "Доступность зарплаты": {
        "В текущем месяце": {"wage_timing": "before_shopping"},
        "Со следующего месяца": {"wage_timing": "after_shopping"},
    },
}
def demo(name):
    controls = DEMONSTRATIONS[name]
    return paired(Scenario(), controls, frozenset(key for fields in controls.values() for key in fields))


def validate_arms(arms, allowed=None):
    if len(arms) < 2:
        raise ValueError("Для сравнения нужны минимум два сценария.")
    baseline = next(iter(arms.values()))
    patches = {name: {row["path"]: row["right"] for row in changes(baseline, arm)}
               for name, arm in arms.items()}
    observed = frozenset(key for patch in patches.values() for key in patch)
    return paired(baseline, patches, observed if allowed is None else frozenset(allowed))


def sweep(arms, pairs, allowed=None, progress=None, reseed_design=None):
    if pairs < 1:
        raise ValueError("Требуется хотя бы один парный seed.")
    arms = validate_arms(arms, allowed)
    seed = next(iter(arms.values())).numerical.seed
    runs = []
    for offset in range(pairs):
        seed_i = (seed + offset) % 2**64
        if reseed_design is not None:
            seed_arms = validate_arms(reseed_design(seed_i), allowed)
        else:
            seed_arms = {}
            for label, config in arms.items():
                payload = config.model_dump(mode="json")
                payload["numerical"]["seed"] = seed_i
                seed_arms[label] = Scenario.model_validate(payload)
        for label, config in seed_arms.items():
            try:
                data = run_research(config, individual=False)
            except ValueError as error:
                raw, digest = config.snapshot()
                data = {"status": "rejected", "failure": {"month": 0, "stage": "initialization", "message": str(error)},
                        "provenance": provenance(), "configuration": raw, "config_sha256": digest, "periods": []}
            rows = data["periods"][1:]
            runs.append({
                "seed": seed_i, "arm": label, "status": data["status"],
                "failure": data["failure"], "provenance": data["provenance"],
                "configuration": data["configuration"], "config_sha256": data["config_sha256"],
                "periods": rows,
                "cumulative_output": fsum(p["output"] for p in rows) if data["status"] == "completed" else None,
                "mean_unemployment": float(np.mean([p["unemployment"] for p in rows])) if rows and data["status"] == "completed" else None,
                "final_book_gini": rows[-1]["book_gini"] if rows and data["status"] == "completed" else None,
            })
            if progress:
                progress(len(runs), pairs * len(arms))
    return {"runs": runs, "reference": next(iter(arms)), "pairs": pairs,
            "controls": next(iter(arms.values())).model_dump(mode="json"),
            "differences": {label: changes(next(iter(arms.values())), config) for label, config in arms.items()}}


def effects(experiment, metric):
    reference = {entry["seed"]: entry[metric] for entry in experiment["runs"] if entry["arm"] == experiment["reference"]}
    rows = []
    for entry in experiment["runs"]:
        start, end = reference.get(entry["seed"]), entry[metric]
        delta = None if start is None or end is None else end - start
        rows.append(dict(seed=str(entry["seed"]), arm=entry["arm"], status=entry["status"],
                         value=end, delta=delta, relative=None if delta is None or not start else delta / start))
    return rows
