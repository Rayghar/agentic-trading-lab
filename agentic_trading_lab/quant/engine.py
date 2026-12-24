"""#21 Backtest engine: daily, weights-based, next-close fills, costs, 1% risk cap. PAPER ONLY.

A strategy returns *raw* target weights known at the close of day t. The engine
fills them at the close of day t+1, so they first earn the return of day t+2.
Risk cap: a new position is sized so that a 2-standard-deviation one-day move
(trailing 20-day covariance) loses at most 1% of equity; gross exposure <= max_gross.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .common import ann_sharpe, max_drawdown, pct, plt, prices, savefig

INITIAL_CASH = 100_000.0
RISK_CAP = 0.01
COST_BPS = 5.0
BORROW_ANNUAL = 0.005


@dataclass
class Result:
    returns: pd.Series
    weights: pd.DataFrame
    trades: list = field(default_factory=list)  # round trips: (symbol, entry, exit, pnl_fraction, open)

    @property
    def equity(self) -> pd.Series:
        return INITIAL_CASH * (1 + self.returns).cumprod()

    def stats(self) -> dict:
        r = self.returns.to_numpy()
        closed = [t for t in self.trades if not t[4]]
        total = float(np.prod(1 + r) - 1)
        return {
            "total_return": total,
            "final_equity": INITIAL_CASH * (1 + total),
            "sharpe": ann_sharpe(r),
            "max_drawdown": max_drawdown(r),
            "trades": len(self.trades),
            "win_rate": float(np.mean([t[3] > 0 for t in closed])) if closed else 0.0,
        }


def size_weights(raw: np.ndarray, rets: np.ndarray, risk_cap: float, max_gross: float, window: int = 20) -> np.ndarray:
    """Scale raw weights to the risk cap when the signal changes; only cut (never add) in between."""
    n, k = raw.shape
    out = np.zeros((n, k))
    prev_raw, prev = np.zeros(k), np.zeros(k)
    for t in range(n):
        if t < window:  # not enough history to size a position yet
            continue
        target = np.nan_to_num(raw[t])
        changed = not np.allclose(target, prev_raw, atol=1e-9)
        w = target.copy() if changed else prev.copy()
        if np.any(w != 0):
            gross = np.abs(w).sum()
            if gross > max_gross:
                w *= max_gross / gross
            if risk_cap:
                cov = np.atleast_2d(np.cov(rets[t - window + 1 : t + 1], rowvar=False))
                risk = 2 * float(np.sqrt(max(w @ cov @ w, 0.0)))
                # allow 25% drift before trimming an existing position
                if risk > risk_cap * (1.0 if changed else 1.25):
                    w *= risk_cap / risk
        out[t] = w
        prev_raw, prev = target, w
    return out


def backtest(
    px: pd.DataFrame,
    raw_weights: pd.DataFrame,
    cost_bps: float = COST_BPS,
    risk_cap: float | None = RISK_CAP,
    max_gross: float = 1.0,
    start: int = 0,
) -> Result:
    rets = px.pct_change().fillna(0.0).to_numpy()
    raw = raw_weights.reindex(index=px.index, columns=px.columns).to_numpy(dtype=float)
    sized = size_weights(raw, rets, risk_cap or 0.0, max_gross)
    held = np.zeros_like(sized)
    held[2:] = sized[:-2]
    turnover = np.abs(np.diff(held, axis=0, prepend=np.zeros((1, held.shape[1]))))
    contrib = held * rets - turnover * cost_bps / 1e4 - np.clip(-held, 0, None) * BORROW_ANNUAL / 252
    idx = px.index[start:]
    held, contrib = held[start:], contrib[start:]
    trades = []
    for j, sym in enumerate(px.columns):
        side, entry, pnl = 0, None, 0.0
        for t in range(len(idx)):
            s = int(np.sign(held[t, j])) if abs(held[t, j]) > 1e-9 else 0
            if s != side:
                if side != 0:
                    trades.append((sym, idx[entry], idx[t], pnl + (contrib[t, j] if s == 0 else 0.0), False))
                side, entry, pnl = s, t if s else None, 0.0
            if side:
                pnl += contrib[t, j]
        if side:
            trades.append((sym, idx[entry], idx[-1], pnl, True))
    return Result(pd.Series(contrib.sum(axis=1), index=idx), pd.DataFrame(held, index=idx, columns=px.columns), trades)


def buy_and_hold(px: pd.DataFrame, symbols: list[str] | None = None, cost_bps: float = COST_BPS) -> Result:
    """Fully invested, equal money at the start, never rebalanced."""
    symbols = symbols or list(px.columns)
    sub = px[symbols]
    eq = (sub / sub.iloc[0]).mean(axis=1) * (1 - cost_bps / 1e4)
    r = eq.pct_change()
    r.iloc[0] = -cost_bps / 1e4
    return Result(r, pd.DataFrame(1 / len(symbols), index=px.index, columns=symbols),
                  [(s, px.index[0], px.index[-1], 0.0, True) for s in symbols])


def demo(args=()) -> str:
    px = prices(["SPY"])
    raw = pd.DataFrame(1.0, index=px.index, columns=px.columns)
    capped, bh = backtest(px, raw), buy_and_hold(px)
    fig, ax = plt().subplots(figsize=(9, 4))
    capped.equity.plot(ax=ax, label="engine: always long, 1% risk cap")
    bh.equity.plot(ax=ax, label="buy and hold")
    ax.legend()
    savefig(fig, "engine")
    a, b = capped.stats(), bh.stats()
    return (f"SPY 10y from $100k: risk-capped always-long {pct(a['total_return'])} (maxDD {a['max_drawdown']:.1%}) "
            f"vs buy-and-hold {pct(b['total_return'])} (maxDD {b['max_drawdown']:.1%})")
