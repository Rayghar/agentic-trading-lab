"""#19 Two-state Gaussian hidden Markov model as a regime filter on SPY (walk-forward, no look-ahead)."""
import math

import numpy as np
import pandas as pd

from .common import plt, savefig
from .strategy import Strategy


def _densities(x, mu, var):
    return np.exp(-0.5 * (x[:, None] - mu) ** 2 / var) / np.sqrt(2 * math.pi * var) + 1e-300


def _forward(b, trans, start):
    """Scaled forward pass for two states; plain floats for speed."""
    n = len(b)
    alpha = np.empty((n, 2))
    scale = np.empty(n)
    (a00, a01), (a10, a11) = trans.tolist()
    p0, p1 = float(start[0]), float(start[1])
    for t, (b0, b1) in enumerate(b.tolist()):
        if t:
            p0, p1 = p0 * a00 + p1 * a10, p0 * a01 + p1 * a11
        p0, p1 = p0 * b0, p1 * b1
        c = p0 + p1
        p0, p1 = p0 / c, p1 / c
        alpha[t] = p0, p1
        scale[t] = c
    return alpha, scale


def fit_hmm(x: np.ndarray, iters: int = 30):
    """Baum-Welch. State 0 is returned as the low-volatility state."""
    v = x.var()
    mu, var = np.array([x.mean(), x.mean()]), np.array([v * 0.4, v * 2.5])
    trans = np.array([[0.97, 0.03], [0.05, 0.95]])
    start = np.array([0.5, 0.5])
    for _ in range(iters):
        b = _densities(x, mu, var)
        alpha, scale = _forward(b, trans, start)
        beta = np.empty((len(x), 2))
        beta[-1] = 1
        (a00, a01), (a10, a11) = trans.tolist()
        q0 = q1 = 1.0
        bl, sl = b.tolist(), scale.tolist()
        for t in range(len(x) - 2, -1, -1):
            u0, u1 = bl[t + 1][0] * q0 / sl[t + 1], bl[t + 1][1] * q1 / sl[t + 1]
            q0, q1 = a00 * u0 + a01 * u1, a10 * u0 + a11 * u1
            beta[t] = q0, q1
        gamma = alpha * beta
        gamma /= gamma.sum(axis=1, keepdims=True)
        xi = (alpha[:-1].T @ (b[1:] * beta[1:] / scale[1:, None])) * trans
        trans = xi / xi.sum(axis=1, keepdims=True)
        start = gamma[0]
        weight = gamma.sum(axis=0)
        mu = (gamma * x[:, None]).sum(axis=0) / weight
        var = np.maximum((gamma * (x[:, None] - mu) ** 2).sum(axis=0) / weight, v * 1e-3)
    if var[0] > var[1]:
        mu, var, start, trans = mu[::-1], var[::-1], start[::-1], trans[::-1, ::-1]
    return mu, var, trans, start


_CACHE: dict = {}


def calm_probability(x: np.ndarray, first: int = 504, refit: int = 126) -> np.ndarray:
    """Filtered P(low-volatility state) using only data up to each day."""
    key = x.tobytes()
    if key not in _CACHE:
        out = np.full(len(x), np.nan)
        for s in range(first, len(x), refit):
            mu, var, trans, start = fit_hmm(x[:s])
            end = min(s + refit, len(x))
            alpha, _ = _forward(_densities(x[:end], mu, var), trans, start)
            out[s:end] = alpha[s:end, 0]
        _CACHE.clear()
        _CACHE[key] = out
    return _CACHE[key]


class Regime(Strategy):
    name, project, universe = "hmm_regime", 19, ["SPY"]
    default = {"threshold": 0.5, "smooth": 1}
    grid = [{"threshold": t, "smooth": s} for t in (0.2, 0.35, 0.5, 0.65, 0.8) for s in (1, 5, 10)]
    warmup = 504
    rules = "Hold SPY when the walk-forward HMM puts P(calm regime) above 0.5, else cash."

    def signals(self, px, p):
        x = px.iloc[:, 0].pct_change().fillna(0.0).to_numpy()
        prob = pd.Series(calm_probability(x), index=px.index).rolling(p["smooth"]).mean()
        return (prob > p["threshold"]).astype(float).to_frame(px.columns[0])


STRATEGY = Regime()


def demo(args=()) -> str:
    data = STRATEGY.load()
    x = data.iloc[:, 0].pct_change().fillna(0.0).to_numpy()
    prob = pd.Series(calm_probability(x), index=data.index).dropna()
    fig, ax = plt().subplots(figsize=(9, 3.5))
    prob.plot(ax=ax)
    ax.set_title("P(calm regime), walk-forward")
    savefig(fig, "hmm_regime_probability")
    return STRATEGY.summary() + f"; P(calm) now {prob.iloc[-1]:.0%}"
