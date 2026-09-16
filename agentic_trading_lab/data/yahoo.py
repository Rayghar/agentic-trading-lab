"""Yahoo Finance OHLCV fetcher (optional ``[live]`` extra).

Market data only. This module never places orders and never talks to a broker.

Accepts equities (``AAPL``) and Yahoo FX tickers (``EURUSD=X``, ``GBPUSD=X``,
``USDJPY=X``). FX fills elsewhere in this lab are still simulated on those
bars — not a real FX broker.
"""

from __future__ import annotations

import math
from typing import Iterable

from agentic_trading_lab.types import Bar, MarketData

YF_PERIODS = {"1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"}

# Yahoo forex pairs (rate quotes). Price ≈ FX rate; sizing stays share-like.
DEFAULT_FX_YAHOO_SYMBOLS = ("EURUSD=X", "GBPUSD=X", "USDJPY=X")


class YahooFinanceError(RuntimeError):
    """Raised when yfinance is missing or a download fails."""


def normalize_period(period: str | int) -> str:
    """Accept yfinance periods (``3mo``) or a day count (``90`` / ``90d``)."""

    if isinstance(period, int):
        if period <= 0:
            raise YahooFinanceError("period day count must be positive")
        return f"{period}d"
    text = str(period).strip()
    if not text:
        raise YahooFinanceError("period must be non-empty")
    if text.isdigit():
        if int(text) <= 0:
            raise YahooFinanceError("period day count must be positive")
        return f"{text}d"
    return text


def normalize_yahoo_symbol(symbol: str) -> str:
    """Normalize a Yahoo ticker (equities or FX like ``EURUSD=X``).

    Uppercases and strips whitespace; preserves Yahoo FX ``=X`` suffixes.
    """

    text = str(symbol).strip().upper()
    if not text:
        raise YahooFinanceError("symbol must be non-empty")
    return text


def _import_yfinance():
    try:
        import yfinance as yf  # type: ignore
    except ImportError as exc:
        raise YahooFinanceError(
            "yfinance is not installed. Install the live extra: "
            'pip install -e ".[live]"'
        ) from exc
    return yf


def _stamp(ts: object) -> str:
    """Normalize a yfinance index value to an ISO date or datetime string."""

    if hasattr(ts, "strftime"):
        hour = getattr(ts, "hour", 0) or 0
        minute = getattr(ts, "minute", 0) or 0
        second = getattr(ts, "second", 0) or 0
        if hour == 0 and minute == 0 and second == 0:
            return ts.strftime("%Y-%m-%d")  # type: ignore[union-attr]
        return ts.strftime("%Y-%m-%dT%H:%M:%S")  # type: ignore[union-attr]
    text = str(ts).strip()
    if " " in text:
        return text[:19].replace(" ", "T")
    return text[:10]


def _finite(value: object) -> float | None:
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def _row_bar(timestamp: str, symbol: str, row: object) -> Bar | None:
    getter = row.get if hasattr(row, "get") else None

    def field(*names: str) -> float | None:
        if getter is not None:
            for name in names:
                if name in row:  # type: ignore[operator]
                    parsed = _finite(row[name])  # type: ignore[index]
                    if parsed is not None:
                        return parsed
            lower = {str(key).lower(): key for key in row.keys()}  # type: ignore[union-attr]
            for name in names:
                key = lower.get(name.lower())
                if key is not None:
                    parsed = _finite(row[key])  # type: ignore[index]
                    if parsed is not None:
                        return parsed
            return None
        for name in names:
            parsed = _finite(getattr(row, name, None))
            if parsed is not None:
                return parsed
        return None

    open_px = field("Open", "open")
    high = field("High", "high")
    low = field("Low", "low")
    close = field("Close", "Adj Close", "close", "adj close")
    volume = field("Volume", "volume")
    if None in (open_px, high, low, close):
        return None
    return Bar(
        timestamp=timestamp,
        symbol=symbol,
        open=float(open_px),
        high=float(high),
        low=float(low),
        close=float(close),
        volume=float(volume or 0.0),
    )


def market_data_from_symbol_bars(bars: dict[str, list[Bar]]) -> MarketData:
    """Align multi-symbol bars on the intersection of timestamps (last write wins)."""

    if not bars:
        raise YahooFinanceError("No symbols provided")

    cleaned: dict[str, dict[str, Bar]] = {}
    for symbol, series in bars.items():
        lookup: dict[str, Bar] = {}
        for bar in series:
            lookup[bar.timestamp] = bar
        if not lookup:
            raise YahooFinanceError(f"No usable bars for {symbol}")
        cleaned[symbol] = lookup

    common = set.intersection(*(set(lookup) for lookup in cleaned.values()))
    if not common:
        raise YahooFinanceError("No overlapping timestamps across symbols")

    ordered = sorted(common)
    symbols = list(bars.keys())
    aligned = {symbol: [cleaned[symbol][ts] for ts in ordered] for symbol in symbols}
    return MarketData(symbols=symbols, dates=ordered, bars=aligned)


def _history_to_bars(hist: object, symbol: str) -> list[Bar]:
    if hist is None or getattr(hist, "empty", False):
        return []
    series: list[Bar] = []
    iterator: Iterable = hist.iterrows() if hasattr(hist, "iterrows") else []
    for ts, row in iterator:
        bar = _row_bar(_stamp(ts), symbol, row)
        if bar is not None:
            series.append(bar)
    return series


def fetch_yahoo_ohlcv(
    symbols: list[str] | str,
    period: str | int = "3mo",
    interval: str = "1d",
) -> MarketData:
    """Fetch aligned OHLCV bars from Yahoo Finance via yfinance.

    ``symbols`` may be equities or Yahoo FX tickers (e.g. ``EURUSD=X``).
    Raises :class:`YahooFinanceError` if yfinance is missing, the network fails,
    or a requested symbol has no usable data. Never places orders.
    """

    if isinstance(symbols, str):
        symbols = [normalize_yahoo_symbol(part) for part in symbols.split(",") if part.strip()]
    else:
        symbols = [normalize_yahoo_symbol(part) for part in symbols if str(part).strip()]
    if not symbols:
        raise YahooFinanceError("At least one symbol is required")

    period_s = normalize_period(period)
    yf = _import_yfinance()
    by_symbol: dict[str, list[Bar]] = {}
    errors: list[str] = []

    for symbol in symbols:
        try:
            hist = yf.Ticker(symbol).history(
                period=period_s,
                interval=interval,
                auto_adjust=True,
            )
        except YahooFinanceError:
            raise
        except Exception as exc:  # network, HTTP, parse failures
            errors.append(f"{symbol}: {exc}")
            continue
        series = _history_to_bars(hist, symbol)
        if not series:
            errors.append(f"{symbol}: no OHLCV rows for period={period_s} interval={interval}")
            continue
        by_symbol[symbol] = series

    if len(by_symbol) != len(symbols):
        missing = [s for s in symbols if s not in by_symbol]
        detail = "; ".join(errors) if errors else "unknown error"
        raise YahooFinanceError(
            f"Yahoo Finance download failed for {', '.join(missing)}: {detail}"
        )

    return market_data_from_symbol_bars(by_symbol)
