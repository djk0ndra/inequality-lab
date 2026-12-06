"""Explicit launch and supporting documents."""

from pathlib import Path
from time import perf_counter

import streamlit as st

from .cloud import compute
from .onboarding import user_guide

from ..config import Scenario
from ..repository import encode, save
from ..research import run_research
from .common import data_table, draft, format_value, heading, page_link, selected_run

DOCS = Path(__file__).resolve().parents[3] / "docs"


def simulation():
    heading("Симуляция", "Запуск по подтверждённому снимку и журнал проверенных месяцев.")
    confirmed = st.session_state.get("confirmed")
    if confirmed is None:
        st.info("Сначала подтвердите сценарий на странице конфигурации.")
        page_link("configuration", "Открыть конфигурацию")
    else:
        snapshot, digest = confirmed
        config = Scenario.model_validate_json(snapshot)
        try:
            current_digest = Scenario.model_validate(draft()).snapshot()[1]
        except ValueError:
            current_digest = None
        columns = st.columns(4)
        for col, label, value in zip(columns, ("Домохозяйства", "Фирмы", "Месяцы", "Seed"),
                                      (config.households, config.firms, config.months, str(config.numerical.seed)), strict=True):
            col.metric(label, value, border=True)
        st.caption(f"Подтверждённый SHA-256 · {digest}")
        if digest != current_digest:
            st.warning("Черновик отличается от подтверждённого снимка. Подтвердите новые параметры перед запуском.")
        name = st.text_input("Название прогона", value="Контрольный прогон")
        st.caption("Запуск выполняется целиком. Прогресс обновляется после проверенных месяцев.")
        a, b = st.columns(2)
        start = a.button("Запустить симуляцию", type="primary", disabled=digest != current_digest, help="Вычисляет прогон по подтверждённому снимку и сохраняет отдельный результат.")
        if b.button("Сбросить подтверждение"):
            st.session_state.pop("confirmed", None)
            st.rerun()
        if start:
            if not name.strip():
                st.error("Введите название прогона.")
            else:
                progress = st.progress(0)
                previous = -1

                def update(month, total):
                    nonlocal previous
                    amount = int(100 * month / total)
                    if amount != previous:
                        progress.progress(amount, text=f"Проверено месяцев: {month} / {total}")
                        previous = amount

                try:
                    start_time = perf_counter()
                    with compute([config]):
                        data = run_research(config, update)
                    data["compute_seconds"] = perf_counter() - start_time
                    meta = save("runs", name, data)
                except (OSError, ValueError) as error:
                    st.error(str(error))
                else:
                    st.session_state.last_run = meta["id"]
                    st.session_state.active_result = (meta["id"], meta, data)
                    st.session_state.active_run = meta["id"]
                    if data["status"] == "completed":
                        st.success(f"Прогон сохранён. ID {meta['id'][:12]}")
                    else:
                        st.warning("Прогон остановлен бухгалтерской проверкой. Проверенные месяцы сохранены.")
    st.divider()
    st.subheader("Журнал прогонов")
    data = selected_run()
    if data is None:
        return
    last = data["periods"][-1]
    storage_seconds = data.get("compute_seconds")
    st.caption(f"Проверено месяцев: {last['month']} · Расчёт: {format_value(storage_seconds, decimals=3)} с")
    cols = st.columns(4)
    for col, field, text, scale, suffix in zip(
        cols, ("gdp_real", "unemployment", "book_gini", "hhi"),
        ("Последний реальный ВВП", "Последняя безработица", "Последний Джини богатства", "Последний HHI"),
        (1, 100, 1, 1), ("", "%", "", ""), strict=True,
    ):
        col.metric(text, format_value(last.get(field), scale, 4, suffix), border=True)
    a, b = st.columns(2)
    a.download_button("Снимок конфигурации", data["configuration"], file_name="run-configuration.json", mime="application/json")
    b.download_button("Агрегаты JSON", encode({"periods": data["periods"], "configuration": data["configuration"],
                                              "sha256": data["config_sha256"], "provenance": data["provenance"],
                                              "status": data["status"], "failure": data["failure"]}),
                      file_name="run-periods.json", mime="application/json")
    st.caption("Истории фирм и домохозяйств доступны на страницах результатов.")
    data_table([{"Месяц": p["month"], "Реальный ВВП": p.get("gdp_real"),
                 "Безработица, %": None if p.get("unemployment") is None else p["unemployment"] * 100,
                 "Джини богатства": p["book_gini"]} for p in data["periods"]], height=240)


def documentation():
    heading("Документация", "Архитектура, методология, бухгалтерия и воспроизводимость.")
    guide, technical = st.tabs(["Руководство пользователя", "Технические материалы"])
    with guide:
        user_guide()
    with technical:
        page_link("mathematical-model", "Открыть математическую модель")
        docs = {"Описание модели": "MODEL_SPECIFICATION.md", "Бухгалтерия": "ACCOUNTING.md",
                "Допущения": "ASSUMPTIONS.md", "Параметры": "PARAMETERS.md", "Архитектура": "ARCHITECTURE.md",
                "Проверки": "VALIDATION.md", "Дорожная карта": "ROADMAP.md"}
        section = st.selectbox("Документ", list(docs))
        content = (DOCS / docs[section]).read_text(encoding="utf-8")
        st.markdown(content)
        st.download_button("Скачать Markdown", content, file_name=docs[section], mime="text/markdown")
