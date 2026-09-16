"""Yahoo fetcher tests — no network; download/import are mocked."""

from __future__ import annotations

import pytest

from agentic_trading_lab.data.yahoo import (
    DEFAULT_FX_YAHOO_SYMBOLS,
    YahooFinanceError,
    fetch_yahoo_ohlcv,
    market_data_from_symbol_bars,
    normalize_period,
    normalize_yahoo_symbol,
)
from tests.conftest import bars_from_closes


def test_normalize_period_days_and_named() -> None:
    assert normalize_period("3mo") == "3mo"
    assert normalize_period(90) == "90d"
    assert normalize_period("60") == "60d"
    assert normalize_period("60d") == "60d"
    with pytest.raises(YahooFinanceError):
        normalize_period(0)
    with pytest.raises(YahooFinanceError):
        normalize_period("")


def test_align_intersection_and_order() -> None:
    aapl = bars_from_closes("AAPL", [10.0, 11.0, 12.0], start="2024-01-02")
    msft = bars_from_closes("MSFT", [20.0, 21.0], start="2024-01-03")
    data = market_data_from_symbol_bars({"AAPL": aapl, "MSFT": msft})
    assert data.symbols == ["AAPL", "MSFT"]
    assert len(data) == 2
    assert data.dates[0] == "2024-01-03"
    assert data.bars["AAPL"][0].close == 11.0
    assert data.bars["MSFT"][0].close == 20.0


def test_align_rejects_empty_and_no_overlap() -> None:
    with pytest.raises(YahooFinanceError, match="No symbols"):
        market_data_from_symbol_bars({})
    aapl = bars_from_closes("AAPL", [10.0], start="2024-01-02")
    msft = bars_from_closes("MSFT", [20.0], start="2024-06-01")
    with pytest.raises(YahooFinanceError, match="overlapping"):
        market_data_from_symbol_bars({"AAPL": aapl, "MSFT": msft})


def test_fetch_missing_yfinance(monkeypatch) -> None:
    def boom():
        raise YahooFinanceError("yfinance is not installed")

    monkeypatch.setattr("agentic_trading_lab.data.yahoo._import_yfinance", boom)
    with pytest.raises(YahooFinanceError, match="yfinance"):
        fetch_yahoo_ohlcv(["AAPL"])


def test_fetch_network_failure(monkeypatch) -> None:
    class FakeTicker:
        def __init__(self, symbol: str) -> None:
            self.symbol = symbol

        def history(self, **_kwargs):
            raise ConnectionError("network down")

    class FakeYF:
        Ticker = FakeTicker

    monkeypatch.setattr(
        "agentic_trading_lab.data.yahoo._import_yfinance", lambda: FakeYF
    )
    with pytest.raises(YahooFinanceError, match="download failed"):
        fetch_yahoo_ohlcv(["AAPL"])


def test_fetch_empty_history(monkeypatch) -> None:
    class Empty:
        empty = True

        def iterrows(self):
            return iter(())

    class FakeTicker:
        def __init__(self, symbol: str) -> None:
            pass

        def history(self, **_kwargs):
            return Empty()

    class FakeYF:
        Ticker = FakeTicker

    monkeypatch.setattr(
        "agentic_trading_lab.data.yahoo._import_yfinance", lambda: FakeYF
    )
    with pytest.raises(YahooFinanceError, match="no OHLCV"):
        fetch_yahoo_ohlcv("AAPL")


def test_fetch_builds_market_data_from_fake_frame(monkeypatch) -> None:
    class FakeHist:
        empty = False

        def __init__(self, rows: list[tuple[str, dict]]) -> None:
            self._rows = rows

        def iterrows(self):
            return iter(self._rows)

    rows = [
        ("2024-01-02", {"Open": 10, "High": 11, "Low": 9, "Close": 10.5, "Volume": 100}),
        ("2024-01-03", {"Open": 10.5, "High": 12, "Low": 10, "Close": 11.5, "Volume": 110}),
        ("2024-01-04", {"Open": None, "High": 12, "Low": 10, "Close": None, "Volume": 0}),
    ]

    class FakeTicker:
        def __init__(self, symbol: str) -> None:
            self.symbol = symbol

        def history(self, **_kwargs):
            return FakeHist(rows)

    class FakeYF:
        Ticker = FakeTicker

    monkeypatch.setattr(
        "agentic_trading_lab.data.yahoo._import_yfinance", lambda: FakeYF
    )
    data = fetch_yahoo_ohlcv(["AAA", "BBB"], period="5d")
    assert data.symbols == ["AAA", "BBB"]
    assert len(data) == 2  # NaN row dropped
    assert data.bars["AAA"][0].close == 10.5
    assert data.bars["BBB"][1].close == 11.5


def test_fetch_rejects_blank_symbols() -> None:
    with pytest.raises(YahooFinanceError, match="At least one"):
        fetch_yahoo_ohlcv("  ,  ")


def test_normalize_yahoo_symbol_fx_suffix() -> None:
    assert normalize_yahoo_symbol("eurusd=x") == "EURUSD=X"
    assert normalize_yahoo_symbol(" GBPUSD=X ") == "GBPUSD=X"
    assert "EURUSD=X" in DEFAULT_FX_YAHOO_SYMBOLS
    with pytest.raises(YahooFinanceError):
        normalize_yahoo_symbol("  ")


def test_fetch_accepts_fx_style_symbols(monkeypatch) -> None:
    class FakeHist:
        empty = False

        def __init__(self, rows):
            self._rows = rows

        def iterrows(self):
            return iter(self._rows)

    rows = [
        ("2024-01-02", {"Open": 1.08, "High": 1.09, "Low": 1.07, "Close": 1.085, "Volume": 0}),
        ("2024-01-03", {"Open": 1.085, "High": 1.09, "Low": 1.08, "Close": 1.088, "Volume": 0}),
    ]

    class FakeTicker:
        def __init__(self, symbol: str) -> None:
            self.symbol = symbol

        def history(self, **_kwargs):
            return FakeHist(rows)

    class FakeYF:
        Ticker = FakeTicker

    monkeypatch.setattr(
        "agentic_trading_lab.data.yahoo._import_yfinance", lambda: FakeYF
    )
    data = fetch_yahoo_ohlcv(["EURUSD=X", "GBPUSD=X"], period="5d")
    assert data.symbols == ["EURUSD=X", "GBPUSD=X"]
    assert len(data) == 2
    assert data.bars["EURUSD=X"][0].close == pytest.approx(1.085)

