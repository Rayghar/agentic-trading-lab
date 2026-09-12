"""Shared domain types for snapshots, decisions, trades, and market data."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Side(str, Enum):
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


@dataclass(frozen=True)
class Bar:
    timestamp: str
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class Decision:
    symbol: str
    side: Side
    size: float
    reasoning: str
    confidence: float = 1.0

    def __post_init__(self) -> None:
        if self.size < 0:
            raise ValueError("Decision.size must be non-negative")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("Decision.confidence must be in [0, 1]")
        if self.side is Side.HOLD and self.size != 0:
            object.__setattr__(self, "size", 0.0)


@dataclass
class Snapshot:
    """Point-in-time view the agent sees before deciding."""

    timestamp: str
    bars: dict[str, Bar]
    history: dict[str, list[Bar]]
    cash: float
    positions: dict[str, float]
    equity: float


@dataclass(frozen=True)
class Trade:
    timestamp: str
    symbol: str
    side: Side
    quantity: float
    price: float
    commission: float
    slippage: float


@dataclass
class MarketData:
    """Aligned multi-symbol OHLCV series."""

    symbols: list[str]
    dates: list[str]
    bars: dict[str, list[Bar]]

    def __post_init__(self) -> None:
        n = len(self.dates)
        if n == 0:
            raise ValueError("MarketData requires at least one bar")
        for symbol in self.symbols:
            series = self.bars.get(symbol)
            if series is None:
                raise ValueError(f"Missing bars for symbol {symbol}")
            if len(series) != n:
                raise ValueError(
                    f"Bars for {symbol} have length {len(series)}, expected {n}"
                )

    def __len__(self) -> int:
        return len(self.dates)

    def at(self, index: int) -> dict[str, Bar]:
        return {symbol: self.bars[symbol][index] for symbol in self.symbols}

    def history(self, index: int) -> dict[str, list[Bar]]:
        end = index + 1
        return {symbol: self.bars[symbol][:end] for symbol in self.symbols}

    def mark_prices(self, index: int) -> dict[str, float]:
        return {symbol: self.bars[symbol][index].close for symbol in self.symbols}


@dataclass
class BacktestResult:
    equity_curve: list[tuple[str, float]]
    trades: list[Trade]
    decisions: list[tuple[str, Decision]]
    metrics: dict[str, float]
    buy_and_hold_metrics: dict[str, float]
    buy_and_hold_equity_curve: list[tuple[str, float]] = field(default_factory=list)
    initial_cash: float = 0.0
    final_equity: float = 0.0
