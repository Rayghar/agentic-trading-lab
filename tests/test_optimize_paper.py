"""Strategy search + trade_paper CLI tests — offline with mocked fetcher."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from agentic_trading_lab.data.synthetic import generate_gbm_ohlcv
from agentic_trading_lab.engine.account import load_account
from agentic_trading_lab.engine.live_paper import PAPER_BANNER, RiskLimits
from agentic_trading_lab.optimize_paper import (
    candidate_to_strategy,
    format_leaderboard,
    ma_grid,
    main as optimize_main,
    score_metrics,
    search_strategies,
)
from agentic_trading_lab.trade_paper import main as trade_main
from agentic_trading_lab.trade_paper import resolve_ma_params
from agentic_trading_lab.engine.account import StrategyParams


def test_ma_grid_fast_lt_slow() -> None:
    pairs = ma_grid((3, 5, 10), (5, 15, 20))
    assert (3, 5) in pairs
    assert (5, 15) in pairs
    assert (10, 5) not in pairs
    assert all(f < s for f, s in pairs)


def test_score_metrics_penalizes_drawdown() -> None:
    assert score_metrics({"total_return": 0.10, "max_drawdown": 0.04}) == pytest.approx(
        0.10 - 0.5 * 0.04
    )


def test_search_strategies_ranks_with_mock_data() -> None:
    data = generate_gbm_ohlcv(symbols=["AAPL", "MSFT"], n_bars=50, seed=11)
    results = search_strategies(
        data,
        ["AAPL", "MSFT"],
        initial_cash=100_000.0,
        limits=RiskLimits(max_position_pct=0.25),
        fast_values=(3, 5),
        slow_values=(10, 15),
    )
    labels = [r.label for r in results]
    assert any(l.startswith("ma(") for l in labels)
    assert "buy_and_hold(AAPL)" in labels
    assert "buy_and_hold(MSFT)" in labels
    # Sorted descending by score
    scores = [r.score for r in results]
    assert scores == sorted(scores, reverse=True)
    board = format_leaderboard(results, top=5)
    assert PAPER_BANNER in board
    assert "Chosen:" in board


def test_optimize_cli_writes_account(tmp_path: Path, monkeypatch, capsys) -> None:
    data = generate_gbm_ohlcv(symbols=["AAPL", "MSFT"], n_bars=45, seed=3)
    account_path = tmp_path / "paper_account.json"

    def fake_fetch(symbols, period="6mo", interval="1d"):
        return data

    code = optimize_main(
        [
            "--symbols",
            "AAPL,MSFT",
            "--period",
            "6mo",
            "--cash",
            "100000",
            "--account",
            str(account_path),
            "--top",
            "5",
        ],
        fetcher=fake_fetch,
    )
    assert code == 0
    out = capsys.readouterr().out
    assert PAPER_BANNER in out
    assert "leaderboard" in out.lower() or "Chosen:" in out
    assert account_path.exists()
    raw = json.loads(account_path.read_text())
    assert raw["strategy"]["kind"] in {"ma-crossover", "buy_and_hold"}
    assert raw["last_run"]["source"] == "optimize_paper"
    assert raw["leaderboard"]
    assert "equity" in raw


def test_candidate_to_strategy_ma_and_bh() -> None:
    from agentic_trading_lab.optimize_paper import CandidateResult

    ma = CandidateResult(
        label="ma(5/20)",
        kind="ma-crossover",
        fast=5,
        slow=20,
        symbol=None,
        total_return=0.1,
        max_drawdown=0.02,
        sharpe=1.0,
        trade_count=2,
        final_equity=110_000.0,
        score=0.09,
        metrics={},
    )
    s = candidate_to_strategy(ma)
    assert s.kind == "ma-crossover"
    assert s.fast == 5 and s.slow == 20

    bh = CandidateResult(
        label="buy_and_hold(AAPL)",
        kind="buy_and_hold",
        fast=None,
        slow=None,
        symbol="AAPL",
        total_return=0.2,
        max_drawdown=0.05,
        sharpe=1.2,
        trade_count=1,
        final_equity=120_000.0,
        score=0.175,
        metrics={},
    )
    s2 = candidate_to_strategy(bh)
    assert s2.kind == "buy_and_hold"
    assert s2.symbol == "AAPL"
    assert s2.fast == 5 and s2.slow == 20  # fallback windows stored


def test_resolve_ma_params_fallback() -> None:
    assert resolve_ma_params(StrategyParams(fast=8, slow=30)) == (8, 30)
    assert resolve_ma_params(StrategyParams(kind="buy_and_hold", symbol="AAPL")) == (5, 20)
    assert resolve_ma_params(StrategyParams(fast=20, slow=5)) == (5, 20)


def test_trade_paper_cli_updates_account(tmp_path: Path, capsys) -> None:
    data = generate_gbm_ohlcv(symbols=["AAPL", "MSFT"], n_bars=40, seed=9)
    account_path = tmp_path / "paper_account.json"

    # Seed account via optimize first
    code_opt = optimize_main(
        ["--symbols", "AAPL,MSFT", "--account", str(account_path), "--period", "3mo"],
        fetcher=lambda *_a, **_k: data,
    )
    assert code_opt == 0
    before = load_account(account_path)
    assert before.strategy.fast

    code = trade_main(
        ["--account", str(account_path), "--period", "3mo"],
        fetcher=lambda *_a, **_k: data,
    )
    assert code == 0
    out = capsys.readouterr().out
    assert PAPER_BANNER in out
    assert "NO REAL" in out
    after = load_account(account_path)
    assert after.last_run["source"] == "trade_paper"
    assert after.equity == pytest.approx(after.last_run["final_equity"])
    assert isinstance(after.positions, dict)


def test_optimize_cli_fetch_error(capsys) -> None:
    from agentic_trading_lab.data.yahoo import YahooFinanceError

    def boom(*_a, **_k):
        raise YahooFinanceError("offline")

    code = optimize_main(["--symbols", "AAPL"], fetcher=boom)
    assert code == 1
    err = capsys.readouterr().err
    assert "offline" in err
