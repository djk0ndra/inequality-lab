"""Formal model, linked registries and conditional rule probes."""

import json

import numpy as np
import pandas as pd
import streamlit as st

from .cloud import compute

from ..config import Scenario
from ..explorer import PROBES, evaluate
from ..model_export import export_model
from ..model_spec import (BLOCKS, DYNAMICS, DYNAMICS_NOTE, EQUATIONS, INDEX, PARAMETERS, SECTIONS, UNAVAILABLE,
                          VARIABLES, dictionary, equations_for, paths_for, source_ref, timeline)
from ..web_schema import dictionary_headers
from .common import chart, data_table, draft, figure, format_value, get_path, heading, page_link, replace_draft, set_path
from .configure import display_name, SIGNAL_UNITS


def card(eq, source=True):
    st.subheader(f"{eq.id} · {eq.title}")
    st.caption(f"{eq.kind} · {eq.status}")
    st.latex(eq.latex)
    st.write(eq.interpretation)
    with st.expander("Переменные, параметры и код"):
        data_table([{"Символ": VARIABLES[v].symbol, "Значение": VARIABLES[v].name,
                     "Единица": VARIABLES[v].unit, "Момент": VARIABLES[v].timing} for v in eq.variables])
        for path in paths_for(eq):
            meta = PARAMETERS[path]
            page_link("configuration", f"{display_name(path)} · {meta['unit']}", {"parameter": path})
        if source:
            path, line, code = source_ref(eq)
            st.caption(f"{path}:{line}")
            st.code(code, language="python", line_numbers=True, height=235)


def _equations():
    col, right = st.columns([1, 1])
    requested = st.query_params.get("equation")
    requested_param = st.query_params.get("parameter")
    choices = ["", *PARAMETERS]
    parameter = col.selectbox("Найти уравнения по параметру", choices,
                             index=choices.index(requested_param) if requested_param in PARAMETERS else 0,
                             format_func=lambda p: display_name(p) if p else "Все параметры")
    allowed = set(equations_for(parameter)) if parameter else set(INDEX)
    options = [eq.id for eq in EQUATIONS if eq.id in allowed]
    if not options:
        st.info("Для этого параметра нет связанной карточки.")
        return
    selected = right.selectbox("Уравнение или алгоритм", options, index=options.index(requested) if requested in options else 0,
                               format_func=lambda code: f"{code} · {INDEX[code].title}")
    eq = INDEX[selected]
    st.caption(f"Блок {eq.id[0]} · {BLOCKS[eq.id[0]]}")
    card(eq)
    with st.expander("Указатель блоков"):
        data_table([{"Блок": f"{code} · {label}", "Карточки": ", ".join(eq.id for eq in EQUATIONS if eq.id[0] == code)}
                    for code, label in BLOCKS.items()])


def _explore(config):
    code = st.selectbox("Исследуемая функция", list(PROBES),
                        format_func=lambda k: f"{k} · {PROBES[k].title}", key="probe_function")
    probe = PROBES[code]
    st.latex(INDEX[code].latex)
    st.caption("Условный срез при фиксированных остальных входах. Для фирм используются исходные значения выбранной фирмы. Цена и прогноз на графиках показывают одно обновление после первого месяца.")
    if code == "A-02":
        st.caption("Меняется стоимость выбранной фирмы. Касса домохозяйства и балансовая стоимость остальных фирм фиксированы в этом срезе.")
    baseline = config.model_dump(mode="json")
    hash_ = config.snapshot()[1][:12]
    candidate = config.model_dump(mode="json")
    changed_paths = []
    with st.expander("Коэффициенты сценария", expanded=True):
        columns = st.columns(3)
        inputs_ok = True
        for i, path in enumerate(probe.paths):
            with columns[i % 3]:
                value = get_path(baseline, path)
                token = st.text_input(display_name(path), json.dumps(value, ensure_ascii=False),
                                      help=f"{PARAMETERS[path]['unit']} · {PARAMETERS[path]['domain']}",
                                      key=f"probe:{hash_}:{code}:{path}")
                try:
                    changed = json.loads(token)
                except ValueError:
                    inputs_ok = False
                    st.caption("Введите значение в формате JSON.")
                    continue
                if changed != value:
                    set_path(candidate, path, changed)
                    changed_paths.append(path)
                st.caption(f"Контроль: {value}")
    trial = None
    if inputs_ok:
        try:
            trial = Scenario.model_validate(candidate)
        except ValueError as error:
            st.error(str(error))
    if trial is None:
        return
    x_max = probe.domain[1]
    unit = probe.x
    if code == "H-01":
        if trial.behavior.argument != config.behavior.argument:
            st.caption("Аргумент изменён. Сравнение кривых на общей оси станет доступно при совпадающих единицах.")
        unit = SIGNAL_UNITS[trial.behavior.argument]
        x_max = 1. if trial.behavior.argument == "wealth_rank" else max(1., *(x for x, _ in trial.behavior.anchors),
                                                                         *(x for x, _ in config.behavior.anchors))
    settings, plot = st.columns([1, 2.8])
    with settings:
        maximum = (1.0 if code == "H-01" and trial.behavior.argument == "wealth_rank" else 1e12)
        limit = st.number_input("Верхняя граница графика", value=float(x_max), min_value=.000001,
                                max_value=maximum, key=f"probe_limit:{code}:{trial.behavior.argument}:{hash_}")
        point = st.number_input("Аргумент для расчёта", value=float(min(limit, x_max / 2)), min_value=0.0, max_value=maximum,
                                key=f"probe_x:{code}:{trial.behavior.argument}:{hash_}")
        context = {
            key: st.number_input(label, value=float(default), min_value=float(min_),
                                 max_value=1. if key in ("offset_z", "tightness") else None, key=f"probe_context:{code}:{key}")
            for key, label, default, min_ in probe.context
        }
        firm = st.number_input("Индекс фирмы", min_value=0, max_value=config.firms - 1, value=0,
                               key=f"probe_firm:{hash_}") if code.startswith(("F-", "L-", "A-")) else 0
        household = st.number_input("ID домохозяйства", min_value=0, max_value=config.households - 1, value=0,
                                    key=f"probe_household:{hash_}") if code == "A-02" else 0
    comparable = code != "H-01" or trial.behavior.argument == config.behavior.argument
    try:
        xs = np.linspace(0, limit, 160)
        x = np.r_[xs, point]
        with compute([config, trial]):
            control = evaluate(code, config, x, context, firm, household=household) if comparable else None
            user = evaluate(code, trial, x, context, firm, household=household)
    except ValueError as error:
        st.error(str(error))
        return
    with plot:
        fig = figure(345)
        if control is not None:
            fig.add_scatter(x=xs, y=control[:-1], name="Контроль", mode="lines", line={"dash": "dash"})
        fig.add_scatter(x=xs, y=user[:-1], name="Черновик функции", mode="lines")
        fig.add_scatter(x=[point], y=[user[-1]], name="Выбранная точка", mode="markers")
        fig.update_xaxes(title=unit)
        fig.update_yaxes(title=probe.y)
        chart(fig, f"probe-chart:{code}")
    left, right, action = st.columns([1, 1, 2])
    left.metric("Результат контроля", format_value(None if control is None else control[-1], decimals=4), border=True)
    right.metric("Результат черновика", format_value(user[-1], decimals=4), border=True)
    if action.button("Перенести в сценарий", type="primary", disabled=not changed_paths,
                     help="Apply to Scenario переносит значения в черновик и не запускает симуляцию."):
        replace_draft(trial)
        st.session_state["applied_probe"] = True
        st.rerun()


def _structure():
    st.subheader("Карта взаимосвязей")
    st.graphviz_chart('''
    digraph G {
      graph [rankdir=LR,bgcolor=transparent,nodesep=.42,ranksep=.55];
      node [shape=box,style="rounded,filled",fontname="Helvetica",fontcolor="#243047",color="#CAD7E5",fillcolor="#F3F6FA"];
      edge [fontname="Helvetica",fontsize=10,color="#6889A5",fontcolor="#446784"];
      F [label="F · Фирмы"];
      L [label="L · Труд"];
      H [label="H · Домохозяйства"];
      G [label="G · Товары"];
      A [label="A · Собственность"];
      B [label="B · Сверка"];
      S [label="S · Классы"];
      M [label="M · Агрегаты"];
      I [label="I · Казначейство\nФиксированное состояние"];
      F -> L [label="вакансии"];
      L -> H [label="зарплата"];
      H -> G [label="бюджет"];
      F -> G [label="цены, товар"];
      G -> F [label="выручка и заявки"];
      F -> A [label="прибыль"];
      A -> H [label="дивиденды"];
      { H G A I } -> B;
      B -> { S M } [label="проверенное состояние"];
    }''', width="stretch")
    st.subheader("Порядок одного месяца")
    rows = timeline()
    data_table([{"Шаг": i, "Момент": "Открытие" if stage == "planning" else "Закрытие" if stage in ("reconciliation", "measurement") else "Внутри месяца",
                 "Операция": title, "Уравнение": eq} for i, stage, title, eq in rows])
    st.caption("Ядро сначала сверяет остатки и ВВП по трём сторонам, затем публикует богатство, классификацию и статистику. Оценки богатства внутри сверки не используются как новые поведенческие входы того же месяца.")
    data_table([{"Открытие": "Деньги, товары, прошлые цены и заявки, прошлые контракты и доход",
                 "Внутри": "Вакансии, работники, выпуск, зарплаты, покупки, прибыль и дивиденды",
                 "Закрытие": "Деньги, остатки товара, стоимость долей, доход, классы и агрегаты"}])


def page():
    heading("Математическая модель", "Стохастическая модель перехода · уравнения, алгоритмы и словарь.")
    try:
        config = Scenario.model_validate(draft())
    except ValueError:
        config = None
    with st.container(border=True):
        st.latex(DYNAMICS)
        st.caption(DYNAMICS_NOTE)
    applied = st.session_state.pop("applied_probe", False)
    if applied:
        st.success("Значения перенесены в черновик. Подтвердите конфигурацию перед запуском.")
    default = "Исследователь" if applied else "Уравнения" if st.query_params.get("parameter") or st.query_params.get("equation") else None
    a, b, c, d, e = st.tabs(["Постановка", "Уравнения", "Исследователь", "Словарь", "Структура и экспорт"], default=default)
    with a:
        for key, (title, description) in SECTIONS.items():
            with st.expander(title, expanded=key in ("question", "environment", "state", "initial")):
                st.write(description)
        for code, (label, phase, status) in UNAVAILABLE.items():
            st.caption(f"{code} · {label} · {status}, {phase}")
    with b:
        _equations()
    with c:
        if config is not None:
            _explore(config)
        else:
            st.info("Исправьте ошибки черновика для исследования функций.")
    with d:
        frame = pd.DataFrame(dictionary(), columns=dictionary_headers)
        filter_ = st.text_input("Поиск по словарю")
        if filter_:
            matches = frame.astype(str).apply(lambda col: col.str.contains(filter_, case=False, regex=False)).any(axis=1)
            frame = frame[matches]
        data_table(frame, height=510)
    with e:
        _structure()
        if config is not None:
            st.subheader("Экспорт спецификации")
            cols = st.columns(2)
            for col, extension, mime in zip(cols, ("md", "tex"), ("text/markdown", "application/x-tex"), strict=True):
                kind = "Markdown" if extension == "md" else "LaTeX"
                col.download_button(kind, export_model(config, extension), file_name=f"inequality-lab-model.{extension}", mime=mime)
        else:
            st.caption("Для экспорта нужна валидная конфигурация.")
