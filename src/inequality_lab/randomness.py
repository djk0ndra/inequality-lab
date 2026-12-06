"""Independent deterministic channels and bounded candidate sampling."""

from enum import IntEnum

import numpy as np


class Channel(IntEnum):
    CASH = 1
    SKILL = 2
    CONSUMPTION_OFFSET = 3
    TAIL_SELECTION = 4
    FIRM_CAPACITY = 20
    FIRM_PRODUCTIVITY = 21
    FIRM_WAGE_MULTIPLIER = 22
    FIRM_LIQUIDITY_WEIGHT = 23
    FIRM_PAYOUT = 24
    FIRM_RESERVE = 25
    FIRM_DEMAND_SPEED = 26
    FIRM_PRICE_PRESSURE = 27
    FIRM_PRICE_COST = 28
    OWNERSHIP_WEIGHT = 32
    OWNERSHIP_ROSTER = 33
    OWNERSHIP_LINK = 34
    VOLUNTARY = 40
    RETENTION = 41
    RENEWAL_LOTTERY = 42
    LABOR_SEARCH = 43
    LABOR_CANDIDATE = 44
    LABOR_LOTTERY = 45
    GOODS_CANDIDATE = 50
    GOODS_CHOICE = 51


def rng(seed, channel, month=0, round_=0):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(
        seed, spawn_key=(int(channel), month, round_))))


def candidates(pool, sample, draws):
    """Draw distinct pool elements per row by mapping uniform ranks to unused slots."""
    count = min(sample, len(pool))
    choices = np.empty((len(draws), count), dtype=np.intp)
    for column in range(count):
        rank = (draws[:, column] * (len(pool) - column)).astype(np.intp)
        for occupied in np.sort(choices[:, :column], axis=1).T:
            rank += rank >= occupied
        choices[:, column] = rank
    return pool[choices]
