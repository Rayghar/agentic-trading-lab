"""#11 Pairs trading KO/PEP (textbook default: 60-day hedge ratio, enter |z|>2, exit |z|<0.5, stop |z|>4)."""
import numpy as np
import pandas as pd

from .strategy import Strategy


class Pairs(Strategy):
    name, project, universe = "pairs", 11, ["KO", "PEP"]
    default = {"window": 60, "entry": 2.0, "exit": 0.5}
    grid = [{"window": w, "entry": e, "exit": x} for w in (30, 60, 120) for e in (1.5, 2.0, 2.5) for x in (0.0, 0.5)]
    max_gross = 2.0
    rules = "KO vs PEP log-price spread z-score: enter beyond 2, exit inside 0.5, stop beyond 4."

    def signals(self, px, p):
        y, x = np.log(px.iloc[:, 0]), np.log(px.iloc[:, 1])
        n = p["window"]
        beta = y.rolling(n).cov(x) / x.rolling(n).var()
        alpha = y.rolling(n).mean() - beta * x.rolling(n).mean()
        spread = y - alpha - beta * x
        z = (spread / spread.rolling(n).std()).to_numpy()
        b = beta.to_numpy()
        out = np.zeros((len(px), 2))
        pos, w, stopped = 0, np.zeros(2), False
        for t in range(len(px)):
            if not np.isfinite(z[t]):
                continue
            if stopped and abs(z[t]) < p["exit"] + 0.5:
                stopped = False
            if pos and (abs(z[t]) > 4 or abs(z[t]) <= p["exit"] or pos * z[t] >= 0):
                stopped = abs(z[t]) > 4
                pos, w = 0, np.zeros(2)
            if not pos and not stopped and p["entry"] < abs(z[t]) <= 4:
                pos = -int(np.sign(z[t]))  # +1 = long the spread
                w = pos * np.array([1.0, -b[t]]) / (1 + abs(b[t]))  # hedge ratio fixed at entry
            out[t] = w
        return pd.DataFrame(out, index=px.index, columns=px.columns)


STRATEGY = Pairs()


def demo(args=()) -> str:
    return STRATEGY.summary()
