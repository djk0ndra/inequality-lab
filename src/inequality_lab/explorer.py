"""Controlled one-function probes using the same kernels as the scheduler."""

from dataclasses import dataclass

import numpy as np

from .config import Scenario
from .rules import (cash_draw, consumption_budget, demand_forecast, dividend,
                    labor_slots, price_update, production, propensity)
from .state import initialize
from .ownership import apply_claims


@dataclass(frozen=True)
class Probe:
    title: str
    x: str
    y: str
    domain: tuple[float, float]
    paths: tuple[str, ...]
    context: tuple[tuple[str, str, float, float], ...] = ()


PROBES = {
    "H-01": Probe("Непрерывная склонность", "Аргумент функции", "Доля", (0, 1),
                  ("behavior.argument", "behavior.anchors", "behavior.enabled", "behavior.constant", "behavior.offset"),
                  (("offset_z", "Доля индивидуального отклонения от максимума", 0, -1),)),
    "H-02": Probe("Расходование накоплений", "Накопления, CU", "Изъятие, CU", (0, 250),
                  ("base_price", "behavior.buffer", "behavior.draw_rate")),
    "H-03": Probe("Потребительский бюджет", "Зарплатный сигнал, CU", "Бюджет, CU", (0, 50),
                  ("base_price", "behavior.needs", "behavior.buffer", "behavior.draw_rate", "behavior.anchors"),
                  (("cash", "Накопления, CU", 60, 0), ("signal", "Аргумент кривой", .5, 0))),
    "F-01": Probe("Ожидания спроса", "Последние первые запросы, товар", "Прогноз, товар", (0, 200),
                  ("initial_utilization", "business.demand_speed.center")),
    "F-02": Probe("Адаптация цен", "План до ограничения, товар", "Новая цена, CU/товар", (0, 220),
                  ("goods.markup", "goods.price_min", "goods.price_max", "labor.wage",
                   "base_price", "business.price_pressure.center", "business.price_cost.center")),
    "F-03": Probe("Выпуск", "Эффективный труд", "Товар/мес.", (0, 160),
                  ("initial_utilization", "business.capacity.center", "business.productivity.center")),
    "A-01": Probe("Дивидендная политика", "Касса после продаж, CU", "Дивиденды, CU", (0, 240),
                  ("business.payout.center", "business.reserve.center"),
                  (("surplus", "Операционная прибыль, CU", 100, -1e9), ("margin", "Кассовая маржа, CU", 70, -1e9))),
    "A-02": Probe("Оценка собственности", "Балансовая стоимость выбранной фирмы, CU", "Богатство домохозяйства, CU",
                  (0, 2000), ("ownership.family", "ownership.owner_fraction", "ownership.concentration", "ownership.log_spread", "ownership.pareto_shape"),
                  (("cash", "Фиксированная касса домохозяйства, CU", 100, 0),)),
    "L-01": Probe("Ограничение найма", "Касса фирмы, CU", "Разрешённых мест", (0, 1500),
                  ("base_price", "labor.wage", "initial_utilization", "business.capacity.center",
                   "business.productivity.center", "business.wage_multiplier.center"),
                  (("tightness", "Доля незакрытых вакансий прошлого месяца", 0, 0),)),
}


def evaluate(code, config: Scenario, x, context=None, firm=0, initialized=None, household=0):
    """Evaluate a conditional slice; the scenario initialization is reproducible."""
    x = np.asarray(x, dtype=float)
    probe = PROBES[code]
    details = {key: default for key, _, default, _ in probe.context} | (context or {})
    economy, state, _ = initialized or initialize(config)
    j = min(firm, config.firms - 1)
    rule, price = config.behavior, config.base_price
    capacity, productivity_ = economy.capacity[j], economy.productivity[j]
    forecast = state.forecast[j]
    target = min(capacity, (1 + config.goods.stock_months) * forecast)
    wage_cost = config.labor.wage * economy.wage_multiplier[j]
    if code == "H-01":
        return propensity(rule, x, details["offset_z"] * rule.offset)
    if code == "H-02":
        return cash_draw(rule.draw_rate, x, rule.buffer, price)
    if code == "H-03":
        cash = details["cash"]
        draw = cash_draw(rule.draw_rate, cash, rule.buffer, price)
        tendency = propensity(rule, details["signal"], 0)
        return consumption_budget(cash + x, rule.needs, price, tendency, x, draw)
    if code == "F-01":
        return demand_forecast(forecast, x, economy.demand_speed[j])
    if code == "F-02":
        return price_update(price, x, capacity, config.goods.markup, wage_cost, productivity_,
                            economy.price_pressure[j], economy.price_cost[j], config.goods.price_min, config.goods.price_max)
    if code == "F-03":
        return production(capacity, productivity_, x, target)[1]
    if code == "A-01":
        return dividend(economy.payout[j], details["surplus"], details["margin"], x, economy.reserve[j])
    if code == "A-02":
        reference = state.firm_cash.copy()
        reference[j] = 0.
        unit = np.zeros_like(reference)
        unit[j] = 1.
        fixed_claims = apply_claims(economy.ownership, reference)[household]
        share = apply_claims(economy.ownership, unit)[household]
        return details["cash"] + fixed_claims + share * x
    if code == "L-01":
        rate = wage_cost * (1 + config.labor.tightness_gain * details["tightness"])
        return labor_slots(config.households, target, productivity_, economy.skills.mean(), price,
                           rate, economy.skills.max(), x)[0]
    raise KeyError(code)
