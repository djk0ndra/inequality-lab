"""Application state, plotting and formatting shared by pages."""

from copy import deepcopy
from functools import cache

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ..config import Scenario
from ..model_spec import PARAMETERS, equations_for, INDEX, paths_for
from ..repository import listed, load

PALETTE = ("#315D88", "#AB684A", "#43857F", "#786393", "#9A803B", "#657890")
SECTIONS = {
    "Economy Configuration": "Экономика",
    "Population & Initial Distributions": "Население и распределения",
    "Social Stratification": "Социальная стратификация",
    "Behavioral Functions": "Поведенческие функции",
    "Business Configuration": "Фирмы",
    "Ownership Structure": "Структура собственности",
    "Labor & Goods Markets": "Рынки труда и товаров",
    "Social Mobility": "Социальная мобильность",
    "Institutions & Policy": "Институты и политика",
    "Numerical & Advanced Settings": "Численные настройки",
}
VALUE_NAMES = {
    "wealth_rank": "Ранг балансового богатства", "real_wealth": "Реальное балансовое богатство",
    "lagged_real_income": "Реальный доход прошлого месяца", "resilience": "Запас ликвидности в месяцах",
    "wealth": "Балансовое богатство", "cash": "Деньги", "adjusted_wealth": "Скорректированное богатство",
    "income": "Доход", "disposable_income": "Располагаемый доход",
    "uniform": "Равномерное", "gamma": "Гамма", "pareto": "Парето",
    "lognormal": "Логнормальное", "constant": "Постоянное", "joined_tail": "Логнормальное тело + хвост Парето",
    "equal": "Равные доли", "concentrated": "Концентрированное по рангу", "custom": "Пользовательские доли",
    "before_shopping": "Доступна в текущем месяце", "after_shopping": "Доступна со следующего месяца",
}


def label_value(value):
    return VALUE_NAMES.get(value, value)


def draft():
    return deepcopy(st.session_state.setdefault("draft", Scenario().model_dump(mode="json")))


def replace_draft(values):
    if isinstance(values, Scenario):
        values = values.model_dump(mode="json")
    st.session_state.draft = deepcopy(values)
    st.session_state["draft_revision"] = st.session_state.get("draft_revision", 0) + 1


def validated_draft():
    return Scenario.model_validate(draft())


def get_path(data, path):
    for part in path.split("."):
        data = data[part]
    return data


def set_path(data, path, value):
    crumbs = path.split(".")
    for part in crumbs[:-1]:
        data = data[part]
    data[crumbs[-1]] = value


def heading(title, description=None):
    st.title(title)
    if description:
        st.caption(description)
    st.divider()


def format_value(value, scale=1., decimals=2, suffix=""):
    if value is None or not np.isfinite(value):
        return "н/д"
    return f"{value * scale:,.{decimals}f}".replace(",", " ").replace(".", ",") + suffix


def figure(height=340):
    fig = go.Figure()
    fig.update_layout(height=height, colorway=PALETTE, margin=dict(l=12, r=14, t=35, b=20),
                      hovermode="x unified", legend=dict(orientation="h", y=1.03),
                      hoverlabel=dict(namelength=-1))
    fig.update_xaxes(showgrid=False, zeroline=False)
    return fig


def chart(fig, key):
    st.plotly_chart(fig, width="stretch", theme="streamlit", key=key,
                    config={"displaylogo": False, "scrollZoom": False})


def lines(records, metrics, key, y_title="", scales=None):
    fig = figure()
    for item, name in metrics.items():
        fact = (scales or {}).get(item, 1)
        values = [None if row.get(item) is None else row[item] * fact for row in records]
        if any(value is not None for value in values):
            fig.add_scatter(x=[r["month"] for r in records], y=values, name=name, mode="lines")
    if not fig.data:
        st.info("Для этого показателя нет наблюдений в выбранном периоде.")
        return
    fig.update_xaxes(title="Месяц", dtick=None)
    fig.update_yaxes(title=y_title)
    chart(fig, key)


def data_table(data, **kwargs):
    st.dataframe(data if isinstance(data, pd.DataFrame) else pd.DataFrame(data),
                 hide_index=True, width="stretch", **kwargs)


def selection(kind, label, key, preferred=None):
    items = listed(kind)
    if not items:
        return None
    index = {item["id"]: item for item in items}
    default = next((i for i, item in enumerate(items) if item["id"] == preferred), 0)
    return st.selectbox(label, list(index), index=default, key=key,
                        format_func=lambda i: f"{index[i]['name']} · {i[:8]}")


def page_link(path, title, query=None):
    if page := st.session_state.get("_pages", {}).get(path):
        st.page_link(page, label=title, query_params=query)


def selected_run():
    selected = selection("runs", "Прогон", "active_run", st.session_state.get("last_run"))
    if selected is None:
        st.info("Сохранённые прогоны появятся после первого запуска.")
        page_link("simulation", "Открыть симуляцию")
        return None
    cached = st.session_state.get("active_result")
    if not cached or cached[0] != selected:
        try:
            meta, data = load("runs", selected)
        except (OSError, ValueError, EOFError) as error:
            st.error(f"Файл прогона недоступен: {error}")
            return None
        cached = selected, meta, data
        st.session_state.active_result = cached
    _, meta, data = cached
    if data.get("failure"):
        st.warning(f"Показаны только проверенные периоды. {data['failure']['message']}")
    st.caption(f"Эксперимент {meta['id'][:12]} · Конфигурация {data['config_sha256'][:12]}")
    return data


def month_window(records, key):
    dates = [r["month"] for r in records]
    if len(dates) < 2:
        return records
    low, high = st.select_slider("Период, месяцы", dates, value=(dates[0], dates[-1]), key=key,
                                 help="Ограничивает отображаемый период выбранного прогона.")
    return [row for row in records if low <= row["month"] <= high]


@cache
def parameter_hint(path):
    p = PARAMETERS[path]
    ids = equations_for(path)
    lines = [
        p["name"],
        f"Категория: {p['category']}. Единицы: {p['unit']}. "
        f"Допустимые значения: {p['domain']}. По умолчанию: {p['default']}.",
        f"Правило: {p['rule']}.",
    ]
    if ids:
        lines.append("Уравнения: " + "; ".join(f"{i} · {INDEX[i].title}" for i in ids) + ".")
        related = dict.fromkeys(k for i in ids for k in paths_for(INDEX[i]) if k != path)
        if related:
            lines.append("Связанные настройки в этих уравнениях: " + ", ".join(list(related)[:6]) + ".")
    return "\n\n".join(lines)
