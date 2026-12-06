"""Pure transition rules shared by the engine and its equation explorer."""

import numpy as np


def propensity(rule, signal, offsets):
    if rule.enabled:
        x, y = zip(*rule.anchors, strict=True)
        slope = np.interp(signal, x, y)
    else:
        slope = rule.constant
    return np.clip(slope + offsets, 0, 1)


def cash_draw(rate, cash, buffer, previous_price):
    return rate * np.maximum(cash - buffer * previous_price, 0)


def consumption_budget(spendable, needs, previous_price, tendency, wage, draw):
    return np.minimum(spendable, np.maximum(needs * previous_price, tendency * wage + draw))


def demand_forecast(previous, requests, speed):
    return (1 - speed) * previous + speed * requests


def price_update(price, target, capacity, markup, wage_cost, productivity, pressure_gain, cost_gain, lower, upper):
    pressure = np.clip((target - capacity) / capacity, -1, 1)
    target_price = (1 + markup) * wage_cost / productivity
    log_price = np.log(price)
    updated = log_price + pressure_gain * pressure + cost_gain * (np.log(target_price) - log_price)
    return np.clip(np.exp(updated), lower, upper)


def labor_slots(population, output, productivity, average_skill, price, wage_rate, max_skill, cash):
    required = np.minimum(population, np.ceil(output / (productivity * average_skill))).astype(int)
    maximum_wage = wage_rate * max_skill
    funded = np.minimum(population, np.floor(cash / maximum_wage)).astype(int)
    funded -= (funded > 0) & (funded * maximum_wage > cash)
    unviable = (required > 0) & (price * productivity < wage_rate)
    desired = np.where(unviable, 0, required)
    return np.minimum(desired, funded), np.maximum(desired - funded, 0), unviable, required, funded


def production(capacity, productivity, labor, planned):
    potential = np.minimum(capacity, productivity * labor)
    return potential, np.minimum(planned, potential)


def dividend(payout, surplus, margin, cash, reserve):
    return np.minimum(
        payout * np.minimum(np.maximum(surplus, 0), np.maximum(margin, 0)),
        np.maximum(cash - reserve, 0),
    )
