"""#7 Kelly criterion simulator. Inputs from real SPY returns; wealth paths are SYNTHETIC."""
import numpy as np

from .common import plt, prices, risk_free_rate, savefig


def simulate(mu, sigma, rf, fraction, years=10, paths=5000, seed=3):
    rng = np.random.default_rng(seed)
    r = rng.normal(mu / 252, sigma / np.sqrt(252), (years * 252, paths))
    growth = np.clip(1 + rf / 252 + fraction * (r - rf / 252), 1e-9, None)
    return np.cumprod(growth, axis=0)


def demo(args=()) -> str:
    r = prices(["SPY"], "10y")["SPY"].pct_change().dropna()
    mu, sigma, rf = r.mean() * 252, r.std() * np.sqrt(252), risk_free_rate()
    full = (mu - rf) / sigma**2
    fig, ax = plt().subplots(figsize=(9, 4))
    lines = []
    for mult in (0.25, 0.5, 1.0, 2.0):
        w = simulate(mu, sigma, rf, mult * full)
        dd = 1 - w / np.maximum.accumulate(w, axis=0)
        ax.plot(np.median(w, axis=1), label=f"{mult}x Kelly ({mult * full:.1f}x leverage)")
        lines.append(f"{mult}x: median {np.median(w[-1]):.1f}x, P(50% drawdown) {(dd.max(axis=0) > 0.5).mean():.0%}")
    ax.set_yscale("log"), ax.legend(), ax.set_title("SYNTHETIC median wealth by Kelly fraction")
    savefig(fig, "kelly")
    return f"SPY full-Kelly leverage {full:.2f}x (10y mean, noisy); 10y synthetic: " + "; ".join(lines)
