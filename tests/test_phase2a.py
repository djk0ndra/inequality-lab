"""Fixed corporate claims, controlled initialization and research inference."""

from dataclasses import replace
from itertools import product
from math import fsum

import numpy as np
import pytest

from inequality_lab.accounting import Ledger
from inequality_lab.config import Ownership, Scenario
from inequality_lab.explorer import evaluate
from inequality_lab.factorial import OUTCOMES, design, experiment, summarize
from inequality_lab.interventions import COMPOSITION, DEPENDENCE, LIQUIDITY, OWNERSHIP, match_individual_wealth, ownership_design
from inequality_lab.model_spec import INDEX, equations_for
from inequality_lab.ownership import SparseClaims, apply_claims, membership
from inequality_lab.research import run_research, wealth_bridge
from inequality_lab.scenarios import preview
from inequality_lab.state import initialize
from inequality_lab.simulation import observe


def config(ownership=None, **kwargs):
    return Scenario(households=100, firms=6, months=8, numerical={"snapshot_every": 2},
                    ownership=ownership or Ownership(), **kwargs)


@pytest.mark.parametrize("family", ["equal", "concentrated", "lognormal", "pareto"])
def test_generated_columns_and_heterogeneous_owner_counts(family):
    setting = Ownership(family=family, owner_fraction=.4, min_owners=3, max_owners=19)
    scenario = config(setting, population={"target_gini": None})
    e, start, _ = initialize(scenario)
    matrix = e.ownership
    assert isinstance(matrix, SparseClaims)
    assert np.all(matrix.share > 0) and not matrix.share.flags.writeable
    colsum = np.bincount(matrix.firm, weights=matrix.share, minlength=scenario.firms)
    np.testing.assert_allclose(colsum, 1, atol=1e-12, rtol=0)
    linked, counts, hhi = membership(matrix, scenario.firms)
    assert 3 <= min(counts) < max(counts) <= 19
    assert 0 < np.count_nonzero(linked) <= 40 and np.all(hhi >= 1 / counts - 1e-12)
    assert_list = list(matrix.as_triplets())
    assert list(initialize(scenario)[0].ownership.as_triplets()) == assert_list
    assert fsum(apply_claims(matrix, start.firm_cash)) == pytest.approx(fsum(start.firm_cash))


def test_custom_dividends_and_wealth_match_matrix_equations():
    ownership = Ownership(family="custom", entries=((0, 0, 1), (1, 1, .25), (2, 1, .75)))
    scenario = Scenario(households=3, firms=2, population={"target_gini": None}, ownership=ownership)
    e, initial, _ = initialize(scenario)
    state = replace(initial, firm_cash=np.array([120., 80.]), inventory=np.array([10., 4.]))
    matrix = np.array([[1, 0], [0, .25], [0, .75]])
    observation = observe(e, state, research=True)
    books = state.firm_cash + state.prices * state.inventory
    assert observation.people["wealth"] == pytest.approx(state.household_cash + matrix @ books)
    assert observation.people["wealth"].sum() == pytest.approx(state.household_cash.sum() + books.sum())
    assert observation.firms["ownership_hhi"] == pytest.approx([1, .625])

    ledger = Ledger.open(state)
    payment = np.array([30., 12.])
    ledger.dividends(payment, e.ownership, 1e-9, 1e-12)
    assert ledger.dividend_income.tolist() == pytest.approx([30., 3., 9.])
    assert fsum(ledger.household_cash) + fsum(ledger.firm_cash) == pytest.approx(
        fsum(state.household_cash) + fsum(state.firm_cash))
    assert fsum(ledger.dividend_income) == fsum(payment)


@pytest.mark.parametrize("entries,match", [
    (((0, 0, 1),), "must sum"),
    (((0, 0, .5), (0, 0, .5), (1, 1, 1)), "duplicate"),
    (((0, 0, 1), (2, 1, 1)), "IDs"),
    (((0, 0, 1), (0, 1, -1)), "within"),
])
def test_bad_custom_columns_fail_preflight(entries, match):
    cfg = Scenario(households=2, firms=2, population={"target_gini": None},
                   ownership={"family": "custom", "entries": entries})
    with pytest.raises(ValueError, match=match):
        initialize(cfg)


def test_rounding_conserves_cash_and_intertemporal_wealth_bridge():
    scenario = config(Ownership(family="pareto", owner_fraction=.5, min_owners=5, max_owners=10),
                      population={"target_gini": None, "cash_gini_target": .5})
    result = run_research(scenario)
    assert result["status"] == "completed"
    assert result["periods"][0]["cash_gini"] == pytest.approx(.5, abs=.0001)
    baseline = result["snapshots"][0]["firms"]
    for snap in result["snapshots"][1:]:
        assert snap["firms"]["owner_count"] == baseline["owner_count"]
        assert snap["firms"]["ownership_hhi"] == baseline["ownership_hhi"]
    for row in result["periods"][1:]:
        assert row["accounting_residuals"]["cash"] < 2e-9
        assert row["accounting_residuals"]["consolidated_wealth"] < 2e-9
        assert row["accounting_residuals"]["dividend_legs"] < 2e-9
    bridge = wealth_bridge(result["snapshots"][0], result["snapshots"][-1], 6, "relative_class")
    assert max(abs(bridge["equity_residual"])) < 2e-9
    assert max(abs(bridge["residual"])) < 2e-9
    assert result["periods"][-1]["claim_gini"] > 0


def test_migration_preserves_old_schema_and_rejects_unknown_version():
    default = Scenario()
    old = default.model_dump(mode="json", exclude={"schema_version": True, "ownership": True,
                                                    "population": {"cash_gini_target", "fixed_book_wealth"}})
    assert Scenario.model_validate(old).schema_version == 2
    assert Scenario.model_validate(old | {"schema_version": 1}) == default
    assert Scenario.model_validate(Scenario.model_validate(old).model_dump(mode="json")) == default
    with pytest.raises(ValueError, match="schema_version"):
        Scenario.model_validate(old | {"schema_version": 3})


def test_liquidity_and_ownership_contrasts_retain_independent_controls():
    lo, hi = map(preview, ownership_design(LIQUIDITY).values())
    assert lo["claim_value"] == hi["claim_value"] and lo["firm_cash"] == hi["firm_cash"]
    assert lo["cash_gini"] == pytest.approx(.2, abs=.0001)
    assert hi["cash_gini"] == pytest.approx(.7, abs=.0001)
    eq, concentrated = map(preview, ownership_design(OWNERSHIP).values())
    assert eq["household_cash"] == concentrated["household_cash"]
    assert concentrated["claim_gini"] > eq["claim_gini"] and eq["book_gini"] != concentrated["book_gini"]


def test_copula_alignment_preserves_margins_and_rejects_infeasibility():
    low, high = map(preview, ownership_design(DEPENDENCE).values())
    assert low["household_cash"] == high["household_cash"]
    assert sorted(low["claim_value"]) == sorted(high["claim_value"])
    assert low["ownership_hhi"] == pytest.approx(high["ownership_hhi"])
    assert low["cash_claim_spearman"] == pytest.approx(-.5, abs=.01)
    assert high["cash_claim_spearman"] == pytest.approx(.5, abs=.01)
    infeasible = config(Ownership(owner_fraction=.1, rank_target=1.), population={"target_gini": None})
    with pytest.raises(ValueError, match="outside feasible bounds"):
        preview(infeasible)
    with pytest.raises(ValueError, match="constant margin"):
        preview(config(Ownership(rank_target=.1), population={"target_gini": None}))


def test_wealth_matching_feasible_and_negative_cash_rejected():
    for seed in (42, 43, 44):
        base, variant = map(preview, ownership_design(COMPOSITION, seed).values())
        assert base["book_wealth"] == pytest.approx(variant["book_wealth"], abs=1e-10)
        assert fsum(base["household_cash"]) == pytest.approx(fsum(variant["household_cash"]))
        assert min(variant["household_cash"]) >= 0
        assert base["household_cash"] != variant["household_cash"]
    control = Scenario(households=15, firms=1, population={"target_gini": 0}, firm_cash_share=.5)
    with pytest.raises(ValueError, match="negative cash"):
        match_individual_wealth(control, Ownership(family="custom", entries=((0, 0, 1.),)))


def test_unequal_book_gini_calibration_and_necessary_bound():
    base = Ownership(family="concentrated", owner_fraction=.3, concentration=1.2)
    p = preview(config(base, population={"target_gini": .55}))
    assert p["book_gini"] == pytest.approx(.55, abs=.0001)
    specific = Ownership(family="custom", entries=tuple((0, j, 1) for j in range(6)))
    with pytest.raises(ValueError, match="necessary bounds"):
        preview(config(specific, firm_cash_share=.9, population={"target_gini": .05}))


def test_explorer_ownership_uses_same_claims_kernel():
    cfg = Scenario(households=3, firms=2, population={"target_gini": None},
                   ownership={"family": "custom", "entries": ((0, 0, 1), (1, 1, .25), (2, 1, .75))})
    e, opening, _ = initialize(cfg)
    plotted = evaluate("A-02", cfg, [0, 100], {"cash": 31}, firm=1, household=2)
    assert plotted == pytest.approx([31, 106])
    assert plotted[1] == pytest.approx(31 + apply_claims(e.ownership, [opening.firm_cash[0], 100])[2])
    assert "A-03" in equations_for("ownership.entries")
    assert "A-04" in equations_for("ownership.rank_target")
    assert "a_{ij}" in INDEX["A-03"].latex


def test_factorial_balanced_seed_blocks_and_contrast_scale():
    rows = []
    for seed in range(2):
        for a, b, c in product((-1, 1), repeat=3):
            key = "".join("+" if level == 1 else "−" for level in (a, b, c))
            mean = 100 + 2 * a + 4 * b * c - a * b * c + seed
            rows.append({"seed": seed, "arm": key, "status": "completed",
                         "outcomes": {metric: mean for metric in OUTCOMES}})
    lookup = {r["contrast"]: r for r in summarize(rows) if r["outcome"] == "real_output"}
    assert lookup["cash"]["mean"] == 4
    assert lookup["ownership×consumption"]["mean"] == 8
    assert lookup["cash×ownership×consumption"]["mean"] == -2
    assert lookup["cash"]["mcse"] == 0
    summary = experiment(2, 51, households=40, firms=4, months=3)
    assert len(set(summary["seeds"])) == 2 and len(summary["results"]) == 16
    assert all(r["status"] == "completed" for r in summary["results"])
    configs = list(design(7, 40, 4, 3).values())
    assert {p.numerical.seed for p in configs} == {7}
