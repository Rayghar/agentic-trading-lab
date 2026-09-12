"""Demo smoke test — must run fully offline."""

from __future__ import annotations

from agentic_trading_lab.demo import run_demo
from agentic_trading_lab.engine import run_backtest
from agentic_trading_lab.agents import MovingAverageCrossoverAgent, MockLLMAgent
from agentic_trading_lab.data import load_sample_ohlcv


def test_demo_main_prints_and_succeeds(capsys) -> None:
    code = run_demo()
    assert code == 0
    out = capsys.readouterr().out
    assert "Agentic Trading Lab" in out
    assert "total return" in out
    assert "Buy-and-hold" in out
    assert "Trades:" in out


def test_sample_backtest_with_both_agents() -> None:
    data = load_sample_ohlcv()
    ma = run_backtest(MovingAverageCrossoverAgent(symbol="AAPL"), data)
    llm = run_backtest(MockLLMAgent(symbol="AAPL", seed=3), data)
    assert ma.metrics["n_bars"] == len(data)
    assert llm.metrics["n_bars"] == len(data)
    assert ma.metrics["trade_count"] >= 0
    assert "total_return" in ma.buy_and_hold_metrics
