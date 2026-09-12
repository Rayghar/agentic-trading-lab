"""Metrics unit tests with hand-computed fixtures."""

from __future__ import annotations

from agentic_trading_lab.engine.metrics import compute_metrics, max_drawdown, sharpe_ratio
from agentic_trading_lab.types import Side, Trade


def test_max_drawdown_peak_to_trough() -> None:
    # 100 → 150 → 75 is a 50% drawdown from the peak.
    assert max_drawdown([100.0, 150.0, 75.0]) == 0.5
    assert max_drawdown([100.0, 110.0, 120.0]) == 0.0
    assert max_drawdown([]) == 0.0


def test_sharpe_zero_on_flat_or_short_series() -> None:
    assert sharpe_ratio([]) == 0.0
    assert sharpe_ratio([0.01]) == 0.0
    assert sharpe_ratio([0.0, 0.0, 0.0]) == 0.0


def test_sharpe_positive_for_steady_gains() -> None:
    returns = [0.01, 0.02, 0.015, 0.012, 0.018, 0.011, 0.014]
    assert sharpe_ratio(returns) > 0


def test_compute_metrics_total_return_and_trade_count() -> None:
    curve = [("2024-01-02", 100.0), ("2024-01-03", 110.0), ("2024-01-04", 105.0)]
    trades = [
        Trade(
            timestamp="2024-01-02",
            symbol="AAPL",
            side=Side.BUY,
            quantity=1,
            price=100,
            commission=0,
            slippage=0,
        )
    ]
    metrics = compute_metrics(curve, trades, initial_cash=100.0)
    assert metrics["total_return"] == 0.05
    assert metrics["final_equity"] == 105.0
    assert metrics["trade_count"] == 1
    assert metrics["n_bars"] == 3
    assert metrics["max_drawdown"] == (110.0 - 105.0) / 110.0
    assert "sharpe" in metrics
    assert "volatility" in metrics
