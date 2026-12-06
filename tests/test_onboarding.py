"""Onboarding renders without changing scenario or computation state."""

from streamlit.testing.v1 import AppTest

from inequality_lab.model_spec import PARAMETERS, equations_for
from inequality_lab.web.app import PAGES
from inequality_lab.web.common import parameter_hint
from inequality_lab.web.onboarding import PAGES_GUIDE, RESEARCH, START, STEP


def button(ui, label, key=None):
    return next(b for b in ui.button if b.label == label and (key is None or b.key == key))


def fresh():
    return AppTest.from_file("../app.py", default_timeout=30).run()


def test_tour_replay_and_isolation():
    ui = fresh()
    assert not ui.exception and STEP not in ui.session_state
    draft = ui.session_state["draft"]
    button(ui, START, "tour_home").click().run()
    button(ui, "Начать знакомство").click().run()
    assert ui.session_state[STEP] == 1
    button(ui, "Далее").click().run()
    assert ui.session_state[STEP] == 2
    button(ui, "Назад").click().run()
    assert ui.session_state[STEP] == 1
    other = fresh()
    assert STEP not in other.session_state
    button(ui, "Пропустить").click().run()
    assert STEP not in ui.session_state and ui.session_state["draft"] == draft
    assert "confirmed" not in ui.session_state and "last_run" not in ui.session_state
    button(ui, START, "tour_sidebar").click().run()
    button(ui, "Первый исследовательский эксперимент").click().run()
    assert ui.session_state[STEP] == len(PAGES_GUIDE) + 1
    ui.session_state[STEP] = len(PAGES_GUIDE) + len(RESEARCH)
    ui.run()
    button(ui, "Завершить").click().run()
    assert STEP not in ui.session_state and not ui.exception
    assert ui.session_state["draft"] == draft


def test_guide_targets_and_catalog_hints_are_current():
    assert set(PAGES_GUIDE) == {path for pages in PAGES.values() for _, _, path in pages}
    assert all(target in PAGES_GUIDE for _, target, _ in RESEARCH)
    for key, record in PARAMETERS.items():
        hint = parameter_hint(key)
        assert str(record["default"]) in hint and record["domain"] in hint and record["unit"] in hint
        assert all(code in hint for code in equations_for(key))
