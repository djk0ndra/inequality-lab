"""Streamlit page and rerun tests using real, isolated local research data."""

import pytest
from streamlit.testing.v1 import AppTest

from inequality_lab.config import Scenario
from inequality_lab.repository import listed, save
from inequality_lab.research import run_research


def page(module, name="page"):
    return AppTest.from_string(f"from inequality_lab.web.{module} import {name}\n{name}()", default_timeout=50)


def button(app, label):
    return next(control for control in app.button if control.label == label)


@pytest.fixture
def library(tmp_path, monkeypatch):
    monkeypatch.setenv("INEQUALITY_LAB_DATA", str(tmp_path))
    cfg = Scenario(households=55, firms=5, months=5, numerical={"snapshot_every": 2})
    data = run_research(cfg)
    save("runs", "Проверка страниц", data)
    return cfg, data


@pytest.mark.parametrize(("function", "title"), [
    ("macro", "Макроэкономика"), ("population", "Население и неравенство"),
    ("business", "Фирмы и рынки"), ("mobility", "Социальная мобильность"),
    ("diagnostics", "Диагностика модели"),
])
def test_all_dashboard_pages_with_real_results_and_rerun(library, function, title):
    app = page("dashboards", function).run()
    assert not app.exception
    assert app.title[0].value == title
    assert app.get("plotly_chart")
    if function == "macro":
        assert next(m.value for m in app.metric if m.label == "Реальный ВВП") == (
            f"{library[1]['periods'][-1]['gdp_real']:,.1f}".replace(",", " ").replace(".", ","))
        app.radio[0].set_value("На домохозяйство").run()
        assert not app.exception
        assert len(listed("runs")) == 1


def test_configuration_and_explicit_simulation_launch(library):
    config, _ = library
    app = page("configure")
    app.session_state["draft"] = config.model_dump(mode="json")
    app.run()
    assert not app.exception
    assert "confirmed" not in app.session_state
    button(app, "Подтвердить конфигурацию").click().run()
    assert not app.exception
    assert app.session_state["confirmed"] == config.snapshot()
    simulator = page("workflow", "simulation")
    simulator.session_state["draft"] = config.model_dump(mode="json")
    simulator.session_state["confirmed"] = app.session_state["confirmed"]
    simulator.run()
    assert not simulator.exception
    assert len(listed("runs")) == 1
    button(simulator, "Запустить симуляцию").click().run()
    assert not simulator.exception
    assert len(listed("runs")) == 2
    simulator.run()
    assert not simulator.exception
    assert len(listed("runs")) == 2


def test_mathematics_experiment_and_docs_pages(library):
    for module, function in [("mathematics", "page"), ("experiments", "page"), ("workflow", "documentation")]:
        app = page(module, function).run()
        assert not app.exception
        assert app.title
    assert not listed("experiments")


def test_missing_data_shown_without_error(tmp_path, monkeypatch):
    monkeypatch.setenv("INEQUALITY_LAB_DATA", str(tmp_path))
    app = page("dashboards", "population").run()
    assert not app.exception and app.info
    idle = Scenario(households=20, firms=1, months=3, firm_cash_share=0)
    save("runs", "Без выпуска", run_research(idle))
    app = page("dashboards", "business").run()
    assert not app.exception
    assert any(m.value == "н/д" for m in app.metric)
