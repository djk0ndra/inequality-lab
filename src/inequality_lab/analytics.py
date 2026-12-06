"""Pure measurement routines with explicit missing values."""

import numpy as np


def gini(values):
    ordered = np.sort(values)
    if not np.all(np.isfinite(ordered)) or np.any(ordered < 0):
        raise ValueError("Gini requires finite nonnegative observations")
    if not ordered.size or ordered[-1] == 0:
        return None
    scaled = ordered / ordered[-1]
    weights = 2. * np.arange(1, ordered.size + 1) - ordered.size - 1
    return max(0., float(np.sum(weights * scaled) / (ordered.size * scaled.sum())))


def lorenz(values):
    ordered = np.sort(values)
    if not np.all(np.isfinite(ordered)) or np.any(ordered < 0):
        raise ValueError("Lorenz requires finite nonnegative observations")
    if not ordered.size or ordered[-1] == 0:
        return None
    cumulative = np.r_[0., np.cumsum(ordered / ordered[-1])]
    return np.linspace(0., 1., ordered.size + 1), cumulative / cumulative[-1]


def midranks(values):
    _, inverse, counts = np.unique(values, return_inverse=True, return_counts=True)
    return ((np.cumsum(counts) - .5 * counts) / len(values))[inverse]


def class_labels(values, config):
    if values is None:
        return None, None
    return (np.searchsorted(config.percentiles, midranks(values), side="right"),
            np.searchsorted(config.thresholds, values, side="right"))


def concentration(sales):
    total = sales.sum()
    if not total:
        return None, None
    shares = sales / total
    return float(np.sum(shares**2)), float(np.sort(shares)[-4:].sum())
