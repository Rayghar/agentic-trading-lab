"""Synthetic geometric Brownian motion OHLCV generator."""

from __future__ import annotations

import math
import random
from datetime import date, timedelta

from agentic_trading_lab.types import Bar, MarketData


def _next_weekday(day: date) -> date:
    nxt = day + timedelta(days=1)
    while nxt.weekday() >= 5:
        nxt += timedelta(days=1)
    return nxt


def generate_gbm_ohlcv(
    symbols: list[str] | None = None,
    n_bars: int = 80,
    start_date: str = "2024-01-02",
    start_prices: dict[str, float] | None = None,
    mu: float = 0.0004,
    sigma: float = 0.015,
    seed: int = 42,
) -> MarketData:
    """Generate daily OHLCV paths via geometric Brownian motion.

    Intraday high/low/open are derived from the close with a small random range
    so the series looks like real bars without needing a second process.
    """

    if n_bars < 2:
        raise ValueError("n_bars must be at least 2")

    symbols = list(symbols or ["AAPL", "MSFT"])
    rng = random.Random(seed)
    starts = dict(start_prices or {})
    defaults = {"AAPL": 180.0, "MSFT": 380.0}

    day = date.fromisoformat(start_date)
    dates: list[str] = []
    bars: dict[str, list[Bar]] = {symbol: [] for symbol in symbols}
    prices = {
        symbol: float(starts.get(symbol, defaults.get(symbol, 100.0)))
        for symbol in symbols
    }

    for _ in range(n_bars):
        stamp = day.isoformat()
        dates.append(stamp)
        for symbol in symbols:
            shock = rng.gauss(0.0, 1.0)
            close = prices[symbol] * math.exp((mu - 0.5 * sigma * sigma) + sigma * shock)
            open_px = prices[symbol] * (1.0 + rng.uniform(-0.004, 0.004))
            high = max(open_px, close) * (1.0 + rng.uniform(0.0, 0.008))
            low = min(open_px, close) * (1.0 - rng.uniform(0.0, 0.008))
            volume = float(rng.randint(8_000_000, 45_000_000))
            bars[symbol].append(
                Bar(
                    timestamp=stamp,
                    symbol=symbol,
                    open=round(open_px, 4),
                    high=round(high, 4),
                    low=round(low, 4),
                    close=round(close, 4),
                    volume=volume,
                )
            )
            prices[symbol] = close
        day = _next_weekday(day)

    return MarketData(symbols=symbols, dates=dates, bars=bars)
