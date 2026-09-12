"""Walk-forward backtest engine with a buy-and-hold baseline."""

from __future__ import annotations

from agentic_trading_lab.agents.base import TradingAgent
from agentic_trading_lab.engine.metrics import compute_metrics
from agentic_trading_lab.engine.portfolio import Portfolio
from agentic_trading_lab.types import (
    BacktestResult,
    Decision,
    MarketData,
    Side,
    Snapshot,
    Trade,
)


def _snapshot(data: MarketData, index: int, book: Portfolio) -> Snapshot:
    marks = data.mark_prices(index)
    return Snapshot(
        timestamp=data.dates[index],
        bars=data.at(index),
        history=data.history(index),
        cash=book.cash,
        positions=dict(book.positions),
        equity=book.equity(marks),
    )


def _buy_and_hold(
    data: MarketData,
    initial_cash: float,
    commission_rate: float,
    slippage_bps: float,
    symbol: str,
) -> tuple[list[tuple[str, float]], list[Trade]]:
    book = Portfolio(
        cash=initial_cash,
        commission_rate=commission_rate,
        slippage_bps=slippage_bps,
    )
    first = data.at(0)[symbol]
    decision = Decision(
        symbol=symbol,
        side=Side.BUY,
        size=initial_cash / first.close if first.close else 0.0,
        reasoning="Buy-and-hold baseline: invest available cash on bar 0.",
    )
    trades: list[Trade] = []
    fill = book.apply(decision, first.timestamp, first.close)
    if fill is not None:
        trades.append(fill)
    curve: list[tuple[str, float]] = []
    for index in range(len(data)):
        curve.append((data.dates[index], book.equity(data.mark_prices(index))))
    return curve, trades


class BacktestEngine:
    """Replay ``MarketData`` bar-by-bar, calling ``agent.decide`` each step."""

    def __init__(
        self,
        data: MarketData,
        initial_cash: float = 100_000.0,
        commission_rate: float = 0.001,
        slippage_bps: float = 5.0,
        fill_on: str = "close",
    ) -> None:
        if initial_cash <= 0:
            raise ValueError("initial_cash must be positive")
        if fill_on not in {"close", "open"}:
            raise ValueError("fill_on must be 'close' or 'open'")
        self.data = data
        self.initial_cash = initial_cash
        self.commission_rate = commission_rate
        self.slippage_bps = slippage_bps
        self.fill_on = fill_on

    def _fill_price(self, symbol: str, index: int) -> float:
        bar = self.data.at(index)[symbol]
        return bar.close if self.fill_on == "close" else bar.open

    def run(self, agent: TradingAgent, baseline_symbol: str | None = None) -> BacktestResult:
        book = Portfolio(
            cash=self.initial_cash,
            commission_rate=self.commission_rate,
            slippage_bps=self.slippage_bps,
        )
        trades: list[Trade] = []
        decisions: list[tuple[str, Decision]] = []
        equity_curve: list[tuple[str, float]] = []

        for index in range(len(self.data)):
            snap = _snapshot(self.data, index, book)
            decision = agent.decide(snap)
            decisions.append((snap.timestamp, decision))
            if decision.symbol not in self.data.symbols:
                raise ValueError(f"Agent decided on unknown symbol {decision.symbol}")
            fill = book.apply(
                decision,
                snap.timestamp,
                self._fill_price(decision.symbol, index),
            )
            if fill is not None:
                trades.append(fill)
            equity_curve.append((snap.timestamp, book.equity(self.data.mark_prices(index))))

        symbol = baseline_symbol or self.data.symbols[0]
        bh_curve, bh_trades = _buy_and_hold(
            self.data,
            self.initial_cash,
            self.commission_rate,
            self.slippage_bps,
            symbol,
        )
        return BacktestResult(
            equity_curve=equity_curve,
            trades=trades,
            decisions=decisions,
            metrics=compute_metrics(equity_curve, trades, self.initial_cash),
            buy_and_hold_metrics=compute_metrics(
                bh_curve, bh_trades, self.initial_cash
            ),
            buy_and_hold_equity_curve=bh_curve,
            initial_cash=self.initial_cash,
            final_equity=equity_curve[-1][1] if equity_curve else self.initial_cash,
        )


def run_backtest(
    agent: TradingAgent,
    data: MarketData,
    initial_cash: float = 100_000.0,
    commission_rate: float = 0.001,
    slippage_bps: float = 5.0,
) -> BacktestResult:
    """Convenience wrapper around :class:`BacktestEngine`."""

    return BacktestEngine(
        data,
        initial_cash=initial_cash,
        commission_rate=commission_rate,
        slippage_bps=slippage_bps,
    ).run(agent)

