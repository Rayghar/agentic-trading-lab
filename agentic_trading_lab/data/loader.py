"""CSV OHLCV loader."""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

from agentic_trading_lab.types import Bar, MarketData

SAMPLE_CSV = Path(__file__).resolve().parent / "sample_ohlcv.csv"

REQUIRED_COLUMNS = ("timestamp", "symbol", "open", "high", "low", "close", "volume")


def load_ohlcv_csv(path: str | Path) -> MarketData:
    """Load aligned OHLCV bars from a CSV file.

    Expected columns: timestamp,symbol,open,high,low,close,volume
    Rows may interleave symbols; they are grouped and aligned on timestamp.
    """

    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"OHLCV CSV not found: {path}")

    by_symbol: dict[str, dict[str, Bar]] = defaultdict(dict)
    dates: set[str] = set()

    with path.open(newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("CSV has no header")
        missing = [col for col in REQUIRED_COLUMNS if col not in reader.fieldnames]
        if missing:
            raise ValueError(f"CSV missing columns: {missing}")

        for row in reader:
            symbol = row["symbol"].strip()
            timestamp = row["timestamp"].strip()
            bar = Bar(
                timestamp=timestamp,
                symbol=symbol,
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=float(row["volume"]),
            )
            by_symbol[symbol][timestamp] = bar
            dates.add(timestamp)

    if not by_symbol:
        raise ValueError("CSV contained no rows")

    ordered_dates = sorted(dates)
    symbols = sorted(by_symbol)
    bars: dict[str, list[Bar]] = {}
    for symbol in symbols:
        series = []
        lookup = by_symbol[symbol]
        for timestamp in ordered_dates:
            if timestamp not in lookup:
                raise ValueError(
                    f"Symbol {symbol} missing bar for timestamp {timestamp}"
                )
            series.append(lookup[timestamp])
        bars[symbol] = series

    return MarketData(symbols=symbols, dates=ordered_dates, bars=bars)


def load_sample_ohlcv() -> MarketData:
    """Load the bundled sample daily bars."""

    return load_ohlcv_csv(SAMPLE_CSV)
