"""#16 Delta-hedging simulator: short one ATM call, hedge with stock. Simulated paths are SYNTHETIC;
a second figure hedges over the last 63 real SPY sessions."""
import numpy as np
from scipy.stats import norm

from .common import plt, prices, risk_free_rate, savefig
from .options import bs_price


def hedge_pnl(paths: np.ndarray, k, t, r, sigma, every=1, cost_bps=1.0):
    """paths: (steps+1, n). P&L of selling a call at Black-Scholes value and delta hedging it."""
    steps = len(paths) - 1
    dt = t / steps
    cash = np.full(paths.shape[1], bs_price(paths[0, 0], k, t, r, sigma))
    pos = np.zeros(paths.shape[1])
    for i in range(steps):
        if i % every == 0:
            tau = t - i * dt
            d1 = (np.log(paths[i] / k) + (r + 0.5 * sigma**2) * tau) / (sigma * np.sqrt(tau))
            new = norm.cdf(d1)
            cash -= (new - pos) * paths[i] + np.abs(new - pos) * paths[i] * cost_bps / 1e4
            pos = new
        cash *= np.exp(r * dt)
    return cash + pos * paths[-1] - np.abs(pos) * paths[-1] * cost_bps / 1e4 - np.maximum(paths[-1] - k, 0)


def demo(args=()) -> str:
    px = prices(["SPY"], "1y")["SPY"]
    vol, r, t, steps = float(np.log(px).diff().std() * np.sqrt(252)), risk_free_rate(), 0.25, 63
    s0 = 100.0
    rng = np.random.default_rng(5)
    z = rng.standard_normal((steps, 5000))
    paths = s0 * np.exp(np.vstack([np.zeros(5000), np.cumsum((r - 0.5 * vol**2) * t / steps + vol * np.sqrt(t / steps) * z, axis=0)]))
    fig, ax = plt().subplots(figsize=(9, 4))
    out = []
    for every, label in ((1, "daily"), (5, "weekly"), (21, "monthly")):
        pnl = hedge_pnl(paths, s0, t, r, vol, every)
        ax.hist(pnl, bins=60, alpha=0.5, label=label)
        out.append(f"{label} std {pnl.std():.2f}")
    ax.legend(), ax.set_title("SYNTHETIC delta-hedge P&L per $100 of stock")
    savefig(fig, "delta_hedge")
    real = px.tail(steps + 1).to_numpy()[:, None]
    entry_vol = float(np.log(px.iloc[: -steps]).diff().tail(63).std() * np.sqrt(252))
    realised = float(hedge_pnl(real, real[0, 0], t, r, entry_vol)[0])
    return ("Synthetic hedge error on a $100 call: " + ", ".join(out)
            + f"; real SPY last 63 sessions, daily hedge: {realised:+.2f} per share on a {real[0, 0]:.0f} strike")
