"""Paper broker interactive API tests."""

from __future__ import annotations

import pytest

from agentic_trading_lab.engine.paper import PaperBroker
from agentic_trading_lab.types import Decision, Side
from tests.conftest import market_from_closes


def test_paper_snapshot_submit_advance() -> None:
    data = market_from_closes("AAPL", [100.0, 110.0, 120.0])
    broker = PaperBroker(data, initial_cash=1_000.0, commission_rate=0.0, slippage_bps=0.0)

    snap = broker.snapshot()
    assert snap.timestamp == data.dates[0]
    assert snap.cash == 1_000.0
    assert broker.equity() == 1_000.0
    assert broker.done is False

    fill = broker.submit(
        Decision(symbol="AAPL", side=Side.BUY, size=10.0, reasoning="open long")
    )
    assert fill is not None
    assert fill.quantity == 10.0
    assert broker.cash == pytest.approx(0.0)
    assert broker.positions["AAPL"] == pytest.approx(10.0)

    moved = broker.advance()
    assert moved is True
    assert broker.index == 1
    assert broker.equity() == pytest.approx(1_100.0)

    broker.advance()
    assert broker.done is True
    assert broker.equity() == pytest.approx(1_200.0)
    assert broker.advance() is False


def test_paper_hold_does_not_fill() -> None:
    data = market_from_closes("AAPL", [50.0, 51.0])
    broker = PaperBroker(data, initial_cash=500.0)
    fill = broker.submit(Decision(symbol="AAPL", side=Side.HOLD, size=0.0, reasoning="wait"))
    assert fill is None
    assert broker.trades == []
    assert broker.cash == 500.0


def test_paper_step_helper_advances() -> None:
    data = market_from_closes("AAPL", [20.0, 21.0, 22.0])
    broker = PaperBroker(data, initial_cash=200.0, commission_rate=0.0, slippage_bps=0.0)
    fill, nxt = broker.step(
        Decision(symbol="AAPL", side=Side.BUY, size=5.0, reasoning="step")
    )
    assert fill is not None
    assert nxt.timestamp == data.dates[1]
    assert broker.index == 1


def test_paper_rejects_unknown_symbol() -> None:
    data = market_from_closes("AAPL", [10.0, 11.0])
    broker = PaperBroker(data, initial_cash=100.0)
    with pytest.raises(ValueError, match="Unknown symbol"):
        broker.submit(Decision(symbol="XYZ", side=Side.BUY, size=1.0, reasoning="bad"))


def test_paper_cannot_buy_more_than_cash() -> None:
    data = market_from_closes("AAPL", [100.0, 100.0])
    broker = PaperBroker(data, initial_cash=250.0, commission_rate=0.0, slippage_bps=0.0)
    fill = broker.submit(
        Decision(symbol="AAPL", side=Side.BUY, size=100.0, reasoning="too big")
    )
    assert fill is not None
    assert fill.quantity == pytest.approx(2.5)
    assert broker.cash == pytest.approx(0.0)
