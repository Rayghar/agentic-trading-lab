"""Yahoo bar loading (market data only), with a small on-disk cache."""

from __future__ import annotations

import csv
import math
from datetime import datetime
from pathlib import Path

import numpy as np

from agentic_trading_lab.engine.orb import fetch_intraday
from agentic_trading_lab.lab.primitives import ET, Series

CACHE = Path(__file__).resolve().parents[2] / "data" / "lab_cache"
PERIODS = {"5m": ("60d", 5), "15m": ("60d", 15), "1h": ("730d", 60)}


def clean(rows: list[tuple]) -> list[tuple]:
    """Drop impossible bars and extreme bad-tick spikes (range > 25x median)."""
    ok = [r for r in rows if min(r[1:]) > 0 and r[2] >= max(r[1], r[4]) - 1e-9 and r[3] <= min(r[1], r[4]) + 1e-9]
    if not ok:
        return ok
    med = float(np.median([r[2] - r[3] for r in ok])) or math.inf
    return [r for r in ok if (r[2] - r[3]) <= 25 * med]


def load(symbol: str, interval: str, *, refresh: bool = False) -> Series:
    period, minutes = PERIODS[interval]
    path = CACHE / f"{symbol.replace('=', '_')}_{interval}.csv"
    if refresh or not path.exists():
        bars = fetch_intraday(symbol, period=period, interval=interval)
        if not bars:
            raise RuntimeError(f"no Yahoo data for {symbol} {interval}")
        CACHE.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="") as fh:
            csv.writer(fh).writerows((b.ts.isoformat(), b.open, b.high, b.low, b.close) for b in bars)
    with path.open() as fh:
        rows = [(datetime.fromisoformat(r[0]).astimezone(ET), *map(float, r[1:])) for r in csv.reader(fh)]
    now = datetime.now(ET).timestamp()
    rows = [r for r in clean(rows) if r[0].timestamp() + minutes * 60 <= now]  # completed bars only
    return Series(*zip(*rows), minutes=minutes)
