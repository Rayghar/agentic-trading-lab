"""Overfitting (CSCV PBO), luck (random entries) and deflated Sharpe checks.

References: Bailey, Borwein, López de Prado & Zhu, "The probability of backtest
overfitting"; Bailey & López de Prado, "The deflated Sharpe ratio" (2014).
"""

from __future__ import annotations

import math
from itertools import combinations
from statistics import NormalDist

import numpy as np

PBO_LIMIT = 0.05
LUCK_LIMIT = 95.0
DSR_LIMIT = 0.95
_N = NormalDist()
_EULER = 0.5772156649015329


def _sharpe_cols(m: np.ndarray) -> np.ndarray:
    sd = m.std(axis=0, ddof=1)
    return np.divide(m.mean(axis=0), sd, out=np.zeros(m.shape[1]), where=sd > 0)


def pbo_cscv(matrix, blocks: int = 10) -> float | None:
    """Share of IS/OOS splits where the IS-best variant ranks at or below the OOS median.

    ``matrix`` is T x N (periods x variants) of returns. Identical variants are
    collapsed; returns None if fewer than 2 distinct variants or too few rows.
    """
    m = np.asarray(matrix, float)
    if m.ndim != 2 or m.shape[1] < 2:
        return None
    m = np.unique(m, axis=1)
    if m.shape[1] < 2 or m.shape[0] < blocks * 2:
        return None
    parts = np.array_split(np.arange(m.shape[0]), blocks)
    bad = total = 0
    for chosen in combinations(range(blocks), blocks // 2):
        ins = np.concatenate([parts[b] for b in chosen])
        oos = np.concatenate([parts[b] for b in range(blocks) if b not in chosen])
        best = int(np.argmax(_sharpe_cols(m[ins])))
        o = _sharpe_cols(m[oos])
        below = (o < o[best]).sum()
        ties = (o == o[best]).sum()
        rank = below + (ties + 1) / 2  # average rank, 1..N
        bad += rank / (len(o) + 1) <= 0.5
        total += 1
    return bad / total


def luck_percentile(actual: float, random_totals) -> float:
    """Percent of random runs the strategy beats (ties count half)."""
    r = np.asarray(random_totals, float)
    return float(((r < actual).sum() + 0.5 * (r == actual).sum()) / len(r) * 100)


def expected_max_sharpe(sr_var: float, n_trials: int) -> float:
    if n_trials < 2 or sr_var <= 0:
        return 0.0
    return math.sqrt(sr_var) * (
        (1 - _EULER) * _N.inv_cdf(1 - 1 / n_trials) + _EULER * _N.inv_cdf(1 - 1 / (n_trials * math.e))
    )


def deflated_sharpe(returns, n_trials: int, sr_var: float) -> float:
    """P(true per-period Sharpe > best Sharpe expected from n_trials of noise)."""
    r = np.asarray(returns, float)
    if len(r) < 10 or r.std(ddof=1) == 0:
        return 0.0
    sr = r.mean() / r.std(ddof=1)
    z = (r - r.mean()) / r.std()
    skew, kurt = float((z**3).mean()), float((z**4).mean())
    den = 1 - skew * sr + (kurt - 1) / 4 * sr * sr
    if den <= 0:
        return 0.0
    return _N.cdf((sr - expected_max_sharpe(sr_var, n_trials)) * math.sqrt(len(r) - 1) / math.sqrt(den))
