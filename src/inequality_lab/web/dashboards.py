"""Result pages using stored observations only."""

import json

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ..analytics import lorenz
from ..config import Scenario
from ..research import fractional_shares, period_metrics, quantile_groups, transitions, wealth_bridge
from .onboarding import TERMS
from .common import chart, data_table, figure, format_value, heading, label_value, lines, month_window, selected_run

WEALTH_NAMES = {"cash": "Деньги", "wealth": "Балансовое богатство",
                "adjusted_wealth": "Скорректированное богатство", "income": "Доход",
                "claim_value": "Стоимость долей", "dividend_income": "Дивидендный доход"}
GINIS = {"cash_gini": "Деньги", "income_gini": "Доход", "book_gini": "Балансовое богатство",
         "adjusted_book_gini": "Скорректированное богатство"}
SIZES = ("Малые", "Средние", "Крупные")


def _prepared(title, caption):
    heading(title, caption)
    data = selected_run()
    if data is None:
        return None
    return data, period_metrics(data), Scenario.model_validate_json(data["configuration"])


def _metrics(data, keys):
    columns = st.columns(len(keys))
    for col, (key, label, scale, suffix, decimals) in zip(columns, keys):
        term = TERMS.get(key) or (TERMS["gini"] if key.endswith("_gini") else None)
        col.metric(label, format_value(data.get(key), scale, decimals, suffix), border=True,
                   help=term[1] if term else None)


def macro():
    ready = _prepared("Макроэкономика", "Выпуск, цены, рынок труда и использование мощностей.")
    if not ready:
        return
    _, all_rows, config = ready
    rows = month_window(all_rows, "macro_window")
    units = st.radio("Денежные агрегаты", ["Всего", "На домохозяйство"], horizontal=True, key="macro_units")
    scale = 1. / config.households if units == "На домохозяйство" else 1.
    last = rows[-1]
    _metrics(last, [("gdp_real", "Реальный ВВП", scale, "", 1), ("gdp_nominal", "Номинальный ВВП", scale, "", 1),
                    ("unemployment", "Безработица", 100, "%", 1), ("inflation", "Инфляция за месяц", 100, "%", 2),
                    ("capacity_utilization", "Загрузка мощностей", 100, "%", 1)])
    panels = [
        ("Выпуск и потребление", {"gdp_real": "Реальный ВВП", "gdp_nominal": "Номинальный ВВП",
                                  "consumption": "Номинальное потребление", "real_consumption": "Реальное потребление"}, "CU", scale),
        ("Рост и инфляция", {"real_growth": "Рост реального ВВП", "inflation": "Инфляция"}, "% / мес.", 100),
        ("Занятость", {"employment": "Занятые"}, "Человек", 1),
        ("Безработица", {"unemployment": "Безработица"}, "%", 100),
        ("Цены", {"cpi": "Индекс цен (база = 1)", "unit_value": "Цена единицы по сделкам, CU"}, "Индекс / CU", 1),
        ("Оплата труда", {"mean_real_wage": "Средняя реальная зарплата"}, "Базовые CU", 1),
        ("Производительность", {"labor_productivity": "Товар на занятого"}, "Товар/чел.", 1),
        ("Доли дохода", {"gdp_wage_share": "Оплата труда", "surplus_share": "Операционная прибыль"}, "% ВВП", 100),
        ("Товарные запасы", {"unsold_inventory": "Непроданный товар"}, "Товар", 1),
        ("Использование мощностей", {"capacity_utilization": "Доля фактического выпуска в мощности"}, "%", 100),
    ]
    for i, (title, columns, unit, multiplier) in enumerate(panels):
        if not i % 2:
            grid = st.columns(2)
        with grid[i % 2]:
            st.subheader(title)
            lines(rows, columns, f"macro_{i}", unit, {key: multiplier for key in columns})


def _snapshot_pair(data, key):
    snapshots = {p["month"]: p for p in data["snapshots"]}
    dates = list(snapshots)
    if len(dates) < 2:
        st.caption("К закрытию ещё нет отдельного сохранённого снимка.")
        return snapshots[dates[0]], snapshots[dates[0]]
    start, end = st.select_slider("Границы анализа по сохранённым снимкам", dates, value=(dates[0], dates[-1]), key=key)
    return snapshots[start], snapshots[end]


def population():
    ready = _prepared("Население и неравенство", "Деньги, доходы, стоимость долей и балансовое изменение богатства.")
    if not ready:
        return
    data, all_rows, cfg = ready
    rows = month_window(all_rows, "population_window")
    labels = cfg.measurement.classes.labels
    _metrics(rows[-1], [(key, f"Джини · {title}", 1, "", 4) for key, title in GINIS.items()])
    if "claim_gini" in rows[-1]:
        _metrics(rows[-1], [("claim_gini", "Джини стоимости долей", 1, "", 4),
                             ("dividend_gini", "Джини дивидендов", 1, "", 4),
                             ("no_ownership_share", "Без долевого участия", 100, "%", 1),
                             ("mean_within_firm_ownership_hhi", "Средний HHI долей фирм", 1, "", 4)])
    st.subheader("Динамика распределений")
    a, b = st.columns(2)
    with a:
        lines(rows, GINIS | {"claim_gini": "Доли", "dividend_gini": "Дивиденды"}, "population_gini", "Джини")
    with b:
        lines(rows, {"mean_real_income": "Средний доход", "median_real_income": "Медианный доход",
                     "mean_real_book_wealth": "Среднее богатство", "median_real_book_wealth": "Медианное богатство"},
              "population_levels", "Базовые CU")
    fig = figure(280)
    for i, label in enumerate(labels):
        values = [None if r["absolute_class_counts"] is None else r["absolute_class_counts"][i] for r in rows]
        if any(v is not None for v in values):
            fig.add_scatter(x=[r["month"] for r in rows], y=values, stackgroup="classes", mode="lines", name=label)
    if fig.data:
        st.subheader("Численность абсолютных классов")
        fig.update_yaxes(title="Человек")
        chart(fig, "population_strata")
    start, end = _snapshot_pair(data, "population_pair")
    field = st.selectbox("Величина распределения", list(WEALTH_NAMES), format_func=WEALTH_NAMES.get)
    log = st.checkbox("Логарифм положительных значений", key="population_log")
    hist, inequality = st.columns(2)
    fig_hist, fig_lorenz = figure(320), figure(320)
    share_rows = []
    cpi = {r["month"]: r["cpi"] for r in all_rows}
    for snapshot in {s["month"]: s for s in (start, end)}.values():
        m = snapshot["month"]
        arr = snapshot["households"].get(field)
        if arr is None:
            st.caption(f"Месяц {m}. Эта величина отсутствует в снимке.")
            continue
        values = np.asarray(arr) / cpi[m]
        shares = fractional_shares(values)
        share_rows.append({"Месяц": m, "Top 1%": format_value(shares["top_1"], 100, 2, "%"),
                           "Top 10%": format_value(shares["top_10"], 100, 2, "%"),
                           "Bottom 50%": format_value(shares["bottom_50"], 100, 2, "%"),
                           "Среднее": values.mean(), "Медиана": np.median(values), "Нулевых": int((values == 0).sum())})
        hist_values = np.log10(values[values > 0]) if log else values
        if len(hist_values):
            fig_hist.add_histogram(x=hist_values, name=f"Месяц {m}", opacity=.66, histnorm="percent")
        curve = lorenz(values)
        if curve is not None:
            fig_lorenz.add_scatter(x=curve[0], y=curve[1], name=f"Месяц {m}", mode="lines")
    with hist:
        st.subheader("Распределение")
        if fig_hist.data:
            fig_hist.update_layout(barmode="overlay")
            fig_hist.update_xaxes(title="log₁₀ базовых CU" if log else "Базовые CU")
            fig_hist.update_yaxes(title="Наблюдения, %")
            chart(fig_hist, "population_hist")
        else:
            st.info("Нет значений для гистограммы в выбранной шкале.")
    with inequality:
        st.subheader("Кривая Лоренца")
        if fig_lorenz.data:
            fig_lorenz.add_scatter(x=[0, 1], y=[0, 1], line={"dash": "dot", "color": "#8C9BAA"}, name="Равное распределение")
            fig_lorenz.update_xaxes(title="Накопленная доля населения")
            fig_lorenz.update_yaxes(title="Накопленная доля величины")
            chart(fig_lorenz, "population_lorenz")
        else:
            st.info("Кривая отсутствует при нулевой сумме или ненаблюдаемом доходе.")
    if share_rows:
        data_table(share_rows)
    people = end["households"]
    st.subheader("Доход по классам и структура собственности")
    groups = people["absolute_class"]
    if people["income"] is not None and groups is not None:
        df = pd.DataFrame({"Класс": [labels[i] for i in groups],
                           "Реальный доход": np.asarray(people["income"]) / cpi[end["month"]]})
        fig = figure(290)
        for label in labels:
            incomes = df.loc[df["Класс"] == label, "Реальный доход"]
            if len(incomes):
                fig.add_box(y=incomes, name=label, boxpoints=False)
        fig.update_yaxes(title="Базовые CU")
        chart(fig, "population_income_class")
    else:
        st.caption("Наблюдения дохода и классов для этой границы отсутствуют.")
    if groups is not None and people.get("wages") is not None:
        income = []
        for i, label in enumerate(labels):
            mask = np.asarray(groups) == i
            wage = float(np.asarray(people["wages"])[mask].sum())
            dividend = float(np.asarray(people["dividend_income"])[mask].sum())
            income.append({"Класс": label, "Человек": int(mask.sum()), "Зарплаты, CU": wage,
                           "Дивиденды, CU": dividend, "Доля дивидендов, %": None if wage + dividend == 0 else 100 * dividend / (wage + dividend)})
        data_table(income)
    structure = data.get("ownership_structure")
    if structure:
        st.caption("Корреляция денег и стоимости долей на открытии: " +
                   format_value(structure["cash_claim_spearman"], decimals=4))
    elif data.get("ownership") is not None:
        st.caption("Исторический прогон Phase 1B с одинаковыми долями.")
    firms = end["firms"]
    if "owner_count" in firms:
        with st.expander("Владельцы и HHI долей по фирмам"):
            data_table({"ID фирмы": range(len(firms["owner_count"])), "Владельцев": firms["owner_count"],
                        "HHI долей": firms["ownership_hhi"]})
    st.subheader("Балансовое разложение изменения богатства")
    grouping = st.radio("Фиксация групп в начале периода", ("absolute_class", "relative_class"),
                        format_func=lambda k: "Абсолютные" if k == "absolute_class" else "Относительные", horizontal=True)
    bridge = wealth_bridge(start, end, len(labels), grouping)
    if bridge is None:
        st.info("В первом снимке выбранный критерий ещё не наблюдается. Выберите более позднюю границу.")
        return
    data_table({"Класс на старте": labels, "Человек": bridge["people"].astype(int),
                "Зарплаты": bridge["wages"], "Дивиденды": bridge["dividend_income"], "Потребление": -bridge["spending"],
                "Δ стоимости долей": bridge["equity_change"], "из неё удержанная прибыль": bridge["retained_earnings"],
                "из неё переоценка": bridge["revaluation"], "Δ богатства": bridge["actual_change"], "Остаток по долям": bridge["equity_residual"], "Остаток по богатству": bridge["residual"]})
    st.caption("Суммы в номинальных CU. Зарплаты + дивиденды − потребление + изменение стоимости долей = изменение богатства. Удержанная прибыль и переоценка раскрывают состав изменения долей. Разложение описывает балансы фиксированных групп.")


def business():
    ready = _prepared("Фирмы и рынки", "Концентрация продаж, сделки, фактическая загрузка и отчёты отдельных фирм.")
    if not ready:
        return
    data, all_rows, _ = ready
    rows = month_window(all_rows, "business_window")
    _metrics(rows[-1], [("hhi", "HHI", 1, "", 4), ("cr4", "CR4", 100, "%", 1),
                        ("cash_firms", "Касса фирм, CU", 1, "", 1), ("operating_surplus", "Операционная прибыль, CU", 1, "", 1)])
    for ix, (name, specs, unit) in enumerate([
        ("Концентрация продаж", {"hhi": "HHI", "cr4": "CR4"}, "Доля"),
        ("Финансы фирм", {"cash_firms": "Касса", "operating_surplus": "Прибыль", "dividend_total": "Дивиденды"}, "CU"),
        ("Цена сделки", {"unit_value": "Цена по сделкам"}, "CU/товар"),
        ("Запасы и продажи", {"unsold_inventory": "Товар на закрытии", "traded_units": "Продано"}, "Товар"),
    ]):
        if ix % 2 == 0:
            cols = st.columns(2)
        with cols[ix % 2]:
            st.subheader(name)
            lines(rows, specs, f"business_{ix}", unit)
    st.subheader("Распределение фирм по размеру")
    fig = figure(265)
    for ix, label in enumerate(SIZES):
        fig.add_scatter(x=[r["month"] for r in rows], y=[r["firm_size_counts"][ix] for r in rows],
                        name=label, stackgroup="sizes", mode="lines")
    fig.update_yaxes(title="Фирмы")
    chart(fig, "business_size")
    snaps = {item["month"]: item["firms"] for item in data["snapshots"]}
    month = st.selectbox("Снимок фирм", list(snaps), index=len(snaps) - 1)
    firms = snaps[month]
    size, employees = np.asarray(firms["size_class"]), np.asarray(firms["employees"])
    output = firms.get("output")
    if output is not None:
        output = np.asarray(output)
    by_size = []
    for ix, label in enumerate(SIZES):
        group = size == ix
        e = int(employees[group].sum())
        q = None if output is None else float(output[group].sum())
        by_size.append({"Размер": label, "Фирм": int(group.sum()), "Занятых": e, "Выпуск": q,
                        "Товар на занятого": q / e if q is not None and e else None})
    data_table(by_size)
    df = pd.DataFrame({"Фирма": range(len(size)), "Размер": [SIZES[i] for i in size], "Занятость": employees,
                       "Цена": firms["price"], "Касса": firms["cash"], "Запасы": firms["inventory"], "Выпуск": output,
                       "Прибыль": firms.get("surplus"), "Дивиденды": firms.get("dividends"),
                       "Владельцев": firms.get("owner_count"), "HHI долей": firms.get("ownership_hhi")})
    if (sales := firms.get("revenue")) is not None and sum(sales):
        df["Рыночная доля, %"] = 100 * np.asarray(sales) / sum(sales)
    data_table(df, height=290)
    firm = st.number_input("ID фирмы для истории", 0, len(size) - 1, value=0)
    history = [{"month": m, **{metric: values[firm] for metric, values in row.items() if values is not None}}
               for m, row in snaps.items()]
    st.caption("История содержит только сохранённые снимки.")
    x, y = st.columns(2)
    with x:
        lines(history, {"cash": "Касса", "surplus": "Прибыль", "dividends": "Дивиденды"}, "firm_cash_history", "CU")
    with y:
        lines(history, {"output": "Выпуск", "inventory": "Запасы", "sales": "Продажи"}, "firm_goods_history", "Товар")
    st.caption("Экономика использует фиксированные права на активы. Вход и выход фирм, физический капитал и торговля долями не входят в v0.2.0.")


def mobility():
    ready = _prepared("Социальная мобильность", "Переходы между сохранёнными состояниями и смена занятости.")
    if not ready:
        return
    data, rows, config = ready
    start, end = _snapshot_pair(data, "mobility_pair")
    left, right = start["households"], end["households"]
    choices = {"relative_class": "Относительные классы", "absolute_class": "Абсолютные классы", "quintile": "Квинтили богатства", "decile": "Децили богатства"}
    mode = st.radio("Группы", list(choices), format_func=choices.get, horizontal=True)
    if mode in ("quintile", "decile"):
        g = 5 if mode == "quintile" else 10
        a, b = (quantile_groups(x["wealth"], g) for x in (left, right))
        labels = [str(i + 1) for i in range(g)]
    else:
        a, b = left[mode], right[mode]
        labels = list(config.measurement.classes.labels)
        g = len(labels)
    if a is None or b is None or start["month"] == end["month"]:
        st.info("Для матрицы нужны два снимка с наблюдаемыми группами.")
    elif g > 80:
        counts = pd.DataFrame({"Откуда": a, "Куда": b}).value_counts(sort=False).rename("Человек").reset_index()
        data_table(counts)
        _mobility_rates(np.asarray(a), np.asarray(b))
    else:
        t = transitions(a, b, g)
        fig = figure(415)
        fig.add_trace(go.Heatmap(z=t["probability"] * 100, x=labels, y=labels, customdata=t["counts"],
                                 colorscale=[[0, "#EEF3F8"], [1, "#315D88"]],
                                 hovertemplate="Из %{y} → %{x}<br>%{z:.1f}% · %{customdata} чел.<extra></extra>"))
        fig.update_xaxes(title="На закрытии")
        fig.update_yaxes(title="На открытии", autorange="reversed")
        chart(fig, "mobility_heatmap")
        _mobility_rates(np.asarray(a), np.asarray(b))
    st.subheader("Трудовая мобильность")
    lines(rows, {"employer_switches": "Смена работодателя", "hires_from_nonemployment": "Выход в занятость",
                 "separations_to_nonemployment": "Выход из занятости"}, "mobility_work", "Человек")
    st.subheader("История выбранного агента")
    agent = st.number_input("ID агента", 0, config.households - 1, value=0)
    cpi = {r["month"]: r["cpi"] for r in rows}
    history = []
    for snap in data["snapshots"]:
        p, m = snap["households"], snap["month"]
        history.append({"month": m, "wealth": p["wealth"][agent] / cpi[m], "cash": p["cash"][agent] / cpi[m],
                        "income": None if p["income"] is None else p["income"][agent] / cpi[m],
                        "Работодатель": p["employer"][agent] if p["employer"][agent] >= 0 else None})
    lines(history, {"wealth": "Реальное богатство", "cash": "Реальные деньги", "income": "Реальный доход"},
          "mobility_household", "Базовые CU")
    data_table(history)
    st.caption("Промежуточные индивидуальные состояния между снимками отсутствуют. Совпадающие значения богатства получают общий серединный ранг.")


def _mobility_rates(a, b):
    _metrics({"up": np.mean(b > a), "down": np.mean(b < a), "stable": np.mean(b == a)},
             [("up", "Вверх", 100, "%", 1), ("down", "Вниз", 100, "%", 1), ("stable", "Без смены группы", 100, "%", 1)])


def diagnostics():
    ready = _prepared("Диагностика модели", "Бухгалтерские остатки, ограничения найма и периоды экономического простоя.")
    if not ready:
        return
    data, all_rows, _ = ready
    rows = month_window(all_rows, "diagnostics_window")
    last = rows[-1]
    _metrics(last, [("desired_slots", "Мест по плану", 1, "", 0), ("posted_slots", "Выставлено вакансий", 1, "", 0),
                    ("unfilled_vacancies", "Незакрытые вакансии", 1, "", 0),
                    ("unplaced_searchers", "Искали без результата", 1, "", 0)])
    st.caption("Разрыв между мощностью и планом отражает прогноз спроса и начальный запас. Кассовая блокировка считается среди фирм с допустимой ценой. Оставшиеся без работы участники поиска и незакрытые вакансии измеряются после matching. Эти показатели имеют разные базы.")
    specs = [
        ("Ограничения до найма", {"demand_slots": "Мощность минус план", "viability_slots": "Места ниже порога выручки",
                                "blocked_payroll_slots": "Заблокировано кассой"}, "Место"),
        ("Результаты поиска", {"unplaced_searchers": "Искали без результата", "unfilled_vacancies": "Незакрытые вакансии",
                              "economic_layoffs": "Отклонённые продления"}, "Количество"),
        ("Неиспользованная мощность и запасы", {"idle_capacity": "Резерв мощности", "unsold_inventory": "Остаток запаса"}, "Товар"),
        ("Нереализованный бюджет", {"unmet_demand": "Неудовлетворённый спрос"}, "CU"),
        ("Ликвидность секторов", {"cash_households": "Касса домохозяйств", "cash_firms": "Касса фирм",
                                 "stranded_liquidity": "Открывающая касса фирм без найма"}, "CU"),
        ("Срабатывание ценовых границ", {"price_floor_firms": "Минимальная цена", "price_ceiling_firms": "Максимальная цена"}, "Фирмы"),
        ("Непрерывный простой", {"no_trade_streak": "Месяцы без сделок", "idle_streak": "Месяцы без сделок, выпуска и занятости"}, "Месяц"),
    ]
    for ix, (title, fields, unit) in enumerate(specs):
        if ix % 2 == 0:
            cols = st.columns(2)
        with cols[ix % 2]:
            st.subheader(title)
            lines(rows, fields, f"diagnostic_{ix}", unit)
    st.subheader("Отклонения бухгалтерских тождеств")
    checks = [{"month": v["month"], **v["accounting_residuals"]} for v in rows if "accounting_residuals" in v]
    if checks:
        lines(checks, {"cash": "Денежная масса", "goods": "Товар", "gdp_expenditure": "ВВП по расходам",
                       "gdp_income": "ВВП по доходам", "equity_bridge": "Балансовая стоимость долей"},
              "diagnostic_residuals", "Абсолютное отклонение")
        data_table(checks, height=250)
    else:
        st.caption("Проверенные месяцы появятся после выполнения шага.")
    if data.get("failure"):
        st.json(data["failure"])
