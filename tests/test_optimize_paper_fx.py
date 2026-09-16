"""FX paper optimize / trade CLI tests — offline with mocked fetcher."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from agentic_trading_lab.data.synthetic import generate_gbm_ohlcv
from agentic_trading_lab.engine.account import load_account
from agentic_trading_lab.engine.live_paper import PAPER_BANNER
from agentic_trading_lab.optimize_paper_fx import FX_DISCLAIMER
from agentic_trading_lab.optimize_paper_fx import main as optimize_fx_main
from agentic_trading_lab.trade_paper_fx import main as trade_fx_main

FX_SYMBOLS = ["EURUSD=X", "GBPUSD=X", "USDJPY=X"]


def _fx_data(n_bars: int = 45, seed: int = 7):
    return generate_gbm_ohlcv(
        symbols=FX_SYMBOLS,
        n_bars=n_bars,
        seed=seed,
        start_prices={"EURUSD=X": 1.08, "GBPUSD=X": 1.27, "USDJPY=X": 150.0},
    )


def test_optimize_fx_cli_writes_fx_account(tmp_path: Path, capsys) -> None:
    data = _fx_data()
    account_path = tmp_path / "paper_account_fx.json"

    code = optimize_fx_main(
        [
            "--symbols",
            ",".join(FX_SYMBOLS),
            "--period",
            "6mo",
            "--cash",
            "100000",
            "--account",
            str(account_path),
            "--top",
            "5",
        ],
        fetcher=lambda *_a, **_k: data,
    )
    assert code == 0
    out = capsys.readouterr().out
    assert PAPER_BANNER in out
    assert "FX" in out or FX_DISCLAIMER.split(":")[0] in out
    assert account_path.exists()
    raw = json.loads(account_path.read_text())
    assert raw["book"] == "fx"
    assert raw["asset_class"] == "forex"
    assert raw["symbols"] == FX_SYMBOLS
    assert raw["strategy"]["kind"] in {"ma-crossover", "buy_and_hold"}
    assert raw["last_run"]["source"] == "optimize_paper_fx"
    assert raw["leaderboard"]
    assert raw["equity"] > 0


def test_trade_fx_cli_updates_account(tmp_path: Path, capsys) -> None:
    data = _fx_data(n_bars=40, seed=19)
    account_path = tmp_path / "paper_account_fx.json"

    code_opt = optimize_fx_main(
        ["--symbols", ",".join(FX_SYMBOLS), "--account", str(account_path), "--period", "3mo"],
        fetcher=lambda *_a, **_k: data,
    )
    assert code_opt == 0
    before = load_account(account_path)
    assert before.book == "fx" or before.asset_class == "forex" or before.strategy.fast

    code = trade_fx_main(
        ["--account", str(account_path), "--period", "3mo"],
        fetcher=lambda *_a, **_k: data,
    )
    assert code == 0
    out = capsys.readouterr().out
    assert PAPER_BANNER in out
    assert "NO REAL" in out
    after = load_account(account_path)
    assert after.last_run["source"] == "trade_paper_fx"
    assert after.book == "fx"
    assert after.asset_class == "forex"
    assert after.equity == pytest.approx(after.last_run["final_equity"])
    assert set(after.symbols) == set(FX_SYMBOLS)


def test_optimize_fx_fetch_error(capsys) -> None:
    from agentic_trading_lab.data.yahoo import YahooFinanceError

    def boom(*_a, **_k):
        raise YahooFinanceError("offline fx")

    code = optimize_fx_main(["--symbols", "EURUSD=X"], fetcher=boom)
    assert code == 1
    err = capsys.readouterr().err
    assert "offline fx" in err


def test_fx_defaults_separate_from_equity(tmp_path: Path) -> None:
    """Fresh FX load uses FX symbols; equity account path stays untouched."""
    fx_path = tmp_path / "paper_account_fx.json"
    eq_path = tmp_path / "paper_account.json"
    fx = load_account(
        fx_path,
        default_symbols=FX_SYMBOLS,
        book="fx",
        asset_class="forex",
    )
    eq = load_account(eq_path)
    assert fx.symbols == FX_SYMBOLS
    assert fx.book == "fx"
    assert fx.asset_class == "forex"
    assert eq.symbols == ["AAPL", "MSFT"]
    assert eq.book == "equity"
    assert not fx_path.exists()
    assert not eq_path.exists()
