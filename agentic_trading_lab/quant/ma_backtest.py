"""#3 Moving-average crossover backtest (textbook default: 20/50-day SMA, long or flat)."""
import pandas as pd

from .strategy import Strategy


class MovingAverage(Strategy):
    name, project, universe = "ma_backtest", 3, ["SPY"]
    default = {"fast": 20, "slow": 50}
    grid = [{"fast": f, "slow": s} for f in (5, 10, 20, 50) for s in (50, 100, 200) if f < s]
    rules = "Long SPY while SMA20 > SMA50, else cash."

    def signals(self, px, p):
        fast, slow = px.rolling(p["fast"]).mean(), px.rolling(p["slow"]).mean()
        return (fast > slow).astype(float)


STRATEGY = MovingAverage()


def demo(args=()) -> str:
    return STRATEGY.summary()
