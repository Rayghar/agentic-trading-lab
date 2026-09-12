"""Offline mock LLM agent that emits structured decisions with fake reasoning."""

from __future__ import annotations

import random

from agentic_trading_lab.agents.base import TradingAgent
from agentic_trading_lab.types import Decision, Side, Snapshot


class MockLLMAgent(TradingAgent):
    """Heuristic 'LLM' that writes verbose rationale without calling a model."""

    name = "mock-llm"

    def __init__(
        self,
        symbol: str = "AAPL",
        lookback: int = 5,
        momentum_threshold: float = 0.01,
        cash_fraction: float = 0.5,
        seed: int = 7,
    ) -> None:
        if lookback < 2:
            raise ValueError("lookback must be at least 2")
        self.symbol = symbol
        self.lookback = lookback
        self.momentum_threshold = momentum_threshold
        self.cash_fraction = cash_fraction
        self.seed = seed
        self._rng = random.Random(seed)

    def decide(self, snapshot: Snapshot) -> Decision:
        history = snapshot.history.get(self.symbol, [])
        if len(history) < self.lookback:
            return Decision(
                symbol=self.symbol,
                side=Side.HOLD,
                size=0.0,
                reasoning=(
                    "SYSTEM: Insufficient context window for the mock trader. "
                    f"Need {self.lookback} bars, have {len(history)}."
                ),
                confidence=0.2,
            )

        window = history[-self.lookback :]
        start = window[0].close
        end = window[-1].close
        momentum = (end - start) / start if start else 0.0
        position = snapshot.positions.get(self.symbol, 0.0)
        price = snapshot.bars[self.symbol].close

        # Small deterministic jitter so reasoning varies but stays reproducible.
        flavor = self._rng.choice(
            [
                "I am weighing trend persistence against mean reversion.",
                "The tape looks cleaner after the last consolidation.",
                "Volatility is contained enough to size a modest ticket.",
                "I am treating this as a medium-conviction tactical idea.",
            ]
        )

        if momentum >= self.momentum_threshold and snapshot.cash > 0 and price > 0:
            size = (snapshot.cash * self.cash_fraction) / price
            return Decision(
                symbol=self.symbol,
                side=Side.BUY,
                size=size,
                reasoning=(
                    f"MOCK-LLM: {flavor} Recent {self.lookback}-bar momentum is "
                    f"{momentum:.2%}, above the {self.momentum_threshold:.2%} "
                    f"buy threshold. Recommending a long in {self.symbol}."
                ),
                confidence=min(0.95, 0.55 + abs(momentum)),
            )

        if momentum <= -self.momentum_threshold and position > 0:
            return Decision(
                symbol=self.symbol,
                side=Side.SELL,
                size=position,
                reasoning=(
                    f"MOCK-LLM: {flavor} Recent {self.lookback}-bar momentum is "
                    f"{momentum:.2%}, below the {-self.momentum_threshold:.2%} "
                    f"sell threshold. Flattening {self.symbol}."
                ),
                confidence=min(0.95, 0.55 + abs(momentum)),
            )

        return Decision(
            symbol=self.symbol,
            side=Side.HOLD,
            size=0.0,
            reasoning=(
                f"MOCK-LLM: {flavor} Momentum {momentum:.2%} is inside the "
                f"±{self.momentum_threshold:.2%} dead-band, so I stay flat-to-hold."
            ),
            confidence=0.35,
        )
