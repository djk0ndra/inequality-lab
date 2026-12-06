import numpy as np
import pytest

from inequality_lab.analytics import class_labels, gini, lorenz
from inequality_lab.config import Behavior, Scenario, class_preset
from inequality_lab.registry import reference
from inequality_lab.scenarios import paired, preview
from inequality_lab.state import initialize


@pytest.mark.parametrize("family", ["uniform", "gamma", "lognormal", "pareto", "joined_tail"])
def test_opening_paired_targets_and_cash(family):
    base = Scenario(households=120, firms=6, population={"weight_family": family})
    arms = paired(base, {"low": {"population.target_gini": .20}, "high": {"population.target_gini": .75}},
                  frozenset({"population.target_gini"}))
    low, high = (preview(c) for c in arms.values())
    assert low["book_gini"] == pytest.approx(.2, abs=.0001)
    assert high["book_gini"] == pytest.approx(.75, abs=.0001)
    assert low["firm_cash"] == high["firm_cash"]
    assert sum(low["book_wealth"]) == pytest.approx(sum(high["book_wealth"]))
    assert np.array_equal(np.argsort(low["household_cash"]), np.argsort(high["household_cash"]))


def test_initialization_rejects_bad_target_and_keeps_zero_case():
    with pytest.raises(ValueError, match="infeasible"):
        Scenario(firm_cash_share=.9)
    with pytest.raises(ValueError, match="sampled support"):
        initialize(Scenario(population={"weight_family": "uniform", "uniform_low": 1, "uniform_high": 1}))
    report = preview(Scenario(cash_per_person=0, population={"target_gini": None}))
    assert report["book_gini"] is None


def test_class_presets_and_ties():
    for groups in (3, 5, 6, 10):
        config = class_preset(groups)
        assert len(config.labels) == groups
        relative, absolute = class_labels(np.full(7, 100.), config)
        assert np.all(relative == relative[0])
        assert np.all(absolute == absolute[0])
    assert gini([0, 1, 3]) == pytest.approx(.5)
    grid, share = lorenz([0, 1, 3])
    assert tuple(grid[[0, -1]]) == tuple(share[[0, -1]]) == (0, 1)


def test_registry_and_json_round_trip():
    config = Scenario(behavior=Behavior(anchors=((0, .9), (1, .3))))
    snapshot, fingerprint = config.snapshot()
    assert Scenario.model_validate_json(snapshot) == config
    assert Scenario.model_validate_json(snapshot).snapshot()[1] == fingerprint
    with open("docs/PARAMETER_REFERENCE.md") as infile:
        assert infile.read() == reference()
    with pytest.raises(ValueError, match="control"):
        paired(config, {"changed": {"numerical.seed": 8}}, frozenset({"numerical.seed"}))
