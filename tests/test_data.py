"""Market-data loader and synthetic GBM tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from agentic_trading_lab.data import generate_gbm_ohlcv, load_ohlcv_csv, load_sample_ohlcv
from agentic_trading_lab.data.loader import SAMPLE_CSV


def test_sample_csv_exists_and_has_60_plus_bars() -> None:
    assert SAMPLE_CSV.is_file()
    data = load_sample_ohlcv()
    assert len(data) >= 60
    assert set(data.symbols) >= {"AAPL", "MSFT"}
    assert data.dates == sorted(data.dates)
    first = data.at(0)["AAPL"]
    assert first.high >= first.low
    assert first.close > 0


def test_load_missing_csv_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_ohlcv_csv(tmp_path / "nope.csv")


def test_gbm_is_deterministic_and_aligned() -> None:
    a = generate_gbm_ohlcv(n_bars=25, seed=123)
    b = generate_gbm_ohlcv(n_bars=25, seed=123)
    assert a.dates == b.dates
    assert [bar.close for bar in a.bars["AAPL"]] == [bar.close for bar in b.bars["AAPL"]]
    assert len(a) == 25
    for i, ts in enumerate(a.dates):
        assert a.bars["AAPL"][i].timestamp == ts
        assert a.bars["MSFT"][i].timestamp == ts


def test_gbm_rejects_tiny_series() -> None:
    with pytest.raises(ValueError):
        generate_gbm_ohlcv(n_bars=1)
