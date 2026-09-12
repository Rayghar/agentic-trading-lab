"""Trading agent protocol / abstract base."""

from __future__ import annotations

from abc import ABC, abstractmethod

from agentic_trading_lab.types import Decision, Snapshot


class TradingAgent(ABC):
    """Any agent that maps a market snapshot to a trading decision."""

    name: str = "trading-agent"

    @abstractmethod
    def decide(self, snapshot: Snapshot) -> Decision:
        """Return a single-symbol decision for the current snapshot."""

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name!r})"
