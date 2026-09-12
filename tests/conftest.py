"""Shared fixtures for offline tests."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from agentic_trading_lab.types import Bar, MarketData, Snapshot


def _weekdays(start: str, n: int) -> list[str]:
    day = date.fromisoformat(start)
    out: list[str] = []
    while len(out) < n:
        if day.weekday() < 5:
            out.append(day.isoformat())
        day += timedelta(days=1)
    return out


def bars_from_closes(symbol: str, closes: list[float], start: str = "2024-01-02") -> list[Bar]:
    dates = _weekdays(start, len(closes))
    series = []
    for ts, close in zip(dates, closes):
        series.append(
            Bar(
                timestamp=ts,
                symbol=symbol,
                open=close,
                high=close,
                low=close,
                close=close,
                volume=1_000_000.0,
            )
        )
    return series


def market_from_closes(symbol: str, closes: list[float]) -> MarketData:
    series = bars_from_closes(symbol, closes)
    return MarketData(symbols=[symbol], dates=[b.timestamp for b in series], bars={symbol: series})


def snapshot_from_closes(
    closes: list[float],
    symbol: str = "AAPL",
    cash: float = 100_000.0,
    positions: dict[str, float] | None = None,
) -> Snapshot:
    series = bars_from_closes(symbol, closes)
    current = series[-1]
    return Snapshot(
        timestamp=current.timestamp,
        bars={symbol: current},
        history={symbol: series},
        cash=cash,
        positions=dict(positions or {}),
        equity=cash + current.close * (positions or {}).get(symbol, 0.0),
    )


@pytest.fixture
def rising_closes() -> list[float]:
    return [100.0 + i for i in range(30)]


@pytest.fixture
def sample_market() -> MarketData:
    from agentic_trading_lab.data import load_sample_ohlcv

    return load_sample_ohlcv()
