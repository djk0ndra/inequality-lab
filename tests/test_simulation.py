from dataclasses import replace

import numpy as np
import pytest

from inequality_lab.config import Behavior, Classes, Scenario, class_preset
from inequality_lab.scenarios import paired
from inequality_lab.simulation import _propensity, run
from inequality_lab.state import initialize, seal


def small(**kwargs):
    return Scenario(households=120, firms=6, months=18, **kwargs)


def test_complete_replay_and_accounts():
    config = small()
    result = run(config)
    assert result == run(config)
    assert result.status == "completed"
    assert [snap["month"] for snap in result.snapshots] == [0, 12, 18]
    for period in result.periods[1:]:
        assert period["cash_households"] + period["cash_firms"] == pytest.approx(12000, abs=1e-8)
        assert period["gdp_nominal"] == pytest.approx(period["gdp_expenditure"])
        assert period["gdp_nominal"] == pytest.approx(period["gdp_income"])
        assert period["accounting_residuals"]["goods"] < 1e-9
        assert sum(period["relative_class_counts"]) == 120
        assert sum(period["absolute_class_counts"]) == 120
        assert sum(period["firm_size_counts"]) == 6
        assert 0 <= period["unemployment"] <= 1
    last = result.snapshots[-1]
    household = last["households"]
    assert min(household["cash"]) >= 0
    assert np.asarray(household["adjusted_wealth"]) == pytest.approx(
        np.minimum(household["adjusted_wealth"], household["wealth"]))


def test_analytical_class_and_size_edits_preserve_economy_exactly():
    custom = Classes(measure="resilience", labels=("A", "B", "C", "D"),
                     percentiles=(.1, .6, .8), thresholds=(1, 5, 12))
    settings = {"snapshot_every": 1}
    configs = (small(numerical=settings),
               small(numerical=settings, measurement={"classes": class_preset(10, "income"), "size_cuts": (2, 5)}),
               small(numerical=settings, measurement={"classes": custom, "size_cuts": (1, 3)}))
    default, ten, four = (run(config) for config in configs)
    analytic_fields = {"relative_class_counts", "absolute_class_counts", "firm_size_counts"}
    assert len(ten.periods[-1]["relative_class_counts"]) == 10
    assert len(four.periods[-1]["relative_class_counts"]) == 4
    for variant in (ten, four):
        assert variant.failure is default.failure is None
        for a, b in zip(default.periods, variant.periods, strict=True):
            assert {k: v for k, v in a.items() if k not in analytic_fields} == {
                k: v for k, v in b.items() if k not in analytic_fields}
        for a, b in zip(default.snapshots, variant.snapshots, strict=True):
            for scope, excluded in [("households", {"relative_class", "absolute_class"}), ("firms", {"size_class"})]:
                assert {k: v for k, v in a[scope].items() if k not in excluded} == {
                    k: v for k, v in b[scope].items() if k not in excluded}


@pytest.mark.parametrize(
    "argument,anchors,expected",
    [
        ("wealth_rank", ((.3, .2), (.7, .8)), (.2, .8)),
        ("real_wealth", ((25, .2), (60, .8)), (.2, .8)),
        ("lagged_real_income", ((1, .2), (6, .8)), (.2, .8)),
        ("resilience", ((2, .2), (5, .8)), (.2, .8)),
    ],
)
def test_behavior_domains_and_income_lag(argument, anchors, expected):
    config = Scenario(households=2, firms=1, population={"target_gini": None},
                      behavior=Behavior(argument=argument, anchors=anchors, offset=0))
    economy, state, _ = initialize(config)
    economy = seal(replace(economy, ownership=np.full(2, .5)))
    state = seal(replace(state, household_cash=np.array([12., 132.]), firm_cash=np.full(1, 12.)))
    if argument == "lagged_real_income":
        assert _propensity(economy, state, 12).tolist() == [.2, .2]
        state = seal(replace(state, income=np.array([0., 8.])))
    assert _propensity(economy, state, 12).tolist() == pytest.approx(expected)


def test_valuation_changes_only_adjusted_series():
    a, b = [run(small(initial_utilization=.95, behavior={"anchors": [[0, .05], [1, .05]], "draw_rate": 0},
                      measurement={"stock_haircut": haircut})) for haircut in (0, 1)]
    assert a.status == b.status == "completed"
    assert any(x["adjusted_book_gini"] != y["adjusted_book_gini"] for x, y in zip(a.periods, b.periods))
    for x, y in zip(a.periods, b.periods, strict=True):
        assert {k: v for k, v in x.items() if k != "adjusted_book_gini"} == {
            k: v for k, v in y.items() if k != "adjusted_book_gini"}


def test_earmarking_and_no_credit():
    base = small()
    arms = paired(base, {"normal": {}, "delayed": {"wage_timing": "after_shopping"}},
                  frozenset({"wage_timing"}))
    normal, delayed = (run(config) for config in arms.values())
    p1, p2 = normal.periods[1], delayed.periods[1]
    assert p1["wage_bill"] == p2["wage_bill"] and p1["gdp_real"] == p2["gdp_real"]
    assert p1["consumption"] > p2["consumption"]

    for args in ({"firm_cash_share": 0}, {"cash_per_person": 0}):
        idle = run(small(population={"target_gini": None}, **args))
        assert idle.status == "completed"
        last = idle.periods[-1]
        assert last["no_trade_streak"] == last["idle_streak"] == 18
        assert last["gdp_real"] == 0 and last["unemployment"] == 1
        assert last["hhi"] is None


def test_failure_retains_last_valid_month(monkeypatch):
    from inequality_lab import simulation
    original = simulation.reconcile

    def invalid(economy, opening, *args):
        assert not opening.firm_cash.flags.writeable
        if opening.month == 1:
            raise simulation.AccountingError("injected residual")
        return original(economy, opening, *args)

    monkeypatch.setattr(simulation, "reconcile", invalid)
    result = run(small())
    assert result.status == "failed" and result.failure["month"] == 2
    assert [p["month"] for p in result.periods] == [0, 1]
    assert [p["month"] for p in result.snapshots] == [0, 1]


def test_profiles_and_matching_variants():
    base = small(business={
        "capacity": {"family": "uniform", "low": .8, "high": 1.2},
        "productivity": {"family": "lognormal", "center": 1, "low": .75, "high": 1.25},
        "liquidity_weight": {"family": "uniform", "low": .2, "high": 2.},
    })
    a, _, _ = initialize(base)
    assert np.ptp(a.capacity) > 0 and np.ptp(a.productivity) > 0
    arms = paired(base, {"rematch": {}, "stable": {"labor.retention": 1., "labor.voluntary_search": .05}},
                  frozenset({"labor.retention", "labor.voluntary_search"}))
    original, stable = (run(c) for c in arms.values())
    assert original.status == stable.status == "completed"
    assert original.periods[1] == stable.periods[1]
    assert sum(p["renewed_contracts"] for p in stable.periods[1:]) > 0
    assert sum(p["voluntary_searches"] for p in stable.periods[1:]) > 0
    assert sum(p["renewed_contracts"] for p in original.periods[1:]) == 0
