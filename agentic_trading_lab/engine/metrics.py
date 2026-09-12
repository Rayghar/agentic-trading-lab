"""Performance metrics from an equity curve and trade list."""

from __future__ import annotations

import math
from typing import Iterable

from agentic_trading_lab.types import Trade


def _daily_returns(equity: list[float]) -> list[float]:
    returns: list[float] = []
    for prev, curr in zip(equity, equity[1:]):
        if prev == 0:
            returns.append(0.0)
        else:
            returns.append((curr - prev) / prev)
    return returns


def max_drawdown(equity: list[float]) -> float:
    """Largest peak-to-trough decline as a positive fraction."""

    if not equity:
        return 0.0
    peak = equity[0]
    worst = 0.0
    for value in equity:
        if value > peak:
            peak = value
        if peak > 0:
            dd = (peak - value) / peak
            if dd > worst:
                worst = dd
    return worst


def sharpe_ratio(returns: list[float], periods_per_year: int = 252) -> float:
    """Annualized Sharpe-like ratio (risk-free rate = 0)."""

    if len(returns) < 2:
        return 0.0
    mean = sum(returns) / len(returns)
    var = sum((r - mean) ** 2 for r in returns) / (len(returns) - 1)
    std = math.sqrt(var)
    if std == 0:
        return 0.0
    return (mean / std) * math.sqrt(periods_per_year)


def compute_metrics(
    equity_curve: Iterable[tuple[str, float]],
    trades: Iterable[Trade],
    initial_cash: float,
) -> dict[str, float]:
    points = list(equity_curve)
    equity = [value for _, value in points]
    final = equity[-1] if equity else initial_cash
    start = initial_cash if initial_cash else (equity[0] if equity else 0.0)
    total_return = (final - start) / start if start else 0.0
    returns = _daily_returns(equity)
    trade_list = list(trades)
    wins = 0
    # A crude win count: sells that raise cash vs average buy are handled
    # elsewhere; here we just expose raw trade count plus return stats.
    _ = wins
    return {
        "total_return": total_return,
        "final_equity": final,
        "max_drawdown": max_drawdown(equity),
        "sharpe": sharpe_ratio(returns),
        "trade_count": float(len(trade_list)),
        "n_bars": float(len(equity)),
        "volatility": (
            math.sqrt(
                sum((r - sum(returns) / len(returns)) ** 2 for r in returns)
                / (len(returns) - 1)
            )
            * math.sqrt(252)
            if len(returns) >= 2
            else 0.0
        ),
    }
