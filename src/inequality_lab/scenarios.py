"""Scenario preflight, reproducible comparisons and controlled paired inputs."""

from copy import deepcopy

import numpy as np

from .analytics import gini
from .config import Scenario
from .state import initialize
from .ownership import apply_claims, membership, rank_correlation


def changes(left: Scenario, right: Scenario):
    def compare(a, b, path=""):
        if isinstance(a, dict) and isinstance(b, dict):
            for name in a:
                yield from compare(a[name], b[name], f"{path}.{name}" if path else name)
        elif a != b:
            yield {"path": path, "left": a, "right": b}
    return list(compare(left.model_dump(mode="json"), right.model_dump(mode="json")))


def paired(baseline: Scenario, arms: dict[str, dict], allowed: frozenset[str]):
    """Apply only declared dotted treatment paths, preserving the same seed."""
    results = {}
    if not arms or any(not label.strip() for label in arms):
        raise ValueError("paired experiments require nonblank arm names")
    for label, updates in arms.items():
        data = deepcopy(baseline.model_dump(mode="json"))
        for path, value in updates.items():
            if path.startswith("numerical.") or path not in allowed:
                raise ValueError(f"control parameter changed: {path}")
            node = data
            crumbs = path.split(".")
            for crumb in crumbs[:-1]:
                if crumb not in node or not isinstance(node[crumb], dict):
                    raise ValueError(f"unknown parameter: {path}")
                node = node[crumb]
            if crumbs[-1] not in node:
                raise ValueError(f"unknown parameter: {path}")
            node[crumbs[-1]] = value
        result = Scenario.model_validate(data)
        unexpected = {row["path"] for row in changes(baseline, result)} - allowed
        if unexpected or result.numerical.seed != baseline.numerical.seed:
            raise ValueError(f"paired controls differ: {sorted(unexpected)}")
        results[label] = result
    return results


def preview(config: Scenario):
    economy, state, tilt = initialize(config)
    claims = apply_claims(economy.ownership, state.firm_cash)
    wealth = state.household_cash + claims
    linked, owners, hhi = membership(economy.ownership, config.firms)
    top_count = max(1, int(np.ceil(config.households / 10)))
    return {
        "tilt": tilt, "target_gini": config.population.target_gini,
        "cash_gini_target": config.population.cash_gini_target,
        "claim_gini": gini(claims), "rank_target": config.ownership.rank_target,
        "cash_claim_spearman": rank_correlation(state.household_cash, claims),
        "no_ownership_share": float(np.mean(linked == 0)),
        "owners_per_firm": owners.tolist(), "ownership_hhi": hhi.tolist(),
        "claim_value": claims.tolist(),
        "book_gini": gini(wealth), "cash_gini": gini(state.household_cash),
        "book_top_10_share": float(np.sort(wealth)[-top_count:].sum() / wealth.sum()) if wealth.sum() else None,
        "household_cash": state.household_cash.tolist(), "book_wealth": wealth.tolist(),
        "firm_cash": state.firm_cash.tolist(), "firm_capacity": economy.capacity.tolist(),
    }
