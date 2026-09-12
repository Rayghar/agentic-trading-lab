"""CopyFlowAgent — consume Radar Burst/Exit alerts as trading decisions.

Paper/research signal simulation. Maps a radar token onto a backtest symbol
and sizes from the existing Portfolio / PaperBroker path. Not live execution.
"""

from __future__ import annotations

from collections.abc import Iterable

from agentic_trading_lab.agents.base import TradingAgent
from agentic_trading_lab.radar.types import BurstAlert, ExitAlert, RadarResult
from agentic_trading_lab.radar.util import parse_ts
from agentic_trading_lab.types import Decision, Side, Snapshot


class CopyFlowAgent(TradingAgent):
    """Buy on a due BurstAlert, sell on a due ExitAlert, otherwise hold."""

    name = "copy-flow"

    def __init__(
        self,
        symbol: str = "AAPL",
        token_map: dict[str, str] | None = None,
        bursts: Iterable[BurstAlert] | None = None,
        exits: Iterable[ExitAlert] | None = None,
        cash_fraction: float = 0.8,
    ) -> None:
        if not 0.0 < cash_fraction <= 1.0:
            raise ValueError("cash_fraction must be in (0, 1]")
        self.symbol = symbol
        self.token_map = dict(token_map or {})
        self.cash_fraction = cash_fraction
        self._bursts: list[BurstAlert] = list(bursts or [])
        self._exits: list[ExitAlert] = list(exits or [])
        self._acted_bursts: set[int] = set()
        self._acted_exits: set[int] = set()

    @classmethod
    def from_radar(
        cls,
        result: RadarResult,
        symbol: str = "AAPL",
        token_map: dict[str, str] | None = None,
        cash_fraction: float = 0.8,
    ) -> CopyFlowAgent:
        return cls(
            symbol=symbol,
            token_map=token_map,
            bursts=result.bursts,
            exits=result.exits,
            cash_fraction=cash_fraction,
        )

    def add_bursts(self, alerts: Iterable[BurstAlert]) -> None:
        self._bursts.extend(alerts)

    def add_exits(self, alerts: Iterable[ExitAlert]) -> None:
        self._exits.extend(alerts)

    def _maps_here(self, token: str) -> bool:
        mapped = self.token_map.get(token, token)
        return mapped == self.symbol

    def _due(self, alert_ts: str, snap_ts: str) -> bool:
        return parse_ts(snap_ts) >= parse_ts(alert_ts)

    def decide(self, snapshot: Snapshot) -> Decision:
        if self.symbol not in snapshot.bars:
            return Decision(
                symbol=self.symbol,
                side=Side.HOLD,
                size=0.0,
                reasoning=f"CopyFlow: {self.symbol} missing from snapshot.",
                confidence=0.1,
            )

        position = snapshot.positions.get(self.symbol, 0.0)
        ts = snapshot.timestamp

        for idx, alert in enumerate(self._exits):
            if idx in self._acted_exits:
                continue
            if not self._maps_here(alert.token):
                continue
            if position > 0 and self._due(alert.timestamp, ts):
                self._acted_exits.add(idx)
                return Decision(
                    symbol=self.symbol,
                    side=Side.SELL,
                    size=position,
                    reasoning=(
                        f"CopyFlow: ExitAlert {alert.wallet_id} sold {alert.token} "
                        f"at {alert.timestamp} (score={alert.score:.1f}). "
                        f"Flattening mapped symbol {self.symbol}."
                    ),
                    confidence=0.75,
                )

        for idx, alert in enumerate(self._bursts):
            if idx in self._acted_bursts:
                continue
            if not self._maps_here(alert.token):
                continue
            if snapshot.cash <= 0 or not self._due(alert.timestamp, ts):
                continue
            price = snapshot.bars[self.symbol].close
            if price <= 0:
                continue
            self._acted_bursts.add(idx)
            size = (snapshot.cash * self.cash_fraction) / price
            return Decision(
                symbol=self.symbol,
                side=Side.BUY,
                size=size,
                reasoning=(
                    f"CopyFlow: BurstAlert {alert.token} at {alert.timestamp} "
                    f"with {len(alert.wallets)} wallets "
                    f"(scores={{{', '.join(f'{w}:{alert.scores.get(w, 0):.0f}' for w in alert.wallets)}}}). "
                    f"Mapping {alert.token}→{self.symbol}."
                ),
                confidence=0.7,
            )

        return Decision(
            symbol=self.symbol,
            side=Side.HOLD,
            size=0.0,
            reasoning="CopyFlow: no due Burst/Exit alert for this symbol.",
            confidence=0.3,
        )
