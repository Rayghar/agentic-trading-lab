"""Agent decision tests — deterministic, offline."""

from __future__ import annotations

import pytest

from agentic_trading_lab.agents.ma_crossover import MovingAverageCrossoverAgent
from agentic_trading_lab.agents.mock_llm import MockLLMAgent
from agentic_trading_lab.types import Decision, Side
from tests.conftest import snapshot_from_closes


def test_ma_holds_until_slow_window_filled() -> None:
    agent = MovingAverageCrossoverAgent(symbol="AAPL", fast=3, slow=5)
    snap = snapshot_from_closes([10, 11, 12, 13])
    decision = agent.decide(snap)
    assert decision.side is Side.HOLD
    assert decision.size == 0
    assert "Not enough history" in decision.reasoning


def test_ma_buy_on_bullish_crossover() -> None:
    agent = MovingAverageCrossoverAgent(symbol="AAPL", fast=2, slow=4)
    # Constructed so SMA(2) crosses above SMA(4) on the last bar.
    closes = [10, 10, 10, 8, 8, 14]
    snap = snapshot_from_closes(closes, cash=10_000.0)
    decision = agent.decide(snap)
    assert decision.side is Side.BUY
    assert decision.size > 0
    assert "Bullish crossover" in decision.reasoning
    assert decision.symbol == "AAPL"


def test_ma_sell_on_bearish_crossover() -> None:
    agent = MovingAverageCrossoverAgent(symbol="AAPL", fast=2, slow=4)
    closes = [8, 8, 8, 12, 12, 6]
    snap = snapshot_from_closes(closes, cash=0.0, positions={"AAPL": 10.0})
    decision = agent.decide(snap)
    assert decision.side is Side.SELL
    assert decision.size == 10.0
    assert "Bearish crossover" in decision.reasoning


def test_ma_hold_when_no_cross_and_in_position() -> None:
    agent = MovingAverageCrossoverAgent(symbol="AAPL", fast=2, slow=4)
    closes = [10, 11, 12, 13, 14, 15, 16]
    snap = snapshot_from_closes(closes, positions={"AAPL": 4.0})
    decision = agent.decide(snap)
    assert decision.side is Side.HOLD
    assert decision.size == 0


def test_ma_rejects_invalid_windows() -> None:
    with pytest.raises(ValueError):
        MovingAverageCrossoverAgent(fast=10, slow=5)


def test_mock_llm_holds_without_lookback() -> None:
    agent = MockLLMAgent(symbol="AAPL", lookback=5, seed=1)
    snap = snapshot_from_closes([100, 101])
    decision = agent.decide(snap)
    assert decision.side is Side.HOLD
    assert "Insufficient" in decision.reasoning


def test_mock_llm_buys_on_positive_momentum() -> None:
    agent = MockLLMAgent(symbol="AAPL", lookback=5, momentum_threshold=0.01, seed=1)
    closes = [100, 102, 104, 106, 110]
    snap = snapshot_from_closes(closes, cash=50_000.0)
    decision = agent.decide(snap)
    assert decision.side is Side.BUY
    assert decision.size > 0
    assert "MOCK-LLM" in decision.reasoning
    assert 0 < decision.confidence <= 1


def test_mock_llm_sells_on_negative_momentum() -> None:
    agent = MockLLMAgent(symbol="AAPL", lookback=5, momentum_threshold=0.01, seed=1)
    closes = [110, 108, 106, 104, 100]
    snap = snapshot_from_closes(closes, cash=0.0, positions={"AAPL": 3.0})
    decision = agent.decide(snap)
    assert decision.side is Side.SELL
    assert decision.size == 3.0


def test_mock_llm_is_deterministic_with_same_seed() -> None:
    closes = [100, 101, 103, 106, 110]
    snap = snapshot_from_closes(closes)
    a = MockLLMAgent(seed=99).decide(snap)
    b = MockLLMAgent(seed=99).decide(snap)
    assert a == b
    assert isinstance(a, Decision)


def test_decision_rejects_negative_size() -> None:
    with pytest.raises(ValueError):
        Decision(symbol="AAPL", side=Side.BUY, size=-1, reasoning="bad")


def test_hold_decision_forces_zero_size() -> None:
    d = Decision(symbol="AAPL", side=Side.HOLD, size=5, reasoning="noop")
    assert d.size == 0.0
