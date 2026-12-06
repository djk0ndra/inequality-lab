"""Full-width scenario editing and initialization preview."""

import json
from functools import cache

import numpy as np
import pandas as pd
import streamlit as st

from .cloud import compute

from ..config import Behavior, Scenario, class_preset
from ..model_spec import PARAMETERS, equations_for
from ..repository import encode, listed, load_scenario, save_scenario
from ..research import DEMONSTRATIONS, demo
from ..rules import propensity
from ..scenarios import changes
from ..ownership import rank_correlation
from ..interventions import ARM_NAMES, OWNERSHIP_DESIGNS, ownership_design
from ..state import initialize
from ..simulation import observe
from .common import (SECTIONS, chart, data_table, draft, figure, format_value, get_path,
                     heading, label_value, page_link, parameter_hint, replace_draft, set_path)

LABELS = {
    "schema_version": "Версия схемы", "households": "Численность населения", "firms": "Количество фирм", "months": "Горизонт, месяцев",
    "cash_per_person": "Начальные деньги на человека", "firm_cash_share": "Доля денег у фирм",
    "base_price": "Начальная цена", "initial_utilization": "Начальный прогноз загрузки",
    "wage_timing": "Доступность зарплаты для покупок",
    "population.weight_family": "Семейство весов накоплений", "population.target_gini": "Целевой Джини богатства",
    "population.tail_mass": "Доля в хвосте Парето", "population.tail_threshold": "Порог хвоста",
    "population.cash_gini_target": "Целевой Джини денег",
    "population.fixed_book_wealth": "Заданные значения индивидуального богатства",
    "ownership.family": "Структура долей", "ownership.owner_fraction": "Доля населения в пуле владельцев",
    "ownership.min_owners": "Минимум владельцев на фирму", "ownership.max_owners": "Максимум владельцев на фирму",
    "ownership.concentration": "Степень концентрации по рангу", "ownership.log_spread": "Логарифмический разброс долей",
    "ownership.pareto_shape": "Показатель хвоста Парето", "ownership.rank_target": "Целевая корреляция Спирмена",
    "ownership.rank_tolerance": "Допуск корреляции", "ownership.entries": "Пользовательские доли (JSON)",
    "population.log_spread": "Логарифмическое стандартное отклонение", "population.pareto_shape": "Показатель Парето",
    "population.gamma_shape": "Форма гамма-распределения", "population.skill_low": "Нижняя граница навыка",
    "population.skill_high": "Верхняя граница навыка", "population.uniform_low": "Минимальный вес",
    "population.uniform_high": "Максимальный вес", "behavior.argument": "Аргумент кривой",
    "behavior.enabled": "Использовать кривую", "behavior.constant": "Коэффициент при отключённой кривой",
    "behavior.offset": "Полуширина индивидуального разброса", "behavior.needs": "Нижний целевой порог расходов",
    "behavior.buffer": "Резерв накоплений", "behavior.draw_rate": "Доля расходуемого избытка накоплений",
    "measurement.classes.measure": "Критерий классификации", "measurement.essentials": "Эталонная месячная корзина",
    "measurement.stock_haircut": "Коэффициент альтернативной оценки запасов",
    "measurement.size_cuts": "Границы среднего и крупного размера",
    "numerical.seed": "Random seed", "numerical.snapshot_every": "Интервал снимков",
    "numerical.gini_tolerance": "Точность калибровки Джини", "numerical.atol": "Абсолютный допуск сверки",
    "numerical.rtol": "Относительный допуск сверки",
    "labor.wage": "Базовая зарплата", "labor.reservation": "Резервная зарплата",
    "labor.tightness_gain": "Реакция ставки на вакансии", "labor.retention": "Вероятность продления",
    "labor.voluntary_search": "Добровольный поиск из занятости", "labor.search": "Поиск без контракта",
    "labor.sample": "Работодателей в выборке", "labor.rounds": "Раунды найма",
    "goods.sample": "Продавцов в выборке", "goods.rounds": "Раунды покупок",
    "goods.price_sensitivity": "Чувствительность к цене", "goods.price_min": "Минимальная цена",
    "goods.price_max": "Максимальная цена", "goods.markup": "Наценка ориентира себестоимости",
    "goods.stock_months": "Запасы в месяцах прогнозного спроса",
}
PROFILE_LABELS = {
    "capacity": "Производственная мощность", "productivity": "Производительность",
    "wage_multiplier": "Зарплатный коэффициент", "liquidity_weight": "Вес начальной ликвидности",
    "payout": "Доля прибыли к выплате", "reserve": "Денежный резерв",
    "demand_speed": "Адаптация прогноза", "price_pressure": "Ценовая реакция на загрузку",
    "price_cost": "Ценовая реакция на себестоимость",
}
PROFILE_FIELDS = {"family": "Распределение", "center": "Центр", "spread": "Логарифмический разброс",
                  "low": "Нижняя граница", "high": "Верхняя граница"}
BASIC = {
    "households", "firms", "months", "cash_per_person", "firm_cash_share", "base_price", "initial_utilization",
    "population.weight_family", "population.target_gini", "population.cash_gini_target",
    "ownership.family", "ownership.owner_fraction", "ownership.concentration", "ownership.rank_target", "measurement.classes.measure", "behavior.argument",
    "behavior.enabled", "behavior.offset", "behavior.draw_rate", "labor.retention", "labor.voluntary_search",
    "labor.wage", "goods.price_sensitivity", "numerical.seed", "numerical.snapshot_every",
}
SPECIAL = {"behavior.anchors", "measurement.classes.labels", "measurement.classes.percentiles", "measurement.classes.thresholds"}
SIGNAL_UNITS = {"wealth_rank": "Перцентиль (доля)", "real_wealth": "Базовые CU на человека",
                "lagged_real_income": "Базовые CU/чел./мес.", "resilience": "Месяцы"}


def display_name(path):
    if path.startswith("business."):
        _, concept, field = path.split(".")
        return f"{PROFILE_LABELS[concept]} · {PROFILE_FIELDS[field]}"
    return LABELS.get(path, path)


_SCHEMA = Scenario.model_json_schema()


@cache
def schema_at(path):
    schema = _SCHEMA
    defs = schema["$defs"]
    for key in path.split("."):
        schema = schema["properties"][key]
        if "$ref" in schema:
            schema = defs[schema["$ref"].rsplit("/", 1)[-1]]
    return schema


def scalar_widget(path, value, revision, research=False):
    schema = schema_at(path)
    title = display_name(path)
    key = f"draft:{revision}:{path}"
    kwargs = dict(key=key, help=parameter_hint(path))
    if "const" in schema:
        st.caption(f"{title} · {value}")
        result = value
    elif path in ("ownership.entries", "population.fixed_book_wealth"):
        token = st.text_area(title, json.dumps(value, ensure_ascii=False), height=88, **kwargs)
        try:
            result = json.loads(token)
        except ValueError:
            result = token
    elif "enum" in schema:
        result = st.selectbox(title, schema["enum"], index=schema["enum"].index(value),
                              format_func=label_value, **kwargs)
    elif schema.get("type") == "boolean":
        result = st.toggle(title, value=value, **kwargs)
    elif "anyOf" in schema or path == "numerical.seed" or schema.get("type") == "array":
        content = st.text_input(title, json.dumps(value, ensure_ascii=False), **kwargs)
        try:
            result = json.loads(content)
        except ValueError:
            result = content
    else:
        if schema.get("type") == "integer":
            result = st.number_input(title, value=int(value), step=1, **kwargs)
        else:
            result = st.number_input(title, value=float(value), format="%.10g", **kwargs)
    if research:
        parameter = PARAMETERS[path]
        st.caption(f"`{path}` · {parameter['symbol']} · {parameter['unit']} · {parameter['domain']}")
        links = equations_for(path)
        if links:
            page_link("mathematical-model", "Уравнения " + ", ".join(links),
                      {"parameter": path, "equation": links[0]})
    return result


def _group_controls(config, revision):
    groups = config["measurement"]["classes"]
    count = len(groups["labels"])
    source = pd.DataFrame({
        "Класс": groups["labels"],
        "Нижняя относительная граница": [0, *groups["percentiles"]][:count],
        "Нижний абсолютный порог": [0, *groups["thresholds"]][:count],
    })
    edited = st.data_editor(source, key=f"classes:{revision}", hide_index=True, num_rows="dynamic",
                            width="stretch", column_config={
        "Нижняя относительная граница": st.column_config.NumberColumn(format="%.3f"),
        "Нижний абсолютный порог": st.column_config.NumberColumn(format="%.4g"),
    })
    # Keep the source at the editor's creation point across reruns, including row insertion.
    columns = edited.columns
    return {"measure": groups["measure"], "labels": [str(x) if pd.notna(x) else "" for x in edited[columns[0]]],
            "percentiles": [float(x) if pd.notna(x) else None for x in edited[columns[1]].iloc[1:]],
            "thresholds": [float(x) if pd.notna(x) else None for x in edited[columns[2]].iloc[1:]]}


def _curve(config, revision):
    rule = config["behavior"]
    source = pd.DataFrame(rule["anchors"], columns=["Аргумент", "Склонность"])
    edited = st.data_editor(source, key=f"curve:{revision}", hide_index=True,
                            width="stretch", num_rows="dynamic")
    rule["anchors"] = [[float(x) if pd.notna(x) else None for x in pair] for pair in edited.itertuples(index=False, name=None)]
    try:
        validated = Behavior.model_validate(rule)
    except ValueError:
        st.caption("Введите не менее двух опорных точек с возрастающими аргументами.")
        return
    x = np.array([a for a, _ in validated.anchors])
    grid = np.linspace(min(0, x.min()), x.max() if validated.argument != "wealth_rank" else 1, 101)
    fig = figure(245)
    fig.add_scatter(x=grid, y=propensity(validated, grid, 0), mode="lines", name="Без индивидуального отклонения")
    fig.add_scatter(x=x, y=[y for _, y in validated.anchors], mode="markers", name="Опорные точки")
    fig.update_xaxes(title=SIGNAL_UNITS[validated.argument])
    fig.update_yaxes(title="Доля", range=[0, 1.02])
    chart(fig, "draft_curve_chart")


def _open(config):
    e, state, tilt = initialize(config)
    observation = observe(e, state, research=True)
    return {
        "summary": observation.summary, "wealth": observation.people["wealth"],
        "cash": observation.people["cash"], "firm_cash": observation.firms["cash"],
        "capacity": observation.firms["capacity"], "tilt": tilt, "n": config.households,
        "labels": config.measurement.classes.labels, "claims": observation.people["claim_value"],
        "firm_owners": observation.firms["owner_count"], "firm_ownership_hhi": observation.firms["ownership_hhi"],
        "rank_correlation": rank_correlation(observation.people["cash"], observation.people["claim_value"]),
        "target_rank": config.ownership.rank_target,
        "target_cash_gini": config.population.cash_gini_target,
        "target_book_gini": config.population.target_gini,
    }


def checked(config):
    """Validate both schema and feasibility under the actual initial draws."""
    with compute([config]):
        return config, _open(config)


def _show_preview(record):
    if not record:
        return
    s = record["summary"]
    c = st.columns(4)
    for col, (text, value) in zip(c, (
        ("Джини богатства", format_value(s["book_gini"], decimals=5)),
        ("Джини денег", format_value(s["cash_gini"], decimals=5)),
        ("Деньги у фирм", format_value(s["cash_firms"])),
        ("Параметр наклона λ", format_value(record["tilt"], decimals=4)),
    ), strict=True):
        col.metric(text, value, border=True)
    a, b = st.columns(2)
    with a:
        fig = figure(270)
        for field, title in (("cash", "Деньги"), ("wealth", "Балансовое богатство")):
            fig.add_histogram(x=record[field], name=title, opacity=.68)
        fig.update_layout(barmode="overlay")
        fig.update_xaxes(title="CU")
        chart(fig, "preview_household")
    with b:
        fig = figure(270)
        for field, label in (("relative_class_counts", "Относительные"), ("absolute_class_counts", "Абсолютные")):
            if s[field] is not None:
                fig.add_bar(x=list(record["labels"]), y=s[field], name=label)
        if fig.data:
            fig.update_yaxes(title="Человек")
            chart(fig, "preview_strata")
        else:
            st.info("В начальном состоянии выбранный доход ещё не наблюдается.")
    st.caption("Цели: Джини денег " + format_value(record["target_cash_gini"], decimals=4)
               + " · Джини богатства " + format_value(record["target_book_gini"], decimals=4)
               + " · корреляция " + format_value(record["target_rank"], decimals=4))
    ownership = st.columns(4)
    for col, (title, value) in zip(ownership, (
        ("Джини стоимости долей", format_value(s["claim_gini"], decimals=4)),
        ("Без долевого участия", format_value(s["no_ownership_share"], 100, 1, "%")),
        ("Корреляция денег и долей", format_value(record["rank_correlation"], decimals=4)),
        ("Средний HHI долей фирм", format_value(s["mean_within_firm_ownership_hhi"], decimals=4)),
    ), strict=True):
        col.metric(title, value, border=True)
    with st.expander("Распределение собственности на открытии"):
        left, right = st.columns(2)
        with left:
            fig = figure(245)
            fig.add_histogram(x=record["claims"], name="Стоимость долей")
            fig.update_xaxes(title="Балансовая стоимость в CU")
            chart(fig, "preview_claims")
        with right:
            use = np.linspace(0, record["n"] - 1, min(2500, record["n"]), dtype=int)
            fig = figure(245)
            fig.add_scattergl(x=record["cash"][use], y=record["claims"][use], mode="markers",
                              name="Домохозяйства", marker={"size": 4, "opacity": .55})
            fig.update_xaxes(title="Деньги, CU")
            fig.update_yaxes(title="Стоимость долей, CU")
            chart(fig, "preview_cash_claims")
            if record["n"] > len(use):
                st.caption("Для графика показана равномерная выборка ID. Метрики используют всё население.")
    with st.expander("Профиль фирм на открытии"):
        data_table({"ID фирмы": range(len(record["firm_cash"])), "Деньги, CU": record["firm_cash"],
                    "Мощность, товар/мес.": record["capacity"], "Владельцев": record["firm_owners"],
                    "HHI долей": record["firm_ownership_hhi"]})


def page():
    heading("Конфигурация модели", "Параметры сценария, исходные распределения и проверка достижимости.")
    raw = draft()
    revision = st.session_state.get("draft_revision", 0)
    source_key = f"editor_source:{revision}"
    if st.session_state.get("editor_source_key") != source_key:
        st.session_state["editor_source_key"] = source_key
        st.session_state["editor_source"] = {p: get_path(raw, p) for p in SPECIAL}
    saved_source = st.session_state["editor_source"]
    mode = st.radio("Режим параметров", ("Basic", "Advanced", "Research"), horizontal=True,
                    help="Basic — основные параметры. Advanced — полный набор. Research — обозначения, границы и ссылки на уравнения.")
    wanted = st.query_params.get("parameter")
    if wanted in PARAMETERS:
        st.info(f"{display_name(wanted)} · {parameter_hint(wanted)}")
    sections = list(SECTIONS)
    requested_section = SECTIONS[PARAMETERS[wanted]["section"]] if wanted in PARAMETERS else None
    tabs = st.tabs([SECTIONS[s] for s in sections], default=requested_section)
    for section, tab in zip(sections, tabs, strict=True):
        with tab:
            entries = [p for p, meta in PARAMETERS.items() if meta["section"] == section and p not in SPECIAL]
            if section == "Business Configuration":
                for profile, name in PROFILE_LABELS.items():
                    with st.expander(name, expanded=mode == "Basic" and profile in ("capacity", "liquidity_weight")):
                        paths = [p for p in entries if p.startswith(f"business.{profile}.")]
                        for path in paths:
                            if mode != "Basic" or path.endswith((".family", ".center")):
                                set_path(raw, path, scalar_widget(path, get_path(raw, path), revision, mode == "Research"))
                st.caption("Границы размеров задают группы для отчёта. Индивидуальные профили, связанные с размером, доступны с Phase 2.")
                continue
            if section == "Ownership Structure":
                family = scalar_widget("ownership.family", raw["ownership"]["family"], revision, mode == "Research")
                raw["ownership"]["family"] = family
                st.caption("Положительные доли дают право на чистые активы и распределяемую прибыль. Столбцы матрицы суммируются до единицы и фиксируются на весь прогон.")
                controls = {
                    "equal": (), "concentrated": ("ownership.concentration",),
                    "lognormal": ("ownership.log_spread",), "pareto": ("ownership.pareto_shape",),
                    "custom": ("ownership.entries",),
                }[family]
                extra = ("ownership.owner_fraction", "ownership.min_owners", "ownership.max_owners") if family != "custom" else ()
                paths = (*controls, *extra, "ownership.rank_target", "ownership.rank_tolerance")
                columns = st.columns(3)
                for i, path in enumerate(paths):
                    with columns[i % 3]:
                        set_path(raw, path, scalar_widget(path, get_path(raw, path), revision, mode == "Research"))
                if family != "custom":
                    raw["ownership"]["entries"] = []
                else:
                    st.caption("Формат: [[ID домохозяйства, ID фирмы, доля], ...]. ID начинаются с нуля. Задайте все фирмы.")
                st.caption("Корреляция Спирмена относится к начальному денежному остатку и стоимости долей. Проверка покажет фактическую величину или объяснит недостижимость.")
                continue
            if section == "Economy Configuration":
                st.metric("Стартовая денежная масса, CU", format_value(raw["cash_per_person"] * raw["households"]))
            cols = st.columns(3)
            for i, path in enumerate(entries):
                if mode != "Basic" or path in BASIC:
                    with cols[i % 3]:
                        set_path(raw, path, scalar_widget(path, get_path(raw, path), revision, mode == "Research"))
            if section == "Population & Initial Distributions":
                st.caption("Выберите одну цель: Джини денег, Джини балансового богатства или заданное индивидуальное богатство. Для сырого распределения оставьте цели пустыми (null). Настройка долей находится на отдельной вкладке.")
            if section == "Social Stratification":
                left, right = st.columns([1, 3])
                with left:
                    preset = st.selectbox("Пресет числа классов", [3, 5, 6, 10], index=2)
                with right:
                    st.caption("Первая строка начинается с нижнего края шкалы. Границы в остальных строках относятся к началу соответствующего класса.")
                if st.button("Применить пресет классов"):
                    raw["measurement"]["classes"] = class_preset(preset, raw["measurement"]["classes"]["measure"]).model_dump(mode="json")
                    replace_draft(raw)
                    st.rerun()
                for p in SPECIAL - {"behavior.anchors"}:
                    set_path(raw, p, saved_source[p])
                raw["measurement"]["classes"] = _group_controls(raw, revision)
            if section == "Behavioral Functions":
                shape = st.selectbox("Шаблон кривой", ["Плоская", "Возрастающая", "Убывающая"])
                if st.button("Задать шаблон кривой"):
                    ymax = {"Плоская": (.8, .8), "Возрастающая": (.62, .98), "Убывающая": (.98, .62)}[shape]
                    extent = {
                        "wealth_rank": 1, "real_wealth": max(1., raw["cash_per_person"] * 2),
                        "lagged_real_income": max(1., raw["labor"]["wage"] * 2), "resilience": 12,
                    }[raw["behavior"]["argument"]]
                    raw["behavior"]["anchors"] = [[0, ymax[0]], [extent, ymax[1]]]
                    replace_draft(raw)
                    st.rerun()
                raw["behavior"]["anchors"] = saved_source["behavior.anchors"]
                _curve(raw, revision)
                st.caption("Коэффициент действует на зарплатный сигнал. Накопления выше денежного резерва расходуются по отдельной ставке. Порог потребностей и доступная касса ограничивают локальную реакцию. Подробнее на странице математической модели.")
            if section == "Social Mobility":
                st.caption("Матрицы наблюдаемых переходов доступны после прогона. Динамика навыков и полные индивидуальные истории появятся позже.")
            if section == "Institutions & Policy":
                st.caption("Казначейство не участвует в расчётах. Налоги, трансферты и кредитование недоступны.")
    st.session_state.draft = raw

    st.divider()
    st.subheader("Проверка и подтверждение")
    columns = st.columns([1, 1, 3])
    preview = columns[0].button("Проверить и показать старт", help="Проверяет черновик и показывает инициализированное общество без запуска прогонов.")
    confirm = columns[1].button("Подтвердить конфигурацию", type="primary", help="Фиксирует текущий снимок. Запуск выполняется отдельно на странице «Симуляция».")
    if preview or confirm:
        try:
            config, result = checked(Scenario.model_validate(raw))
        except ValueError as error:
            st.error(str(error))
        else:
            st.session_state.preview = config.snapshot()[1], result
            if confirm:
                st.session_state.confirmed = config.snapshot()
                st.success("Конфигурация подтверждена. Запуск доступен на странице «Симуляция».")
    shown = st.session_state.get("preview")
    if shown:
        try:
            current = Scenario.model_validate(raw).snapshot()[1]
        except ValueError:
            current = None
        if shown[0] == current:
            _show_preview(shown[1])
        else:
            st.caption("Для текущего черновика нужно обновить предварительный просмотр.")

    with st.expander("Сохранение, импорт и сравнение сценариев"):
        _scenario_tools(raw)


def _scenario_tools(raw):
    left, center, right = st.columns(3)
    with left:
        name = st.text_input("Название сохраняемого сценария")
        if st.button("Сохранить сценарий"):
            try:
                data, _ = checked(Scenario.model_validate(raw))
                metadata = save_scenario(name, data)
                st.success(f"Сохранён {metadata['id'][:8]}")
            except (OSError, ValueError) as error:
                st.error(str(error))
        imported = st.file_uploader("Файл сценария JSON", type=["json"])
        if st.button("Импортировать JSON", disabled=imported is None):
            try:
                config, _ = checked(Scenario.model_validate_json(imported.getvalue()))
                replace_draft(config)
                st.rerun()
            except ValueError as error:
                st.error(str(error))
        try:
            export = Scenario.model_validate(raw).model_dump(mode="json")
        except ValueError:
            st.caption("Экспорт доступен после исправления полей.")
        else:
            st.download_button("Экспорт JSON", encode(export), file_name="scenario.json", mime="application/json")
    with center:
        items = {item["id"]: item for item in listed("scenarios")}
        if items:
            sid = st.selectbox("Сохранённый сценарий", list(items),
                               format_func=lambda key: f"{items[key]['name']} · {key[:8]}")
            try:
                saved = load_scenario(sid)
                if st.button("Загрузить в черновик"):
                    replace_draft(saved)
                    st.rerun()
                if st.button("Дублировать сохранённый"):
                    meta = save_scenario(name.strip() or f"{items[sid]['name']} — копия", saved)
                    st.success(f"Копия {meta['id'][:8]}")
                if st.checkbox("Различия с черновиком"):
                    diff = changes(saved, Scenario.model_validate(raw))
                    if diff:
                        data_table([{"Параметр": item["path"], "Сохранённый": str(item["left"]), "Черновик": str(item["right"])} for item in diff])
                    else:
                        st.caption("Различий нет.")
            except (OSError, ValueError) as error:
                st.error(str(error))
        else:
            st.caption("Локальная библиотека сценариев пока пуста.")
    with right:
        options = [("Базовая конфигурация", None, None)]
        for label, arms in DEMONSTRATIONS.items():
            options.extend((f"{label} · {arm}", label, arm) for arm in arms)
        for label in OWNERSHIP_DESIGNS:
            options.extend((f"{label} · {arm}", label, arm) for arm in ARM_NAMES[label])
        _, label, arm = st.selectbox("Именованный пресет", options, format_func=lambda row: row[0])
        if st.button("Загрузить пресет"):
            replace_draft(Scenario() if label is None else (ownership_design(label)[arm] if label in OWNERSHIP_DESIGNS else demo(label)[arm]))
            st.rerun()
        path = st.selectbox("Сброс отдельного параметра", list(PARAMETERS), format_func=display_name)
        if st.button("Сбросить выбранный параметр"):
            set_path(raw, path, get_path(Scenario().model_dump(mode="json"), path))
            replace_draft(raw)
            st.rerun()
        if st.button("Сбросить весь черновик"):
            replace_draft(Scenario())
            st.rerun()
