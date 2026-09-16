"""Persistent paper account load/save tests (offline)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from agentic_trading_lab.engine.account import (
    PaperAccount,
    StrategyParams,
    apply_session_result,
    load_account,
    new_account,
    save_account,
    trade_record_from_fill,
)
from agentic_trading_lab.types import Side, Trade


def test_new_account_defaults() -> None:
    acct = new_account()
    assert acct.cash == 100_000.0
    assert acct.equity == 100_000.0
    assert acct.positions == {}
    assert acct.symbols == ["AAPL", "MSFT"]
    assert acct.strategy.fast == 5
    assert acct.strategy.slow == 20
    assert acct.created_at
    assert acct.banner.startswith("PAPER ONLY")


def test_save_and_load_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "paper_account.json"
    acct = new_account(cash=50_000.0, symbols=["AAPL"])
    acct.strategy = StrategyParams(kind="ma-crossover", fast=8, slow=30, score=0.12)
    acct.positions = {"AAPL": 10.0}
    acct.equity = 52_000.0
    saved = save_account(acct, path)
    assert saved == path
    assert path.exists()

    loaded = load_account(path)
    assert loaded.cash == 50_000.0
    assert loaded.equity == 52_000.0
    assert loaded.positions == {"AAPL": 10.0}
    assert loaded.symbols == ["AAPL"]
    assert loaded.strategy.fast == 8
    assert loaded.strategy.slow == 30
    assert loaded.strategy.score == pytest.approx(0.12)
    assert loaded.schema_version == 1


def test_load_missing_returns_fresh(tmp_path: Path) -> None:
    path = tmp_path / "missing.json"
    acct = load_account(path)
    assert acct.equity == 100_000.0
    assert not path.exists()


def test_apply_session_result_updates_mark(tmp_path: Path) -> None:
    acct = new_account()
    trade = Trade(
        timestamp="2026-01-02",
        symbol="AAPL",
        side=Side.BUY,
        quantity=1.0,
        price=100.0,
        commission=0.1,
        slippage=0.0,
    )
    updated = apply_session_result(
        acct,
        final_equity=101_000.0,
        cash=50_000.0,
        positions={"AAPL": 100.0},
        trades=[trade],
        metrics={"total_return": 0.01, "max_drawdown": 0.02},
        strategy=StrategyParams(fast=3, slow=15, score=0.0),
        source="trade_paper",
        period="3mo",
    )
    assert updated.equity == 101_000.0
    assert updated.cash == 50_000.0
    assert updated.positions["AAPL"] == 100.0
    assert updated.trades[0]["symbol"] == "AAPL"
    assert updated.last_run["source"] == "trade_paper"
    assert updated.strategy.fast == 3
    path = save_account(updated, tmp_path / "acct.json")
    raw = json.loads(path.read_text())
    assert raw["equity"] == 101_000.0
    assert "PAPER ONLY" in raw["banner"]


def test_trade_record_from_fill() -> None:
    trade = Trade(
        timestamp="2026-01-02",
        symbol="MSFT",
        side=Side.SELL,
        quantity=2.0,
        price=400.0,
        commission=1.0,
        slippage=0.5,
    )
    rec = trade_record_from_fill(trade)
    assert rec["side"] == "sell"
    assert rec["quantity"] == 2.0


def test_from_dict_tolerates_partial() -> None:
    acct = PaperAccount.from_dict({"cash": 1.0, "equity": 1.0})
    assert acct.cash == 1.0
    assert isinstance(acct.strategy, StrategyParams)


def test_fx_account_defaults_and_roundtrip(tmp_path: Path) -> None:
    from agentic_trading_lab.engine.account import (
        DEFAULT_FX_SYMBOLS,
        default_fx_account_path,
        new_account,
        save_account,
        load_account,
    )

    assert "EURUSD=X" in DEFAULT_FX_SYMBOLS
    assert default_fx_account_path().name == "paper_account_fx.json"
    acct = new_account(book="fx", asset_class="forex")
    assert acct.symbols == list(DEFAULT_FX_SYMBOLS)
    assert acct.book == "fx"
    assert acct.asset_class == "forex"
    assert acct.cash == 100_000.0
    path = tmp_path / "paper_account_fx.json"
    save_account(acct, path)
    loaded = load_account(path)
    assert loaded.book == "fx"
    assert loaded.asset_class == "forex"
    assert loaded.symbols[0] == "EURUSD=X"

