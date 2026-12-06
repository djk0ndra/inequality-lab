from hashlib import sha256
import json
import os
import subprocess
import sys
import zipfile
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pytest

from inequality_lab.config import Scenario, class_preset
from inequality_lab.explorer import PROBES, evaluate
from inequality_lab.model_export import export_model
from inequality_lab.model_spec import EQUATIONS, INDEX, PARAMETERS, VARIABLES, dictionary, equations_for, paths_for, source_ref, timeline
from inequality_lab.repository import encode, listed, load, load_scenario, save, save_scenario
from inequality_lab.research import demo, effects, fractional_shares, run_research, sweep, transitions, validate_arms, wealth_bridge
from inequality_lab.simulation import run
from inequality_lab.web.configure import schema_at

ROOT = Path(__file__).resolve().parents[1]


def small(**kwargs):
    return Scenario(households=55, firms=4, months=5, numerical={"snapshot_every": 2}, **kwargs)


@pytest.mark.parametrize("changes", [{}, {"labor": {"retention": .92, "voluntary_search": .17},
                                      "wage_timing": "after_shopping"},
                                     {"firm_cash_share": 0, "population": {"target_gini": .45}}])
def test_reference_archive_reproduces_exact_economic_paths(tmp_path, changes):
    source = """
import json, sys
from dataclasses import asdict
from inequality_lab.config import Scenario
from inequality_lab.simulation import run
print(json.dumps(asdict(run(Scenario.model_validate_json(sys.argv[1]))), sort_keys=True))
"""
    config = small(**changes)
    legacy = config.model_dump(mode="json", exclude={
        "schema_version": True, "ownership": True, "population": {"cash_gini_target", "fixed_book_wealth"},
    })
    assert Scenario.model_validate(legacy) == config
    observed = asdict(run(config))
    assert Scenario.model_validate_json(observed.pop("configuration")) == config
    observed.pop("config_sha256")
    encode_canonical = lambda value: json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    case = json.dumps(changes, sort_keys=True)
    expected = json.loads((ROOT / "tests/fixtures/phase1b-paths.json").read_text())
    assert sha256(encode_canonical(observed)).hexdigest() == expected[case]
    archive = ROOT / "reference/phase1b.zip"
    if archive.is_file():
        with zipfile.ZipFile(archive) as reference:
            reference.extractall(tmp_path)
        old = subprocess.run([sys.executable, "-c", source, json.dumps(legacy)], check=True,
                             capture_output=True, text=True, cwd=tmp_path,
                             env=os.environ | {"PYTHONPATH": str(tmp_path / "src")})
        historical = json.loads(old.stdout)
        assert Scenario.model_validate_json(historical.pop("configuration")) == config
        historical.pop("config_sha256")
        assert sha256(encode_canonical(historical)).hexdigest() == expected[case]


def test_registry_ids_refs_units_and_source():
    assert len(EQUATIONS) == len(INDEX)
    assert set(e.id[0] for e in EQUATIONS) == set("HFLGASIMB")
    assert {row[-1] for row in timeline()} <= set(INDEX)
    for eq in EQUATIONS:
        assert eq.status in ("Исполняется", "Фиксировано в Phase 1")
        assert all(any(ref == p or ref.endswith(".*") and p.startswith(ref[:-1]) for p in PARAMETERS)
                   for ref in eq.parameters)
        assert all(VARIABLES[key].unit for key in eq.variables)
        path, line, sample = source_ref(eq)
        assert (ROOT / path).is_file() and line > 0 and sample.startswith("def ")
        for parameter in paths_for(eq):
            assert eq.id in equations_for(parameter)
    defaults = small().model_dump(mode="json")
    for path, parameter in PARAMETERS.items():
        schema = schema_at(path)
        assert schema["description"] and parameter["unit"] and equations_for(path)
        value = defaults
        for part in path.split("."):
            value = value[part]
    assert all(len(row) == 9 and row[4] for row in dictionary())


def test_exports_include_snapshot_equations_dictionary_and_time():
    config = small()
    md = export_model(config, "md")
    tex = export_model(config, "tex")
    assert config.snapshot()[1] in md and config.snapshot()[1] in tex
    for eq in EQUATIONS:
        assert eq.id in md and eq.id in tex and eq.latex in md and eq.latex in tex
    assert "Текущий сценарий" in md and "Текущий сценарий" in tex
    assert tex.startswith(r"\documentclass") and tex.strip().endswith(r"\end{document}")


def test_all_explorer_probes_use_finite_outputs_and_real_formula():
    cfg = small()
    for code, probe in PROBES.items():
        assert all(path in PARAMETERS for path in probe.paths)
        values = evaluate(code, cfg, np.linspace(*probe.domain, 11))
        assert values.shape == (11,) and np.isfinite(values).all() and (values >= 0).all()
    assert evaluate("H-02", cfg, [0, 12, 62]).tolist() == [0, 0, 1]
    assert evaluate("H-03", cfg, [0, 10], {"cash": 12, "signal": .5}).tolist() == [0, 8]


def test_research_trace_keeps_economic_output_and_separate_components():
    cfg = small()
    original, researched = run(cfg), run_research(cfg)
    assert researched["status"] == "completed"
    for a, b in zip(original.periods, researched["periods"], strict=True):
        assert {key: b[key] for key in a} == a
    assert [s["month"] for s in researched["snapshots"]] == [0, 2, 4, 5]
    interval = researched["snapshots"][1:3]
    bridge = wealth_bridge(*interval, len(cfg.measurement.classes.labels), "relative_class")
    assert max(abs(bridge["residual"])) < 1e-9
    assert np.allclose(bridge["equity_change"], bridge["retained_earnings"] + bridge["revaluation"])
    period = researched["periods"][2]
    assert period["desired_slots"] >= period["posted_slots"]
    assert period["posted_slots"] - period["unfilled_vacancies"] == period["employment"]


def test_research_reclassification_keeps_money_and_production():
    plain = run_research(small())
    alt = run_research(small(measurement={"classes": class_preset(10, "income"), "stock_haircut": 0}))
    assert len(alt["periods"][-1]["absolute_class_counts"]) == 10
    fields = ("gdp_real", "cash_households", "cash_firms", "employment", "output", "consumption")
    for a, b in zip(plain["periods"], alt["periods"], strict=True):
        assert all(a.get(key) == b.get(key) for key in fields)
    assert plain["snapshots"][-1]["households"]["cash"] == alt["snapshots"][-1]["households"]["cash"]


def test_storage_json_roundtrip_and_immutable_result(tmp_path, monkeypatch):
    monkeypatch.setenv("INEQUALITY_LAB_DATA", str(tmp_path))
    cfg = small()
    config_id = save_scenario("Первый", cfg)["id"]
    assert cfg == load_scenario(config_id) == Scenario.model_validate_json(encode(cfg.model_dump(mode="json")))
    data = run_research(cfg)
    result_id = save("runs", "Первый прогон", data)["id"]
    modified = json.loads(data["configuration"]) | {"months": 2}
    save_scenario("Дубликат", Scenario.model_validate(modified))
    assert len(listed("scenarios")) == 2
    saved = load("runs", result_id)[1]
    assert saved["configuration"] == data["configuration"]
    assert saved["config_sha256"] == cfg.snapshot()[1]
    with pytest.raises(ValueError):
        load("runs", "../../outside")


def test_observed_transitions_and_undefined_ratios():
    t = transitions([0, 0, 1], [1, 0, 1], 3)
    assert t["up"] == pytest.approx(1 / 3)
    assert np.allclose(t["probability"][:2], [[.5, .5, 0], [0, 1, 0]])
    assert np.isnan(t["probability"][2]).all()
    assert transitions(None, [1], 2) is None
    assert fractional_shares([0, 0]) == {"top_1": None, "top_10": None, "bottom_50": None}
    assert fractional_shares([0, 0, 0, 10])["top_10"] == pytest.approx(.4)


def test_experiment_pairs_seed_and_rejects_other_changes():
    arms = demo("Трудовые отношения")
    with pytest.raises(ValueError, match="control"):
        validate_arms(arms, [])
    reference = small()
    a = {"Контроль": reference, "Минимум": small(firm_cash_share=0.)}
    result = sweep(a, 2, ["firm_cash_share"])
    assert len(result["runs"]) == 4
    for index in (0, 2):
        first, second = result["runs"][index:index+2]
        assert first["seed"] == second["seed"]
        assert second["cumulative_output"] == 0
    assert all(row["delta"] <= 0 for row in effects(result, "cumulative_output"))
