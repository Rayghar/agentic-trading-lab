"""#1 Monte Carlo stock simulator: geometric Brownian motion calibrated to real SPY history.
The simulated paths are SYNTHETIC."""
import numpy as np

from .common import plt, prices, savefig


def simulate(s0, mu, sigma, days=252, paths=10_000, seed=7):
    rng = np.random.default_rng(seed)
    steps = (mu - 0.5 * sigma**2) / 252 + sigma * np.sqrt(1 / 252) * rng.standard_normal((days, paths))
    return s0 * np.vstack([np.ones(paths), np.exp(np.cumsum(steps, axis=0))])


def demo(args=()) -> str:
    sym = args[0] if args else "SPY"
    s = prices([sym], "5y")[sym]
    r = np.log(s).diff().dropna()
    sigma = r.std() * np.sqrt(252)
    mu = r.mean() * 252 + 0.5 * sigma**2
    paths = simulate(s.iloc[-1], mu, sigma)
    lo, mid, hi = np.percentile(paths[-1], [5, 50, 95])
    fig, ax = plt().subplots(figsize=(9, 4))
    ax.plot(paths[:, :100], alpha=0.25, lw=0.6)
    ax.set_title(f"SYNTHETIC GBM paths for {sym} (calibrated to 5y real data)")
    savefig(fig, "montecarlo")
    return (f"{sym} {s.iloc[-1]:.2f}: 1y simulated median {mid:.0f}, 5-95% range {lo:.0f}-{hi:.0f}, "
            f"P(loss) {(paths[-1] < s.iloc[-1]).mean():.0%} (synthetic paths, drift {mu:.1%}, vol {sigma:.1%})")
