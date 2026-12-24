"""#20 Risk parity across SPY/TLT/GLD/DBC (textbook default: equal risk contribution, 60-day cov, monthly)."""
import numpy as np
import pandas as pd
from scipy.optimize import minimize

from .strategy import Strategy


def equal_risk_weights(cov: np.ndarray) -> np.ndarray:
    """Long-only equal-risk-contribution weights (Spinu's convex formulation)."""
    n = len(cov)
    c = cov / np.mean(np.diag(cov))
    res = minimize(lambda y: 0.5 * y @ c @ y - np.log(y).sum() / n, np.ones(n) / np.sqrt(np.diag(c)) / n,
                   jac=lambda y: c @ y - 1 / (n * y), bounds=[(1e-8, None)] * n, method="L-BFGS-B")
    return res.x / res.x.sum()


class RiskParity(Strategy):
    name, project, universe = "risk_parity", 20, ["SPY", "TLT", "GLD", "DBC"]
    default = {"window": 60, "every": 21}
    grid = [{"window": w, "every": e} for w in (20, 60, 120, 250) for e in (21, 63)]
    rules = "Monthly, weight SPY, TLT, GLD and DBC so each contributes equal risk (60-day covariance)."

    def signals(self, px, p):
        r = px.pct_change().to_numpy()
        out = np.zeros(px.shape)
        w = np.zeros(px.shape[1])
        for t in range(p["window"], len(px)):
            if (t - self.warmup) % p["every"] == 0 or not w.any():
                w = equal_risk_weights(np.cov(r[t - p["window"] + 1 : t + 1], rowvar=False))
            out[t] = w
        return pd.DataFrame(out, index=px.index, columns=px.columns)


STRATEGY = RiskParity()


def demo(args=()) -> str:
    data = STRATEGY.load()
    last = STRATEGY.signals(data, STRATEGY.default).iloc[-1]
    return STRATEGY.summary() + "; current weights " + ", ".join(f"{k} {v:.0%}" for k, v in last.items())
