"""Common harness for the strategy-like projects. PAPER ONLY.

Every default rule set below is a standard textbook default - none came from the TikTok video.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .common import ann_sharpe, max_drawdown, pct, plt, prices, savefig
from .engine import INITIAL_CASH, Result, backtest, buy_and_hold


def permute_prices(px: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Shuffle whole days of returns (keeps cross-asset correlation, destroys time order)."""
    r = px.pct_change().iloc[1:].to_numpy()
    r = r[rng.permutation(len(r))]
    values = np.vstack([px.iloc[0].to_numpy(), px.iloc[0].to_numpy() * np.cumprod(1 + r, axis=0)])
    return pd.DataFrame(values, index=px.index, columns=px.columns)


class Strategy:
    """Subclasses set the class attributes and implement `signals`."""

    name = ""
    project = 0
    universe: list[str] = []
    period = "10y"
    default: dict = {}
    grid: list[dict] = []
    warmup = 252
    max_gross = 1.0
    rules = ""
    bench_symbols: list[str] | None = None
    n_perm = 200

    def load(self):
        return prices(self.universe, self.period)

    def signals(self, data, params) -> pd.DataFrame:
        raise NotImplementedError

    def backtest(self, data, params=None) -> Result:
        return backtest(data, self.signals(data, params or self.default), max_gross=self.max_gross, start=self.warmup)

    def benchmark(self, data) -> Result:
        return buy_and_hold(data.iloc[self.warmup :], self.bench_symbols)

    def run(self, data, params):
        res = self.backtest(data, params)
        return res.returns.to_numpy(), len(res.trades)

    def permute(self, data, rng):
        return permute_prices(data, rng)

    def summary(self) -> str:
        data = self.load()
        res, bench = self.backtest(data), self.benchmark(data)
        a, b = res.stats(), bench.stats()
        fig, ax = plt().subplots(figsize=(9, 4))
        res.equity.plot(ax=ax, label=self.name)
        bench.equity.plot(ax=ax, label="buy and hold")
        ax.set_title(f"#{self.project} {self.name}: $100k paper backtest")
        ax.legend()
        savefig(fig, self.name)
        return (f"{res.returns.index[0].date()} to {res.returns.index[-1].date()}: {pct(a['total_return'])} "
                f"(${a['final_equity']:,.0f}), Sharpe {a['sharpe']:.2f}, maxDD {a['max_drawdown']:.1%}, "
                f"{a['trades']} trades vs buy-and-hold {pct(b['total_return'])}, Sharpe {b['sharpe']:.2f}")
