"""Confirmed paired-scenario runs and distribution of seed-wise effects."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from .cloud import compute

from ..model_spec import PARAMETERS
from ..repository import encode, listed, load, load_scenario, save
from ..research import DEMONSTRATIONS, demo, effects, sweep, validate_arms
from ..scenarios import changes
from ..interventions import COMPOSITION, DESIGN_NOTES, OWNERSHIP_DESIGNS, ownership_design
from .common import chart, data_table, figure, heading

METRICS = {"cumulative_output": "Накопленный физический выпуск", "mean_unemployment": "Средняя безработица",
           "final_book_gini": "Конечный Джини богатства"}
SERIES = {"output": "Физический выпуск", "gdp_real": "Реальный ВВП по базе сценария",
          "unemployment": "Безработица", "book_gini": "Джини балансового богатства",
          "employment_turnover": "Трудовая текучесть", "cash_firms": "Касса фирм"}


def page():
    heading("Лаборатория экспериментов", "Парные дизайны, общие случайные числа и разброс эффектов по seed.")
    compose, results, factorial = st.tabs(["Подготовка и запуск", "Сохранённые сравнения", "Факторный отчёт 2 × 2 × 2"])
    with compose:
        choose = st.selectbox("Дизайн", [*DEMONSTRATIONS, *OWNERSHIP_DESIGNS, "Сохранённые сценарии"])
        _setup(choose)
    with results:
        _review()
    with factorial:
        _factorial_report()


def _setup(choose):
    arms, allowed = None, None
    replicates = st.number_input("Количество парных seeds", min_value=1, value=4, step=1,
                                 help="Каждый seed используется для всех вариантов. Несколько пар позволяют увидеть вариативность разности.")
    if choose in DEMONSTRATIONS:
        arms = demo(choose)
        allowed = sorted({path for options in DEMONSTRATIONS[choose].values() for path in options})
    elif choose in OWNERSHIP_DESIGNS:
        st.caption(DESIGN_NOTES[choose])
        try:
            arms = ownership_design(choose)
        except ValueError as error:
            st.error(str(error))
            return
        base = next(iter(arms.values()))
        allowed = sorted({row["path"] for cfg in arms.values() for row in changes(base, cfg)})
    else:
        library = {m["id"]: m for m in listed("scenarios")}
        options = st.multiselect("Сценарии (первый — контроль)", list(library),
                                 format_func=lambda key: f"{library[key]['name']} · {key[:8]}")
        allowed = st.multiselect("Разрешённые различия", [key for key in PARAMETERS if not key.startswith("numerical.")])
        if len(options) >= 2:
            try:
                arms = {f"{library[i]['name']} · {i[:8]}": load_scenario(i) for i in options}
            except (ValueError, OSError) as error:
                st.error(str(error))
        else:
            st.caption("Сохраните как минимум два сценария на странице конфигурации.")
    if not arms:
        return
    try:
        arms = validate_arms(arms, allowed)
    except ValueError as error:
        st.error(str(error))
        return
    reference = next(iter(arms))
    table = []
    for name, cfg in arms.items():
        for row in changes(arms[reference], cfg):
            table.append({"Сценарий": name, "Параметр": row["path"], "Контроль": str(row["left"]), "Новое значение": str(row["right"])})
    if table:
        data_table(table)
    else:
        st.caption("Все параметры совпадают.")
    fingerprint = (tuple((label, cfg.snapshot()[1]) for label, cfg in arms.items()), int(replicates))
    st.caption(f"Контроль — {reference}. Начальный seed {arms[reference].numerical.seed}. Всего прогонов {len(arms) * replicates}.")
    name = st.text_input("Название эксперимента", value=choose, key=f"experiment-name:{choose}")
    a, b = st.columns(2)
    if a.button("Подтвердить дизайн"):
        st.session_state.confirmed_experiment = fingerprint
    if b.button("Запустить парные прогоны", type="primary",
                disabled=st.session_state.get("confirmed_experiment") != fingerprint):
        progress = st.progress(0)
        try:
            reseed = (lambda seed: ownership_design(choose, seed)) if choose == COMPOSITION else None
            with compute(list(arms.values()), replicates):
                result = sweep(arms, replicates, allowed,
                               lambda n, total: progress.progress(n / total, text=f"Проверено прогонов: {n} / {total}"),
                               reseed_design=reseed)
            meta = save("experiments", name, result)
        except (ValueError, OSError) as error:
            st.error(str(error))
        else:
            st.session_state.last_experiment = meta["id"]
            st.success(f"Результаты сохранены. ID {meta['id'][:12]}")


def _review():
    experiments = {item["id"]: item for item in listed("experiments")}
    if not experiments:
        st.caption("Завершите парный дизайн, чтобы посмотреть результаты.")
        return
    key = st.selectbox("Эксперимент", list(experiments), format_func=lambda i: f"{experiments[i]['name']} · {i[:8]}")
    try:
        _, experiment = load("experiments", key)
    except (ValueError, OSError, EOFError) as error:
        st.error(str(error))
        return
    names = list(experiment["differences"])
    metric = st.selectbox("Показатель результата", list(METRICS), format_func=METRICS.get)
    observations = pd.DataFrame(effects(experiment, metric))
    valid = observations.dropna(subset=["delta"]).copy()
    if not valid.empty:
        summary = []
        for arm, rows in valid.groupby("arm", sort=False):
            diff = rows["delta"].to_numpy(dtype=float)
            q = np.quantile(diff, [.05, .5, .95])
            rel = rows["relative"].dropna()
            summary.append({"Сценарий": arm, "Пар": len(diff), "Δ p05": q[0], "Δ медиана": q[1],
                            "Δ p95": q[2], "Δ мин.": diff.min(), "Δ макс.": diff.max(),
                            "Медиана относительного Δ, %": float(rel.median()) * 100 if len(rel) else None})
        data_table(summary)
    st.caption("Разности считаются внутри seed относительно его контроля. Квантили описывают наблюдаемый разброс. Относительная разность отсутствует, когда значение контроля равно нулю.")
    data_table(observations.rename(columns={"arm": "Сценарий", "status": "Статус", "value": "Значение",
                                            "delta": "Абсолютное Δ", "relative": "Относительное Δ"}), height=250)
    failures = [r["failure"] for r in experiment["runs"] if r.get("failure")]
    if failures:
        st.warning(f"Незавершённых прогонов: {len(failures)}. Сохраняются проверенные месяцы, итоговые разности отсутствуют.")
        st.json(failures)
    series = st.selectbox("Временной ряд", list(SERIES), format_func=SERIES.get)
    seeds = sorted({item["seed"] for item in experiment["runs"]})
    cohort = st.selectbox("Агрегация временных рядов", [None, *seeds], format_func=lambda s: "Медиана и p05–p95" if s is None else f"Seed {s}")
    plot = figure(380)
    for name in names:
        group = [r for r in experiment["runs"] if r["arm"] == name and (cohort is None or r["seed"] == cohort)]
        monthly = {}
        for run in group:
            for p in run["periods"]:
                if (value := p.get(series)) is not None:
                    monthly.setdefault(p["month"], []).append(value)
        if monthly:
            dates = sorted(monthly)
            medians = [np.median(monthly[month]) for month in dates]
            error = None
            if cohort is None:
                error = dict(type="data", symmetric=False,
                             array=[np.quantile(monthly[m], .95)-a for m, a in zip(dates, medians)],
                             arrayminus=[a-np.quantile(monthly[m], .05) for m, a in zip(dates, medians)])
            plot.add_scatter(x=dates, y=medians, name=name, mode="lines", error_y=error)
    plot.update_xaxes(title="Месяц")
    plot.update_yaxes(title=SERIES[series])
    if plot.data:
        chart(plot, f"experiment_series:{key}")
    else:
        st.info("Для выбранного ряда нет наблюдений.")
    st.download_button("Экспорт сравнения JSON", encode(experiment), file_name="paired-experiment.json", mime="application/json")


@st.cache_data(max_entries=2, show_spinner=False)
def _load_factorial(path, stamp):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _factorial_report():
    path = Path(__file__).resolve().parents[3] / "reports" / "phase2a-factorial.json"
    if not path.is_file():
        st.info("Сохранённый факторный отчёт отсутствует.")
        return
    try:
        evidence = _load_factorial(str(path), path.stat().st_mtime_ns)
    except (ValueError, OSError) as error:
        st.error(f"Факторный отчёт недоступен: {error}")
        return
    descriptions = {
        "real_output": "Совокупный реальный выпуск", "real_consumption": "Совокупное реальное потребление",
        "mean_employment": "Средняя занятость, человек", "median_real_wealth": "Конечное медианное реальное богатство",
        "income_gini": "Конечный Джини доходов", "cash_gini": "Конечный Джини денег",
        "book_gini": "Конечный Джини балансового богатства",
    }
    names = {"cash": "Деньги", "ownership": "Собственность", "consumption": "Кривая потребления"}
    records = evidence["results"]
    completed = sum(row["status"] == "completed" for row in records)
    st.caption(f"{len(records)} прогонов · {len(evidence['seeds'])} общих seed на сценарий · {completed} завершено")
    selected = st.selectbox("Результат факторного эксперимента", list(descriptions), format_func=descriptions.get)
    rows = []
    for contrast in evidence["contrasts"]:
        if contrast["outcome"] != selected:
            continue
        interval = contrast["ci95"] or [None, None]
        rows.append({"Эффект": " × ".join(names[k] for k in contrast["contrast"].split("×")),
                     "Парных блоков": contrast["blocks"], "Оценка": contrast["mean"],
                     "MCSE": contrast["mcse"], "95% нижняя": interval[0], "95% верхняя": interval[1]})
    data_table(rows)
    st.caption("Знаки в коде сценария идут в порядке: деньги, собственность, кривая. «+» обозначает высокий Джини денег, концентрацию долей и убывающую кривую соответственно. Интервалы отражают неопределённость Монте-Карло при фиксированных правилах.")
    diagnostics = []
    for arm in sorted({row["arm"] for row in records}):
        group = [row for row in records if row["arm"] == arm]
        outcomes = [row["outcomes"].get(selected) for row in group if row["outcomes"].get(selected) is not None]
        diagnostics.append({"Сценарий": arm, "Наблюдений": len(outcomes), "Среднее": None if not outcomes else float(np.mean(outcomes)),
                            "Месяцы без сделок": sum(row["diagnostics"].get("no_trade_months", 0) for row in group),
                            "Месяцы простоя": sum(row["diagnostics"].get("inactive_months", 0) for row in group)})
    data_table(diagnostics)
    st.download_button("Скачать факторный эксперимент JSON", encode(evidence),
                       file_name="phase2a-factorial.json", mime="application/json")
