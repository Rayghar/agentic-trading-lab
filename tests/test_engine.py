"""Backtest engine tests."""

from __future__ import annotations

import pytest

from agentic_trading_lab.agents.base import TradingAgent
from agentic_trading_lab.engine.backtest import BacktestEngine, run_backtest
from agentic_trading_lab.types import Decision, Side, Snapshot
from tests.conftest import market_from_closes


class HoldAgent(TradingAgent):
    name = "hold"

    def decide(self, snapshot: Snapshot) -> Decision:
        symbol = next(iter(snapshot.bars))
        return Decision(symbol=symbol, side=Side.HOLD, size=0.0, reasoning="flat")


class BuyOnceAgent(TradingAgent):
    name = "buy-once"

    def __init__(self) -> None:
        self.bought = False

    def decide(self, snapshot: Snapshot) -> Decision:
        symbol = next(iter(snapshot.bars))
        if self.bought or snapshot.cash <= 0:
            return Decision(symbol=symbol, side=Side.HOLD, size=0.0, reasoning="done")
        self.bought = True
        price = snapshot.bars[symbol].close
        return Decision(
            symbol=symbol,
            side=Side.BUY,
            size=snapshot.cash / price,
            reasoning="all-in",
        )


class FlipAgent(TradingAgent):
    name = "flip"

    def decide(self, snapshot: Snapshot) -> Decision:
        symbol = next(iter(snapshot.bars))
        price = snapshot.bars[symbol].close
        if snapshot.positions.get(symbol, 0.0) <= 0:
            return Decision(
                symbol=symbol,
                side=Side.BUY,
                size=snapshot.cash / price if price else 0.0,
                reasoning="buy",
            )
        return Decision(
            symbol=symbol,
            side=Side.SELL,
            size=snapshot.positions[symbol],
            reasoning="sell",
        )


def test_hold_agent_never_trades_and_equity_stays_cash() -> None:
    data = market_from_closes("AAPL", [100, 110, 90, 105])
    result = run_backtest(
        HoldAgent(),
        data,
        initial_cash=10_000.0,
        commission_rate=0.0,
        slippage_bps=0.0,
    )
    assert result.trades == []
    assert result.metrics["trade_count"] == 0
    assert all(equity == 10_000.0 for _, equity in result.equity_curve)
    assert len(result.equity_curve) == len(data)
    assert len(result.decisions) == len(data)


def test_buy_once_tracks_mark_to_market() -> None:
    data = market_from_closes("AAPL", [100.0, 110.0, 120.0])
    result = run_backtest(
        BuyOnceAgent(),
        data,
        initial_cash=10_000.0,
        commission_rate=0.0,
        slippage_bps=0.0,
    )
    assert len(result.trades) == 1
    assert result.trades[0].side is Side.BUY
    assert result.metrics["total_return"] == pytest.approx(0.20)
    assert result.final_equity == pytest.approx(12_000.0)


def test_commission_and_slippage_reduce_shares() -> None:
    data = market_from_closes("AAPL", [100.0, 100.0])
    cheap = run_backtest(
        BuyOnceAgent(),
        data,
        initial_cash=10_000.0,
        commission_rate=0.0,
        slippage_bps=0.0,
    )
    costly = run_backtest(
        BuyOnceAgent(),
        data,
        initial_cash=10_000.0,
        commission_rate=0.01,
        slippage_bps=50.0,
    )
    assert cheap.trades[0].quantity > costly.trades[0].quantity
    assert costly.trades[0].commission > 0
    assert costly.final_equity < cheap.final_equity


def test_buy_and_hold_baseline_matches_all_in() -> None:
    data = market_from_closes("AAPL", [50.0, 55.0, 60.0, 70.0])
    result = run_backtest(
        HoldAgent(),
        data,
        initial_cash=5_000.0,
        commission_rate=0.0,
        slippage_bps=0.0,
    )
    assert result.metrics["total_return"] == 0.0
    assert result.buy_and_hold_metrics["total_return"] == pytest.approx(0.40)
    assert result.buy_and_hold_metrics["trade_count"] == 1
    assert len(result.buy_and_hold_equity_curve) == len(data)


def test_engine_rejects_unknown_symbol() -> None:
    class Bad(TradingAgent):
        def decide(self, snapshot: Snapshot) -> Decision:
            return Decision(symbol="NOPE", side=Side.BUY, size=1.0, reasoning="x")

    data = market_from_closes("AAPL", [10.0, 11.0])
    engine = BacktestEngine(data, initial_cash=1_000.0)
    with pytest.raises(ValueError, match="unknown symbol"):
        engine.run(Bad())


def test_flip_agent_records_buy_and_sell() -> None:
    data = market_from_closes("AAPL", [100.0, 100.0, 100.0])
    result = run_backtest(
        FlipAgent(),
        data,
        initial_cash=1_000.0,
        commission_rate=0.0,
        slippage_bps=0.0,
    )
    sides = [t.side for t in result.trades]
    assert Side.BUY in sides
    assert Side.SELL in sides
