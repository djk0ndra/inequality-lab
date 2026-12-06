"""Opening balance sheet, persistent firm and worker attributes, and snapshots."""

from dataclasses import dataclass, fields
from math import fsum
from statistics import NormalDist

import numpy as np

from .analytics import gini
from .config import Business, Scenario
from .randomness import Channel, rng
from .ownership import SparseClaims, align_claims, apply_claims, initialize_claims, rank_correlation


@dataclass(frozen=True, slots=True)
class Economy:
    scenario: Scenario
    money: float
    skills: np.ndarray
    offsets: np.ndarray
    ownership: np.ndarray | SparseClaims
    capacity: np.ndarray
    productivity: np.ndarray
    wage_multiplier: np.ndarray
    payout: np.ndarray
    reserve: np.ndarray
    demand_speed: np.ndarray
    price_pressure: np.ndarray
    price_cost: np.ndarray


@dataclass(frozen=True, slots=True)
class State:
    month: int
    household_cash: np.ndarray
    firm_cash: np.ndarray
    inventory: np.ndarray
    prices: np.ndarray
    forecast: np.ndarray
    requests: np.ndarray
    slots: np.ndarray
    unfilled: np.ndarray
    employer: np.ndarray
    income: np.ndarray | None = None
    last_wages: np.ndarray | None = None
    real_gdp: float | None = None
    idle_streak: int = 0
    no_trade_streak: int = 0


def seal(record):
    for field in fields(record):
        value = getattr(record, field.name)
        if isinstance(value, np.ndarray):
            value.flags.writeable = False
    return record


def split(total, weights):
    """Allocate a funded total, applying the floating remainder to the largest leg."""
    if not total:
        return np.zeros_like(weights, dtype=float)
    upper = float(weights.max())
    if upper <= 0:
        raise ValueError("funded envelope requires at least one positive weight")
    if np.all(weights == upper):
        return np.full(len(weights), total / len(weights))
    normalized = weights / upper
    result = total * (normalized / fsum(normalized))
    index = int(weights.argmax())
    result[index] += total - fsum(result)
    return result


def _log_cash_weights(config, count, seed):
    draw = rng(seed, Channel.CASH)
    match config.weight_family:
        case "uniform":
            return np.log(draw.uniform(config.uniform_low, config.uniform_high, count))
        case "gamma":
            return np.log(np.maximum(draw.standard_gamma(config.gamma_shape, count), np.finfo(float).tiny))
        case "lognormal":
            return draw.standard_normal(count) * config.log_spread
        case "pareto":
            return np.log(config.tail_threshold) + draw.standard_exponential(count) / config.pareto_shape
        case "joined_tail":
            normal = NormalDist()
            threshold = float(np.log(config.tail_threshold))
            probability = normal.cdf(threshold / config.log_spread)
            uniform = np.maximum(draw.random(count) * probability, np.finfo(float).tiny)
            body = np.fromiter(map(normal.inv_cdf, uniform), dtype=float, count=count) * config.log_spread
            tail = threshold + draw.standard_exponential(count) / config.pareto_shape
            is_tail = rng(seed, Channel.TAIL_SELECTION).random(count) < config.tail_mass
            return np.where(is_tail, tail, body)
    raise AssertionError("unrecognized cash weight family")


def _opening_cash(log_weights, total, equity, target, tolerance):
    top = float(log_weights.max())
    shifted = log_weights - top

    def allocate(scale):
        return split(total, np.exp(scale * shifted))

    if target is None:
        return allocate(1), 1.
    if target == 0:
        return allocate(0), 0.
    tied = np.count_nonzero(shifted == 0)
    cap = total / (total + equity) * (1 - tied / len(shifted))
    if target > cap:
        raise ValueError(f"target Gini {target:g} exceeds sampled support {cap:g}")
    lower, upper = 0., 1.
    for _ in range(65):
        if gini(allocate(upper) + equity / len(shifted)) >= target - tolerance:
            break
        upper *= 2
    else:
        raise ValueError("could not bracket the target Gini")
    for _ in range(100):
        scale = (lower + upper) / 2
        allocation = allocate(scale)
        attained = gini(allocation + equity / len(shifted))
        if abs(attained - target) <= tolerance:
            return allocation, scale
        if attained < target:
            lower = scale
        else:
            upper = scale
    raise ValueError("Gini calibration did not converge")


def _mixed_wealth_cash(log_weights, total, claims, target, tolerance):
    """Numerical search along a fixed cash-weight tilt with fixed unequal claims."""
    gap = log_weights - log_weights.max()
    cash_limit = (1 - np.mean(gap == 0)) * total
    claim_total = fsum(claims)
    claim_difference = (gini(claims) or 0.) * claim_total
    wealth_total = claim_total + total
    lower = max(0., claim_difference - cash_limit) / wealth_total
    upper = (claim_difference + cash_limit) / wealth_total
    if target < lower - tolerance or target > upper + tolerance:
        raise ValueError(f"book Gini {target:g} outside necessary bounds [{lower:.6f}, {upper:.6f}]")
    if not total:
        if abs(gini(claims) - target) <= tolerance:
            return np.zeros_like(claims), 0.
        raise ValueError("book Gini cannot be adjusted without household cash")

    def evaluate(scale):
        cash = split(total, np.exp(scale * gap))
        return gini(cash + claims), cash

    candidates = np.r_[0., np.exp2(np.linspace(-20, 32, 105))]
    previous_scale = 0.
    previous, _ = evaluate(previous_scale)
    observed_min, observed_max = previous, previous
    for scale in candidates:
        value, cash = evaluate(scale)
        if abs(value - target) <= tolerance:
            return cash, float(scale)
        observed_min, observed_max = min(observed_min, value), max(observed_max, value)
        if (value - target) * (previous - target) < 0:
            low, high = previous_scale, scale
            low_value = previous
            for _ in range(100):
                middle = (low + high) / 2
                measured, cash = evaluate(middle)
                if abs(measured - target) <= tolerance:
                    return cash, float(middle)
                if (measured - target) * (low_value - target) > 0:
                    low, low_value = middle, measured
                else:
                    high = middle
            raise ValueError("book Gini refinement did not converge")
        previous_scale, previous = scale, value
    raise ValueError(
        f"book Gini {target:g} not attained on cash-tilt grid; sampled range [{observed_min:.6f}, {observed_max:.6f}]"
    )


def _fixed_wealth_cash(target, claims, total, settings):
    balances = np.asarray(target) - claims
    tolerance = settings.atol + settings.rtol * np.maximum(target, claims)
    bad = np.flatnonzero(balances < -tolerance)
    if bad.size:
        raise ValueError(f"fixed wealth requires negative cash for households {bad[:8].tolist()}")
    balances = np.maximum(balances, 0)
    if abs(fsum(balances) - total) > settings.atol + settings.rtol * total:
        raise ValueError("fixed individual wealth does not preserve the aggregate cash envelope")
    return balances


def draw_profile(profile, count, seed, channel):
    draw = rng(seed, channel)
    if profile.family == "constant":
        return np.full(count, profile.center, dtype=float)
    if profile.family == "uniform":
        return draw.uniform(profile.low, profile.high, count)
    return np.clip(profile.center * np.exp(profile.spread * draw.standard_normal(count)),
                   profile.low, profile.high)


def initialize(config: Scenario):
    n, f, seed = config.households, config.firms, config.numerical.seed
    money = config.cash_per_person * n
    firm_total = money * config.firm_cash_share
    draws = {
        name: draw_profile(getattr(config.business, name), f, seed, Channel[f"FIRM_{name.upper()}"])
        for name in Business.model_fields
    }
    firm_cash = split(firm_total, draws.pop("liquidity_weight"))
    names = config.population
    logs = _log_cash_weights(names, n, seed)
    ownership = initialize_claims(config.ownership, n, f, seed)
    rank_target = config.ownership.rank_target
    if rank_target is not None and config.ownership.family != "custom":
        if names.cash_gini_target == 0:
            raise ValueError("cash–ownership rank correlation is undefined when cash is equal")
        ownership = align_claims(ownership, firm_cash, logs, rank_target,
                                 config.ownership.rank_tolerance, seed)
    claims = apply_claims(ownership, firm_cash)
    total = money - firm_total
    tolerance = config.numerical.gini_tolerance
    if names.fixed_book_wealth is not None:
        household_cash = _fixed_wealth_cash(names.fixed_book_wealth, claims, total, config.numerical)
        tilt = None
    elif names.cash_gini_target is not None:
        household_cash, tilt = _opening_cash(logs, total, 0., names.cash_gini_target, tolerance)
    elif names.target_gini is not None and not isinstance(ownership, SparseClaims) and np.all(ownership == ownership[0]):
        household_cash, tilt = _opening_cash(logs, total, firm_total, names.target_gini, tolerance)
    elif names.target_gini is not None:
        household_cash, tilt = _mixed_wealth_cash(logs, total, claims, names.target_gini, tolerance)
    else:
        household_cash, tilt = _opening_cash(logs, total, firm_total, None, tolerance)
    if rank_target is not None:
        achieved = rank_correlation(household_cash, claims)
        if achieved is None:
            raise ValueError("realized cash–ownership rank correlation is undefined")
        if abs(achieved - rank_target) > config.ownership.rank_tolerance:
            raise ValueError(f"realized cash–ownership rank correlation {achieved:.5f} misses target {rank_target:.5f}")
    draws["capacity"] *= n / f
    economy = seal(Economy(
        scenario=config, money=money,
        skills=rng(seed, Channel.SKILL).uniform(names.skill_low, names.skill_high, n),
        offsets=rng(seed, Channel.CONSUMPTION_OFFSET).uniform(-config.behavior.offset, config.behavior.offset, n),
        ownership=ownership, **draws,
    ))
    zeros = np.zeros(f)
    state = seal(State(0, household_cash, firm_cash, zeros, np.full(f, config.base_price),
                       config.initial_utilization * economy.capacity, zeros,
                       np.zeros(f, dtype=int), np.zeros(f, dtype=int), np.full(n, -1, dtype=int)))
    return economy, state, tilt
