"""#5 Mean-variance efficient frontier (long-only) on 5y of real data. In-sample: not a forecast."""
import numpy as np
from scipy.optimize import minimize

from .common import plt, prices, risk_free_rate, savefig

ASSETS = ["SPY", "QQQ", "TLT", "GLD", "EFA", "VNQ"]


def optimise(mu, cov, target=None, rf=0.0):
    n = len(mu)
    cons = [{"type": "eq", "fun": lambda w: w.sum() - 1}]
    if target is None:  # max Sharpe
        obj = lambda w: -(w @ mu - rf) / np.sqrt(w @ cov @ w)
    else:
        obj = lambda w: w @ cov @ w * 100
        cons.append({"type": "eq", "fun": lambda w: w @ mu - target})
    return minimize(obj, np.ones(n) / n, bounds=[(0, 1)] * n, constraints=cons, method="SLSQP").x


def demo(args=()) -> str:
    px = prices(list(args) or ASSETS, "5y")
    r = px.pct_change().dropna()
    mu, cov = r.mean().to_numpy() * 252, r.cov().to_numpy() * 252
    rf = risk_free_rate()
    low = optimise(mu, cov, target=None, rf=rf)
    targets = np.linspace(mu.min(), mu.max(), 30)
    vols = [np.sqrt(w @ cov @ w) for w in (optimise(mu, cov, t) for t in targets)]
    fig, ax = plt().subplots(figsize=(8, 5))
    ax.plot(vols, targets)
    ax.scatter(np.sqrt(np.diag(cov)), mu)
    for i, s in enumerate(px.columns):
        ax.annotate(s, (np.sqrt(cov[i, i]), mu[i]))
    ax.set_xlabel("annual vol"), ax.set_ylabel("annual return"), ax.set_title("Efficient frontier (in-sample, 5y)")
    savefig(fig, "frontier")
    weights = ", ".join(f"{s} {w:.0%}" for s, w in zip(px.columns, low) if w > 0.005)
    return (f"Max-Sharpe mix (in-sample 5y): {weights}; return {low @ mu:.1%}, vol {np.sqrt(low @ cov @ low):.1%}, "
            f"Sharpe {(low @ mu - rf) / np.sqrt(low @ cov @ low):.2f}")
