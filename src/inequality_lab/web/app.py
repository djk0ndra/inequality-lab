"""Page registration and application-wide navigation."""

import streamlit as st

from . import configure, dashboards, experiments, mathematics, onboarding, workflow

PAGES = {
    "Сценарий": (
        (configure.page, "Конфигурация", "configuration"),
        (workflow.simulation, "Симуляция", "simulation"),
        (experiments.page, "Лаборатория экспериментов", "experiments"),
    ),
    "Результаты": (
        (dashboards.macro, "Макроэкономика", "macroeconomy"),
        (dashboards.population, "Население и неравенство", "population"),
        (dashboards.business, "Фирмы и рынки", "business"),
        (dashboards.mobility, "Социальная мобильность", "mobility"),
        (dashboards.diagnostics, "Диагностика", "diagnostics"),
    ),
    "Модель": (
        (mathematics.page, "Математическая модель", "mathematical-model"),
        (workflow.documentation, "Документация", "documentation"),
    ),
}


def main():
    pages = {path: st.Page(fn, title=title, url_path=path) for entries in PAGES.values() for fn, title, path in entries}
    st.session_state["_pages"] = pages
    page = st.navigation({group: [pages[path] for _, _, path in entries] for group, entries in PAGES.items()})
    with st.sidebar:
        st.markdown("### Inequality Lab")
        st.caption("Агентная экономика · v0.2.0")
        st.button(onboarding.START, key="tour_sidebar", on_click=onboarding.open_tour)
        confirmed = st.session_state.get("confirmed")
        if confirmed:
            st.caption(f"Подтверждённый сценарий {confirmed[1][:10]}")
    if onboarding.render_tour():
        return
    if page is pages["configuration"]:
        st.button(onboarding.START, key="tour_home", on_click=onboarding.open_tour)
    page.run()
