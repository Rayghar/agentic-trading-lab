"""Interactive / API-style paper-trading broker over historical bars."""

from __future__ import annotations

from agentic_trading_lab.engine.portfolio import Portfolio
from agentic_trading_lab.types import Decision, MarketData, Snapshot, Trade


class PaperBroker:
    """Step through bars: snapshot → submit decision → advance.

    Designed for interactive REPL use or agent loops. Fills occur at the
    current bar's close (with optional commission and slippage).
    """

    def __init__(
        self,
        data: MarketData,
        initial_cash: float = 100_000.0,
        commission_rate: float = 0.001,
        slippage_bps: float = 5.0,
    ) -> None:
        if len(data) < 1:
            raise ValueError("PaperBroker requires at least one bar")
        self.data = data
        self.initial_cash = initial_cash
        self._index = 0
        self._book = Portfolio(
            cash=initial_cash,
            commission_rate=commission_rate,
            slippage_bps=slippage_bps,
        )
        self.trades: list[Trade] = []
        self.decisions: list[tuple[str, Decision]] = []

    @property
    def index(self) -> int:
        return self._index

    @property
    def done(self) -> bool:
        return self._index >= len(self.data) - 1

    @property
    def cash(self) -> float:
        return self._book.cash

    @property
    def positions(self) -> dict[str, float]:
        return dict(self._book.positions)

    def equity(self) -> float:
        return self._book.equity(self.data.mark_prices(self._index))

    def snapshot(self) -> Snapshot:
        marks = self.data.mark_prices(self._index)
        return Snapshot(
            timestamp=self.data.dates[self._index],
            bars=self.data.at(self._index),
            history=self.data.history(self._index),
            cash=self._book.cash,
            positions=dict(self._book.positions),
            equity=self._book.equity(marks),
        )

    def submit(self, decision: Decision) -> Trade | None:
        """Apply ``decision`` against the current bar and record it."""

        if decision.symbol not in self.data.symbols:
            raise ValueError(f"Unknown symbol {decision.symbol}")
        snap = self.snapshot()
        self.decisions.append((snap.timestamp, decision))
        price = snap.bars[decision.symbol].close
        fill = self._book.apply(decision, snap.timestamp, price)
        if fill is not None:
            self.trades.append(fill)
        return fill

    def advance(self) -> bool:
        """Move to the next bar. Returns False when the series is exhausted."""

        if self.done:
            return False
        self._index += 1
        return True

    def step(self, decision: Decision) -> tuple[Trade | None, Snapshot]:
        """Submit a decision and advance one bar. Returns (fill, next snapshot)."""

        fill = self.submit(decision)
        self.advance()
        return fill, self.snapshot()
