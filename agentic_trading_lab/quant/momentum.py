"""#12 Cross-sectional momentum with costs (textbook default: 12-1 month, top 3 sector ETFs, monthly)."""
import numpy as np
import pandas as pd

from .engine import backtest
from .strategy import Strategy

SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]


class Momentum(Strategy):
    name, project, universe = "momentum", 12, SECTORS
    default = {"lookback": 252, "skip": 21, "top": 3}
    grid = [{"lookback": lb, "skip": sk, "top": k} for lb in (63, 126, 252) for sk in (0, 21) for k in (2, 3, 4)]
    warmup = 273
    rules = "Each month hold the 3 sector ETFs with the best 12-month return, skipping the latest month."

    def signals(self, px, p):
        score = (px.shift(p["skip"]) / px.shift(p["lookback"]) - 1).to_numpy()
        out = np.zeros_like(score)
        w = np.zeros(px.shape[1])
        for t in range(len(px)):
            if t % 21 == 0 and np.isfinite(score[t]).all():
                w = np.zeros(px.shape[1])
                w[np.argsort(score[t])[-p["top"] :]] = 1 / p["top"]
            out[t] = w
        return pd.DataFrame(out, index=px.index, columns=px.columns)


STRATEGY = Momentum()


def demo(args=()) -> str:
    data = STRATEGY.load()
    free = backtest(data, STRATEGY.signals(data, STRATEGY.default), cost_bps=0, start=STRATEGY.warmup).stats()
    return STRATEGY.summary() + f"; before trading costs {free['total_return']:+.2%}"
