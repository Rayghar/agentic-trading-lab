"""#26 Heston stochastic-volatility calibration to the Yahoo SPY option chain (delayed quotes)."""
import numpy as np
from scipy.optimize import least_squares

from .common import plt, risk_free_rate, savefig
from .options import implied_vol, option_chain

_NODES, _WEIGHTS = np.polynomial.legendre.leggauss(160)
U = (_NODES + 1) * 100 + 1e-8
W = _WEIGHTS * 100


def _charfn(u, s, t, r, v0, kappa, theta, xi, rho, q):
    iu = 1j * u
    b = kappa - rho * xi * iu
    d = np.sqrt(b**2 + xi**2 * (iu + u**2))
    g = (b - d) / (b + d)
    e = np.exp(-d * t)
    c = (r - q) * iu * t + kappa * theta / xi**2 * ((b - d) * t - 2 * np.log((1 - g * e) / (1 - g)))
    dd = (b - d) / xi**2 * (1 - e) / (1 - g * e)
    return np.exp(c + dd * v0 + iu * np.log(s))


def price(params, s, strikes, t, r, q=0.0):
    """European call prices for one maturity (vectorised over strikes)."""
    strikes = np.atleast_1d(strikes).astype(float)
    forward = s * np.exp((r - q) * t)
    phase = np.exp(-1j * np.outer(U, np.log(strikes)))
    f2 = _charfn(U, s, t, r, *params, q)
    f1 = _charfn(U - 1j, s, t, r, *params, q) / forward
    p1 = 0.5 + (W @ np.real(phase * (f1 / (1j * U))[:, None])) / np.pi
    p2 = 0.5 + (W @ np.real(phase * (f2 / (1j * U))[:, None])) / np.pi
    return s * np.exp(-q * t) * p1 - strikes * np.exp(-r * t) * p2


def calibrate(spot, quotes, r, q=0.012):
    """Fit (v0, kappa, theta, xi, rho) to option prices, weighted by vega (approximate IV errors)."""
    from scipy.stats import norm

    groups = []
    for t, g in quotes.groupby("t"):
        k = g.strike.to_numpy()
        iv = g.iv.to_numpy()
        d1 = (np.log(spot / k) + (r - q + 0.5 * iv**2) * t) / (iv * np.sqrt(t))
        vega = np.maximum(spot * np.exp(-q * t) * norm.pdf(d1) * np.sqrt(t), spot * 0.02)
        calls = np.where(g.call, g.price, g.price + spot * np.exp(-q * t) - k * np.exp(-r * t))
        groups.append((t, k, calls, vega))

    def residuals(p):
        return np.concatenate([(price(p, spot, k, t, r, q) - c) / v for t, k, c, v in groups])

    fit = least_squares(residuals, [0.03, 2.0, 0.04, 0.6, -0.7],
                        bounds=([0.001, 0.1, 0.001, 0.05, -0.99], [1.0, 15.0, 1.0, 3.0, 0.5]), max_nfev=150)
    return fit.x, float(np.sqrt(np.mean(fit.fun**2)))


def demo(args=()) -> str:
    sym = args[0] if args else "SPY"
    spot, q = option_chain(sym, 25, 370, 5)
    r = risk_free_rate()
    q["iv"] = [implied_vol(x.price, spot, x.strike, x.t, r, x.call) for x in q.itertuples()]
    q = q[(q.iv > 0.03) & (q.iv < 1.5) & (q.strike / spot).between(0.85, 1.15)]
    if len(q) > 250:
        q = q.iloc[:: len(q) // 250 + 1]
    p, rmse = calibrate(spot, q, r)
    t = q.t.min()
    g = q[q.t == t].sort_values("strike")
    model = price(p, spot, g.strike, t, r, 0.012)
    model = np.where(g.call, model, model - spot * np.exp(-0.012 * t) + g.strike * np.exp(-r * t))
    fig, ax = plt().subplots(figsize=(8, 4))
    ax.scatter(g.strike, g.iv, s=8, label="market")
    ax.plot(g.strike, [implied_vol(m, spot, k, t, r, c) for m, k, c in zip(model, g.strike, g.call)], label="Heston")
    ax.legend(), ax.set_title(f"{sym} smile, {g.expiry.iloc[0]}")
    savefig(fig, "heston")
    return (f"{sym} Heston fit on {len(q)} options: v0 {p[0]:.4f}, kappa {p[1]:.2f}, theta {p[2]:.4f}, xi {p[3]:.2f}, "
            f"rho {p[4]:.2f}; RMSE about {rmse * 100:.2f} vol points")
