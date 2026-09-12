"""CopyFlowAgent consumes Burst/Exit alerts as decisions."""

from __future__ import annotations

import pytest

from agentic_trading_lab.agents.copy_flow import CopyFlowAgent
from agentic_trading_lab.engine.backtest import run_backtest
from agentic_trading_lab.radar.types import BurstAlert, ExitAlert
from agentic_trading_lab.types import Side
from tests.conftest import market_from_closes, snapshot_from_closes


def _burst(token: str = "PEPE", ts: str = "2024-02-01T14:19:00") -> BurstAlert:
    return BurstAlert(
        token=token,
        timestamp=ts,
        wallets=("0xAAA1", "0xBBB2", "0xCCC3", "0xDDD4"),
        scores={"0xAAA1": 90, "0xBBB2": 91, "0xCCC3": 88, "0xDDD4": 87},
        window_minutes=30,
    )


def _exit(token: str = "PEPE", ts: str = "2024-02-15T10:00:00") -> ExitAlert:
    return ExitAlert(
        token=token,
        timestamp=ts,
        wallet_id="0xAAA1",
        score=90.0,
        size=1.0,
        price=2.0,
        tx_id="exit",
    )


def test_hold_before_alerts() -> None:
    agent = CopyFlowAgent(symbol="AAPL", token_map={"PEPE": "AAPL"}, bursts=[_burst()])
    snap = snapshot_from_closes([100, 101, 102], symbol="AAPL")
    # snapshot dates start 2024-01-02 — before Feb burst
    decision = agent.decide(snap)
    assert decision.side is Side.HOLD


def test_buy_on_due_burst() -> None:
    agent = CopyFlowAgent(
        symbol="AAPL", token_map={"PEPE": "AAPL"}, bursts=[_burst("PEPE", "2024-01-02")]
    )
    snap = snapshot_from_closes([100, 101, 102], symbol="AAPL", cash=10_000.0)
    decision = agent.decide(snap)
    assert decision.side is Side.BUY
    assert decision.size > 0
    assert "BurstAlert" in decision.reasoning


def test_sell_on_due_exit_when_in_position() -> None:
    agent = CopyFlowAgent(
        symbol="AAPL",
        token_map={"PEPE": "AAPL"},
        exits=[_exit("PEPE", "2024-01-02")],
    )
    snap = snapshot_from_closes(
        [100, 101, 102], symbol="AAPL", cash=0.0, positions={"AAPL": 4.0}
    )
    decision = agent.decide(snap)
    assert decision.side is Side.SELL
    assert decision.size == 4.0
    assert "ExitAlert" in decision.reasoning


def test_unmapped_token_is_ignored() -> None:
    agent = CopyFlowAgent(symbol="AAPL", token_map={"PEPE": "AAPL"}, bursts=[_burst("DOGE")])
    snap = snapshot_from_closes([100, 101], symbol="AAPL", cash=10_000.0)
    assert agent.decide(snap).side is Side.HOLD


def test_copy_flow_backtest_buys_then_sells() -> None:
    data = market_from_closes("AAPL", [100.0, 100.0, 110.0, 105.0, 100.0])
    # dates: 2024-01-02 .. weekdays
    dates = data.dates
    agent = CopyFlowAgent(
        symbol="AAPL",
        token_map={"PEPE": "AAPL"},
        bursts=[_burst("PEPE", dates[1])],
        exits=[_exit("PEPE", dates[3])],
        cash_fraction=1.0,
    )
    result = run_backtest(
        agent, data, initial_cash=1_000.0, commission_rate=0.0, slippage_bps=0.0
    )
    sides = [t.side for t in result.trades]
    assert Side.BUY in sides
    assert Side.SELL in sides


def test_rejects_bad_cash_fraction() -> None:
    with pytest.raises(ValueError):
        CopyFlowAgent(cash_fraction=0.0)
