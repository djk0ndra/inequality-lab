"""Bounded labor matching and budget-constrained posted-price shopping."""

from dataclasses import dataclass

import numpy as np

from .accounting import totals
from .randomness import Channel, candidates, rng
from .rules import demand_forecast, labor_slots, price_update, production


@dataclass(frozen=True, slots=True)
class Plan:
    prices: np.ndarray
    forecast: np.ndarray
    output: np.ndarray
    wages: np.ndarray
    slots: np.ndarray
    blocked: np.ndarray
    unviable: np.ndarray
    requested: np.ndarray
    funded: np.ndarray


def plan(economy, state):
    c = economy.scenario
    expected = state.forecast
    if state.month:
        expected = demand_forecast(state.forecast, state.requests, economy.demand_speed)
    target = (1. + c.goods.stock_months) * expected - state.inventory
    output = np.clip(target, 0, economy.capacity)
    price = state.prices
    wage_cost = c.labor.wage * economy.wage_multiplier
    if state.month:
        price = price_update(price, target, economy.capacity, c.goods.markup, wage_cost,
                             economy.productivity, economy.price_pressure, economy.price_cost,
                             c.goods.price_min, c.goods.price_max)
    tightness = state.unfilled / np.maximum(1, state.slots)
    wage_rate = wage_cost * (1 + c.labor.tightness_gain * tightness)
    slots, blocked, unviable, required, funded = labor_slots(
        c.households, output, economy.productivity, economy.skills.mean(), price,
        wage_rate, economy.skills.max(), state.firm_cash,
    )
    return Plan(price, expected, output, wage_rate, slots, blocked, unviable, required, funded)


def _lottery(proposals, priority, slots):
    if not len(proposals):
        return np.empty(0, dtype=int)
    order = np.lexsort((priority, proposals))
    sorted_firms = proposals[order]
    index = np.arange(len(order))
    beginning = np.maximum.accumulate(np.where(np.r_[True, sorted_firms[1:] != sorted_firms[:-1]], index, 0))
    return order[index - beginning < slots[sorted_firms]]


@dataclass(frozen=True, slots=True)
class Hiring:
    employer: np.ndarray
    employees: np.ndarray
    wages: np.ndarray
    potential: np.ndarray
    output: np.ndarray
    vacant: np.ndarray
    renewals: int
    layoffs: int
    voluntary_attempts: int
    unmatched_searchers: int


def hire(economy, state, plans):
    c = economy.scenario
    seed = c.numerical.seed
    month = state.month + 1
    vacancies = plans.slots.copy()
    previous = state.employer
    employer = np.full(c.households, -1, dtype=int)
    incumbent = previous >= 0
    voluntary = incumbent & (rng(seed, Channel.VOLUNTARY, month).random(c.households) < c.labor.voluntary_search)
    renewal_draw = rng(seed, Channel.RETENTION, month).random(c.households)
    offered = plans.wages[previous.clip(min=0)] * economy.skills
    renew = np.flatnonzero(incumbent & ~voluntary & (renewal_draw < c.labor.retention) & (offered >= c.labor.reservation))
    renew_priority = rng(seed, Channel.RENEWAL_LOTTERY, month).random(c.households)
    retained = renew[_lottery(previous[renew], renew_priority[renew], vacancies)]
    employer[retained] = previous[retained]
    vacancies -= np.bincount(previous[retained], minlength=c.firms)
    search = (rng(seed, Channel.LABOR_SEARCH, month).random(c.households) < c.labor.search) | voluntary
    for round_ in range(c.labor.rounds):
        available = np.flatnonzero(vacancies)
        workers = np.flatnonzero(search & (employer < 0))
        if not len(available) or not len(workers):
            break
        draw = rng(seed, Channel.LABOR_CANDIDATE, month, round_).random((c.households, c.labor.sample))
        options = candidates(available, c.labor.sample, draw[workers])
        # The candidate order uniformly breaks equal wage offers.
        choice = options[np.arange(len(workers)), plans.wages[options].argmax(axis=1)]
        acceptable = plans.wages[choice] * economy.skills[workers] >= c.labor.reservation
        choice, workers = choice[acceptable], workers[acceptable]
        priority = rng(seed, Channel.LABOR_LOTTERY, month, round_).random(c.households)
        winners = _lottery(choice, priority[workers], vacancies)
        employer[workers[winners]] = choice[winners]
        vacancies -= np.bincount(choice[winners], minlength=c.firms)
    employees = np.flatnonzero(employer >= 0)
    firms = employer[employees]
    wages = plans.wages[firms] * economy.skills[employees]
    labor = totals(firms, economy.skills[employees], c.firms)
    potential, output = production(economy.capacity, economy.productivity, labor, plans.output)
    return Hiring(employer, employees, wages, potential, output,
                  vacancies, len(retained), len(renew) - len(retained), int(voluntary.sum()),
                  int(np.count_nonzero(search & (employer < 0))))


def shop(economy, month, prices, budgets, ledger):
    c = economy.scenario
    seed = c.numerical.seed
    left = budgets.copy()
    first_requests = np.zeros(c.firms)
    first_stockouts = 0
    repeat_orders = 0
    for round_ in range(c.goods.rounds):
        buyers = np.flatnonzero(left > c.numerical.atol)
        available = np.arange(c.firms) if round_ == 0 else np.flatnonzero(ledger.inventory > c.numerical.atol)
        if not len(available) or not len(buyers):
            break
        draw = rng(seed, Channel.GOODS_CANDIDATE, month, round_).random((c.households, c.goods.sample))
        options = candidates(available, c.goods.sample, draw[buyers])
        uniforms = rng(seed, Channel.GOODS_CHOICE, month, round_).random((c.households, c.goods.sample))
        gumbel = -np.log(-np.log(np.maximum(uniforms[buyers, :options.shape[1]], np.finfo(float).tiny)))
        score = gumbel - c.goods.price_sensitivity * np.log(prices[options] / c.base_price)
        sellers = options[np.arange(len(buyers)), score.argmax(axis=1)]
        unit_price = prices[sellers]
        available_cash = np.minimum(left[buyers], ledger.household_cash[buyers])
        requests = available_cash / unit_price
        requests = np.where(requests * unit_price > available_cash, np.nextafter(requests, 0), requests)
        demand = totals(sellers, requests, c.firms)
        if round_ == 0:
            first_requests = demand
            first_stockouts = int(np.count_nonzero(ledger.inventory[sellers] <= c.numerical.atol))
        else:
            repeat_orders += len(buyers)
        ratio = np.ones(c.firms)
        oversubscribed = demand > ledger.inventory
        ratio[oversubscribed] = ledger.inventory[oversubscribed] / demand[oversubscribed]
        units = requests * ratio[sellers]
        sold = totals(sellers, units, c.firms)
        roundoff = sold > ledger.inventory
        if np.any(roundoff):
            # Leave a sub-tolerance buffer only where summed units overshoot.
            orders = np.bincount(sellers, minlength=c.firms)
            correction = ledger.inventory[roundoff] / sold[roundoff]
            correction *= 1 - np.finfo(float).eps * (4 + orders[roundoff])
            safety = np.ones(c.firms)
            safety[roundoff] = correction
            units *= safety[sellers]
        paid = ledger.goods(round_, buyers, sellers, units, prices)
        left[buyers] -= paid
    return first_requests, first_stockouts, repeat_orders, left
