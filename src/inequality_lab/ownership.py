"""Time-invariant N×F claims, factored common portfolios and sparse columns."""

from dataclasses import dataclass
from math import ceil, fsum

import numpy as np

from .analytics import midranks
from .randomness import Channel, rng

MAX_SPARSE_ENTRIES = 4_000_000
COLUMN_TOLERANCE = 1e-12


def _immutable(array):
    return np.frombuffer(array.tobytes(), dtype=array.dtype).reshape(array.shape)


@dataclass(frozen=True, slots=True)
class SparseClaims:
    """Sorted positive entries. Entry IDs index actual households and firms."""

    households: int
    firms: int
    household: np.ndarray
    firm: np.ndarray
    share: np.ndarray

    def __post_init__(self):
        owners, firms, shares = map(np.asarray, (self.household, self.firm, self.share))
        if not (owners.shape == firms.shape == shares.shape and owners.ndim == 1):
            raise ValueError("ownership entries must have equal one-dimensional shapes")
        if (owners.dtype.kind not in "iu" or firms.dtype.kind not in "iu"
                or np.any(owners < 0) or np.any(owners >= self.households)
                or np.any(firms < 0) or np.any(firms >= self.firms)):
            raise ValueError("ownership entries require valid zero-based IDs")
        if np.any(~np.isfinite(shares)) or np.any(shares < 0) or np.any(shares > 1):
            raise ValueError("ownership shares must be finite and within [0,1]")
        order = np.lexsort((owners, firms))
        owners, firms, shares = owners[order], firms[order], shares[order]
        if np.any((owners[1:] == owners[:-1]) & (firms[1:] == firms[:-1])):
            raise ValueError("duplicate household–firm ownership entry")
        active = shares > 0
        owners, firms, shares = owners[active], firms[active], shares[active]
        endpoints = np.searchsorted(firms, np.arange(self.firms + 1))
        for start, stop in zip(endpoints[:-1], endpoints[1:], strict=True):
            if abs(fsum(shares[start:stop]) - 1) > COLUMN_TOLERANCE:
                raise ValueError("ownership shares of each firm must sum to one")
        for name, value in (("household", owners), ("firm", firms), ("share", shares)):
            object.__setattr__(self, name, _immutable(value))

    def as_triplets(self):
        return zip(self.household.tolist(), self.firm.tolist(), self.share.tolist(), strict=True)


def apply_claims(ownership, firm_values):
    r"""Return A @ firm_values. A vector represents identical columns."""
    if isinstance(ownership, SparseClaims):
        values = np.asarray(firm_values, dtype=float)
        if values.shape != (ownership.firms,):
            raise ValueError("firm values do not match ownership matrix")
        return np.bincount(ownership.household, weights=ownership.share * values[ownership.firm],
                           minlength=ownership.households)
    return ownership * fsum(firm_values)


def membership(ownership, firm_count):
    """Ownership rights and concentration, independent of asset prices."""
    if isinstance(ownership, SparseClaims):
        linked = np.bincount(ownership.household, minlength=ownership.households)
        owners = np.bincount(ownership.firm, minlength=firm_count)
        hhi = np.bincount(ownership.firm, weights=ownership.share**2, minlength=firm_count)
        return linked, owners, hhi
    linked = np.where(ownership > 0, firm_count, 0)
    return linked, np.full(firm_count, np.count_nonzero(linked), dtype=int), np.full(firm_count, fsum(ownership**2))


def _normalized(log_weights):
    weights = np.exp(log_weights - log_weights.max())
    if np.all(weights == weights[0]):
        return np.full(len(weights), 1. / len(weights))
    shares = weights / fsum(weights)
    shares[weights.argmax()] += 1. - fsum(shares)
    return shares


def _owner_counts(config, seed, pool, count):
    low, high = config.min_owners, config.max_owners
    if low is None and high is None:
        return np.full(count, pool, dtype=int)
    low = high if low is None else low
    high = low if high is None else high
    if high > pool:
        raise ValueError(f"firm owner bounds exceed the eligible pool of {pool}")
    return rng(seed, Channel.OWNERSHIP_ROSTER).integers(low, high + 1, size=count)


def initialize_claims(config, households, firms, seed):
    """Construct fixed columns before observing any trading or wage draws."""
    if config.family == "custom":
        if len(config.entries) > MAX_SPARSE_ENTRIES:
            raise ValueError("custom ownership exceeds 4 million entries")
        owner, firm, share = zip(*config.entries, strict=True)
        return SparseClaims(households, firms, np.asarray(owner), np.asarray(firm), np.asarray(share))
    count = ceil(config.owner_fraction * households)
    weights_rng = rng(seed, Channel.OWNERSHIP_WEIGHT)
    pool = (np.arange(households) if count == households
            else weights_rng.choice(households, size=count, replace=False))
    match config.family:
        case "equal":
            profile = np.zeros(count)
        case "concentrated":
            profile = -config.concentration * np.log(weights_rng.permutation(count) + 1)
        case "lognormal":
            profile = config.log_spread * weights_rng.standard_normal(count)
        case "pareto":
            profile = weights_rng.standard_exponential(count) / config.pareto_shape
    counts = _owner_counts(config, seed, count, firms)
    if np.all(counts == count):
        shared = np.zeros(households)
        shared[pool] = _normalized(profile)
        return _immutable(shared)
    if counts.sum() > MAX_SPARSE_ENTRIES:
        raise ValueError("firm-specific ownership exceeds 4 million entries; use shared portfolios or fewer owners")
    links = rng(seed, Channel.OWNERSHIP_ROSTER, month=1)
    owners, weights = [], []
    for k in counts:
        slots = links.choice(count, size=k, replace=False) if k < count else np.arange(count)
        owners.append(pool[slots])
        weights.append(_normalized(profile[slots]))
    return SparseClaims(households, firms, np.concatenate(owners), np.repeat(np.arange(firms), counts),
                        np.concatenate(weights))


def rank_correlation(cash, claims):
    """Realized Spearman correlation, undefined for a constant margin."""
    x, y = midranks(np.asarray(cash)), midranks(np.asarray(claims))
    x = x - x.mean()
    y = y - y.mean()
    denominator = np.linalg.norm(x) * np.linalg.norm(y)
    if denominator == 0:
        return None
    return float(np.clip(np.sum(x * y) / denominator, -1, 1))


def align_claims(ownership, firm_values, cash_weights, target, tolerance, seed):
    """Permute generated portfolios, preserving every column and claim marginal."""
    values = apply_claims(ownership, firm_values)
    if target is None:
        return ownership
    x = midranks(cash_weights)
    y = midranks(values)
    yc = y - y.mean()
    xc = x - x.mean()
    denominator = np.linalg.norm(xc) * np.linalg.norm(yc)
    if denominator == 0:
        raise ValueError("cash–ownership rank correlation is undefined for a constant margin")
    order_y = np.argsort(y, kind="stable")
    noise = rng(seed, Channel.OWNERSHIP_LINK).uniform(-.5, .5, len(x))

    def evaluate(t):
        order_x = np.argsort((1 - abs(t)) * noise + t * xc, kind="stable")
        value = float(np.sum(xc[order_x] * yc[order_y]) / denominator)
        return value, order_x

    low, high = -1., 1.
    minimum, descending = evaluate(low)
    maximum, ascending = evaluate(high)
    if target < minimum - tolerance or target > maximum + tolerance:
        raise ValueError(f"rank correlation {target:g} outside feasible bounds [{minimum:.5f}, {maximum:.5f}] for these margins")
    best = min(((minimum, descending), (maximum, ascending)), key=lambda v: abs(v[0] - target))
    for _ in range(64):
        middle = (low + high) / 2
        value, order = evaluate(middle)
        if abs(value - target) < abs(best[0] - target):
            best = value, order
        if abs(best[0] - target) <= tolerance:
            break
        if value < target:
            low = middle
        else:
            high = middle
    if abs(best[0] - target) > tolerance:
        raise ValueError(f"rank target {target:g} not attained by discrete alignment; closest {best[0]:.5f}")
    if isinstance(ownership, SparseClaims):
        new_ids = np.empty(len(x), dtype=int)
        new_ids[order_y] = best[1]
        return SparseClaims(ownership.households, ownership.firms, new_ids[ownership.household],
                            ownership.firm, ownership.share)
    aligned = np.empty(len(x))
    aligned[best[1]] = ownership[order_y]
    return _immutable(aligned)
