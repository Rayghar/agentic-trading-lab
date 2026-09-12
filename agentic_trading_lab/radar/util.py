"""Shared timestamp helpers for the Radar pipeline."""

from __future__ import annotations

from datetime import datetime, timedelta


def parse_ts(timestamp: str) -> datetime:
    """Parse ISO-8601 timestamps. Date-only values are treated as end-of-day.

    End-of-day handling lets daily OHLCV bars line up with intra-day radar
    alerts (a ``2024-02-01`` snapshot includes a 14:00 burst that day).
    """

    raw = timestamp.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    dt = datetime.fromisoformat(raw)
    if len(timestamp.strip()) <= 10:
        dt = dt.replace(hour=23, minute=59, second=59)
    return dt


def within_window(left: str, right: str, window_minutes: int) -> bool:
    delta = abs(parse_ts(right) - parse_ts(left))
    return delta <= timedelta(minutes=window_minutes)
