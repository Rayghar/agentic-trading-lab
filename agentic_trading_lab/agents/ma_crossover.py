"""Deterministic moving-average crossover agent (no API keys)."""

from __future__ import annotations

from agentic_trading_lab.agents.base import TradingAgent
from agentic_trading_lab.types import Decision, Side, Snapshot


def _sma(closes: list[float], window: int) -> float | None:
    if len(closes) < window or window <= 0:
        return None
    return sum(closes[-window:]) / window


class MovingAverageCrossoverAgent(TradingAgent):
    """Buy when fast SMA crosses above slow SMA; sell on the opposite cross."""

    name = "ma-crossover"

    def __init__(
        self,
        symbol: str = "AAPL",
        fast: int = 5,
        slow: int = 20,
        cash_fraction: float = 0.95,
    ) -> None:
        if fast <= 0 or slow <= 0:
            raise ValueError("fast and slow windows must be positive")
        if fast >= slow:
            raise ValueError("fast window must be shorter than slow window")
        if not 0.0 < cash_fraction <= 1.0:
            raise ValueError("cash_fraction must be in (0, 1]")
        self.symbol = symbol
        self.fast = fast
        self.slow = slow
        self.cash_fraction = cash_fraction

    def decide(self, snapshot: Snapshot) -> Decision:
        history = snapshot.history.get(self.symbol, [])
        closes = [bar.close for bar in history]
        if len(closes) < self.slow + 1:
            return Decision(
                symbol=self.symbol,
                side=Side.HOLD,
                size=0.0,
                reasoning=(
                    f"Not enough history for {self.slow}-bar slow MA "
                    f"({len(closes)} bars available)."
                ),
            )

        prev_fast = _sma(closes[:-1], self.fast)
        prev_slow = _sma(closes[:-1], self.slow)
        curr_fast = _sma(closes, self.fast)
        curr_slow = _sma(closes, self.slow)
        if None in (prev_fast, prev_slow, curr_fast, curr_slow):
            return Decision(
                symbol=self.symbol,
                side=Side.HOLD,
                size=0.0,
                reasoning="Unable to compute both moving averages.",
            )

        price = snapshot.bars[self.symbol].close
        position = snapshot.positions.get(self.symbol, 0.0)
        bullish = prev_fast <= prev_slow and curr_fast > curr_slow
        bearish = prev_fast >= prev_slow and curr_fast < curr_slow

        if bullish and snapshot.cash > 0 and price > 0:
            size = (snapshot.cash * self.cash_fraction) / price
            return Decision(
                symbol=self.symbol,
                side=Side.BUY,
                size=size,
                reasoning=(
                    f"Bullish crossover: fast SMA({self.fast})={curr_fast:.4f} "
                    f"crossed above slow SMA({self.slow})={curr_slow:.4f}."
                ),
                confidence=0.8,
            )

        if bearish and position > 0:
            return Decision(
                symbol=self.symbol,
                side=Side.SELL,
                size=position,
                reasoning=(
                    f"Bearish crossover: fast SMA({self.fast})={curr_fast:.4f} "
                    f"crossed below slow SMA({self.slow})={curr_slow:.4f}."
                ),
                confidence=0.8,
            )

        return Decision(
            symbol=self.symbol,
            side=Side.HOLD,
            size=0.0,
            reasoning=(
                f"No crossover. fast={curr_fast:.4f} slow={curr_slow:.4f} "
                f"position={position:.4f}."
            ),
            confidence=0.4,
        )
