"""#6 Value-at-Risk calculator: historical, normal, Monte Carlo, expected shortfall and a Kupiec backtest."""
import numpy as np
from scipy.stats import chi2, norm

from .common import prices


def var_table(r: np.ndarray, level=0.99, sims=100_000, seed=1):
    mu, sd = r.mean(), r.std(ddof=1)
    hist = -np.quantile(r, 1 - level)
    return {
        "historical": hist,
        "normal": -(mu + sd * norm.ppf(1 - level)),
        "monte_carlo": -np.quantile(np.random.default_rng(seed).normal(mu, sd, sims), 1 - level),
        "expected_shortfall": -r[r <= -hist].mean(),
    }


def kupiec(r: np.ndarray, level=0.99, window=250):
    breaches = np.array([r[t] < np.quantile(r[t - window : t], 1 - level) for t in range(window, len(r))])
    n, x, p = len(breaches), int(breaches.sum()), 1 - level
    ph = min(max(x / n, 1e-9), 1 - 1e-9)
    lr = -2 * ((n - x) * np.log((1 - p) / (1 - ph)) + x * np.log(p / ph))
    return x, n, float(chi2.sf(lr, 1))


def demo(args=()) -> str:
    syms = list(args) or ["SPY", "TLT", "GLD"]
    r = prices(syms, "10y").pct_change().dropna().mean(axis=1).to_numpy()
    v = var_table(r)
    x, n, p = kupiec(r)
    money = ", ".join(f"{k} ${val * 100_000:,.0f}" for k, val in v.items())
    return f"1-day 99% VaR on $100k equal-weight {'/'.join(syms)}: {money}; breaches {x}/{n} (expected {n * 0.01:.0f}, Kupiec p={p:.3f})"
