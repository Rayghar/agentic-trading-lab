"""#13 GARCH(1,1) volatility fitted by maximum likelihood to real SPY returns."""
import numpy as np
from scipy.optimize import minimize

from .common import plt, prices, savefig


def variance_path(params, r):
    omega, alpha, beta = params
    h = np.empty(len(r) + 1)
    h[0] = r.var()
    for t in range(len(r)):
        h[t + 1] = omega + alpha * r[t] ** 2 + beta * h[t]
    return h


def fit(r: np.ndarray):
    """r in percent units, de-meaned."""
    def nll(p):
        if p[1] + p[2] >= 0.999:
            return 1e10
        h = variance_path(p, r)[:-1]
        return 0.5 * np.sum(np.log(h) + r**2 / h)

    res = minimize(nll, [0.05, 0.08, 0.9], bounds=[(1e-6, 5), (1e-6, 0.5), (0.3, 0.999)], method="L-BFGS-B")
    return res.x


def demo(args=()) -> str:
    sym = args[0] if args else "SPY"
    s = prices([sym], "10y")[sym]
    ret = np.log(s).diff().dropna()
    r = (ret - ret.mean()).to_numpy() * 100
    omega, alpha, beta = fit(r)
    h = variance_path((omega, alpha, beta), r)
    vol = np.sqrt(h * 252) / 100
    longrun = np.sqrt(omega / (1 - alpha - beta) * 252) / 100
    fwd = np.sqrt((omega / (1 - alpha - beta) + (alpha + beta) ** np.arange(21) * (h[-1] - omega / (1 - alpha - beta))).mean() * 252) / 100
    fig, ax = plt().subplots(figsize=(9, 3.5))
    ax.plot(ret.index, vol[:-1]), ax.set_title(f"{sym} GARCH(1,1) annualised volatility")
    savefig(fig, "garch")
    return (f"{sym} GARCH: alpha {alpha:.3f}, beta {beta:.3f}; vol next day {vol[-1]:.1%}, next 21 days {fwd:.1%}, "
            f"long run {longrun:.1%}")
