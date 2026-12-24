"""#24 PCA statistical arbitrage on 9 sector ETFs (textbook default after Avellaneda & Lee 2010)."""
import numpy as np
import pandas as pd

from .momentum import SECTORS
from .strategy import Strategy


def s_scores(r: np.ndarray, factors: int) -> np.ndarray:
    """OU s-score per asset from the cumulative residual of a PCA factor regression (NaN if not reverting)."""
    z = (r - r.mean(0)) / r.std(0, ddof=1)
    _, vecs = np.linalg.eigh(z.T @ z)
    f = (r / r.std(0, ddof=1)) @ vecs[:, -factors:]
    design = np.column_stack([np.ones(len(r)), f])
    coef, *_ = np.linalg.lstsq(design, r, rcond=None)
    x = np.cumsum(r - design @ coef, axis=0)
    x0, x1 = x[:-1], x[1:]
    m0, m1 = x0.mean(0), x1.mean(0)
    b = ((x0 - m0) * (x1 - m1)).sum(0) / ((x0 - m0) ** 2).sum(0)
    a = m1 - b * m0
    resid = x1 - a - b * x0
    ok = (b > 0) & (b < np.exp(-1 / 30 * 1.0))  # mean reversion faster than about 30 days
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = a / (1 - b)
        sd = np.sqrt(resid.var(0, ddof=1) / (1 - b**2))
        score = (x[-1] - mean) / sd
    return np.where(ok, score, np.nan)


class PcaStatArb(Strategy):
    name, project, universe = "pca_statarb", 24, SECTORS
    default = {"factors": 3, "window": 60, "entry": 1.25}
    grid = [{"factors": k, "window": w, "entry": e} for k in (1, 3) for w in (60, 120) for e in (1.0, 1.25, 1.75)]
    max_gross = 2.0
    bench_symbols = None
    rules = "Remove 3 PCA factors; buy residual s-score below -1.25, short above +1.25, exit near zero."
    n_perm = 200

    def signals(self, px, p):
        r = px.pct_change().to_numpy()
        n, k = r.shape
        out = np.zeros((n, k))
        pos = np.zeros(k)
        for t in range(p["window"] + 1, n):
            s = s_scores(r[t - p["window"] + 1 : t + 1], p["factors"])
            for j in range(k):
                v = s[j]
                if not np.isfinite(v):
                    pos[j] = 0
                elif pos[j] == 0:
                    pos[j] = 1 if v < -p["entry"] else -1 if v > p["entry"] else 0
                elif (pos[j] > 0 and v > -0.5) or (pos[j] < 0 and v < 0.75):
                    pos[j] = 0
            out[t] = pos / k
        return pd.DataFrame(out, index=px.index, columns=px.columns)


STRATEGY = PcaStatArb()


def demo(args=()) -> str:
    return STRATEGY.summary()
