"""Shared price-action primitives. All times are America/New_York (DST aware).

A "trading day" rolls at 17:00 ET; ``tm`` is minutes since that roll, so
Asia 20:00-24:00 = 180..420, London 02:00-05:00 = 540..720, 07:00 = 840,
08:30 = 930, 09:30 = 990, 10:00 = 1020, 16:00 = 1380.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np

ET = ZoneInfo("America/New_York")

ASIA = (180, 420)
LONDON = (540, 720)
NY = (840, 1020)
SESSION_CLOSE = 1380  # 16:00 ET


def tm_of(ts: datetime) -> int:
    t = ts.astimezone(ET)
    return (t.hour * 60 + t.minute - 17 * 60) % 1440


def trading_day(ts: datetime):
    return (ts.astimezone(ET) + timedelta(hours=7)).date()


class Series:
    """OHLC arrays. ``ts`` is each bar's OPEN time; ``end`` is when it completes."""

    def __init__(self, ts, o, h, l, c, minutes: int):
        self.ts = [t.astimezone(ET) for t in ts]
        self.o = np.asarray(o, float)
        self.h = np.asarray(h, float)
        self.l = np.asarray(l, float)
        self.c = np.asarray(c, float)
        self.minutes = minutes
        self.tm = np.array([tm_of(t) for t in self.ts])
        self.day = [trading_day(t) for t in self.ts]
        self.end = np.array([t.timestamp() + minutes * 60 for t in self.ts])
        self.start = np.array([t.timestamp() for t in self.ts])

    def __len__(self) -> int:
        return len(self.ts)


def resample(s: Series, key, minutes: int) -> Series:
    """Aggregate consecutive bars sharing ``key(i)``."""
    groups: list[list[int]] = []
    last = object()
    for i in range(len(s)):
        k = key(i)
        if k != last:
            groups.append([])
            last = k
        groups[-1].append(i)
    out = Series(
        [s.ts[g[0]] for g in groups],
        [s.o[g[0]] for g in groups],
        [s.h[g].max() for g in groups],
        [s.l[g].min() for g in groups],
        [s.c[g[-1]] for g in groups],
        minutes,
    )
    # a group is only known complete once its last source bar has closed
    out.end = np.array([s.end[g[-1]] for g in groups])
    return out


def _anchor(day) -> float:
    """Epoch of the 17:00 ET open of a trading day."""
    prev = day - timedelta(days=1)
    return datetime(prev.year, prev.month, prev.day, 17, tzinfo=ET).timestamp()


def to_4h(s: Series) -> Series:
    """4H bars anchored at 17:00 ET (17, 21, 01, 05, 09, 13).

    ``end`` is the scheduled bucket end, so a still-forming bar is never treated as closed.
    """
    out = resample(s, lambda i: (s.day[i], s.tm[i] // 240), 240)
    out.end = np.array([_anchor(d) + (t // 240 + 1) * 14400 for d, t in zip(out.day, out.tm)])
    return out


def to_daily(s: Series) -> Series:
    out = resample(s, lambda i: s.day[i], 1440)
    out.end = np.array([_anchor(d) + 86400 for d in out.day])
    return out


def atr(s: Series, n: int = 14) -> np.ndarray:
    prev = np.concatenate([[s.c[0]], s.c[:-1]]) if len(s) else s.c
    tr = np.maximum(s.h - s.l, np.maximum(abs(s.h - prev), abs(s.l - prev)))
    out = np.empty(len(s))
    acc = 0.0
    for i, v in enumerate(tr):
        acc = v if i == 0 else acc + (v - acc) / min(i + 1, n)
        out[i] = acc
    return out


def swings(s: Series, n: int) -> tuple[list[int], list[int]]:
    """Fractal pivots (highs, lows). Pivot j is only known at bar j + n."""
    highs, lows = [], []
    for j in range(n, len(s) - n):
        if s.h[j] > s.h[j - n : j].max() and s.h[j] >= s.h[j + 1 : j + n + 1].max():
            highs.append(j)
        if s.l[j] < s.l[j - n : j].min() and s.l[j] <= s.l[j + 1 : j + n + 1].min():
            lows.append(j)
    return highs, lows


def fvg(s: Series, i: int) -> tuple[int, float, float] | None:
    """3-candle fair value gap completed by bar i: (side, bottom, top)."""
    if i < 2:
        return None
    if s.l[i] > s.h[i - 2]:
        return 1, float(s.h[i - 2]), float(s.l[i])
    if s.h[i] < s.l[i - 2]:
        return -1, float(s.h[i]), float(s.l[i - 2])
    return None


def order_block(s: Series, i: int, side: int, back: int = 6) -> int | None:
    """Last opposite-colour candle before the move that ends at bar i."""
    for j in range(i - 1, max(-1, i - 1 - back), -1):
        if (s.c[j] - s.o[j]) * side < 0:
            return j
    return None


def inversion(s: Series, i: int, max_wait: int = 48) -> tuple[int, int, float, float] | None:
    """FVG at i later closed through -> (bar of close-through, new side, bottom, top)."""
    g = fvg(s, i)
    if not g:
        return None
    side, bot, top = g
    for k in range(i + 1, min(len(s), i + 1 + max_wait)):
        if (side == -1 and s.c[k] > top) or (side == 1 and s.c[k] < bot):
            return k, -side, bot, top
    return None


def sweeps(s: Series, i: int, level: float, side: int) -> bool:
    """Wick through ``level`` with a close back. side=+1: a low is swept (bullish)."""
    if side == 1:
        return bool(s.l[i] < level < s.c[i])
    return bool(s.h[i] > level > s.c[i])


def ote_level(low: float, high: float, side: int, ratio: float = 0.705) -> float:
    """Fib retracement entry. side=+1 buys the pullback of an up leg."""
    return high - ratio * (high - low) if side == 1 else low + ratio * (high - low)


def session_range(s: Series, idx: list[int], start: int, end: int) -> tuple[float, float, int] | None:
    """(high, low, last index) of the bars in ``idx`` with start <= tm < end."""
    sel = [i for i in idx if start <= s.tm[i] < end]
    if not sel:
        return None
    return float(s.h[sel].max()), float(s.l[sel].min()), sel[-1]


def structure_bias(s: Series, n: int = 2) -> np.ndarray:
    """+1/-1 after the latest close beyond a confirmed swing high/low, else 0."""
    highs, lows = swings(s, n)
    hi_at = {j + n: s.h[j] for j in highs}
    lo_at = {j + n: s.l[j] for j in lows}
    out = np.zeros(len(s), int)
    hi = lo = None
    state = 0
    for i in range(len(s)):
        if hi is not None and s.c[i] > hi:
            state = 1
        elif lo is not None and s.c[i] < lo:
            state = -1
        out[i] = state
        hi = hi_at.get(i, hi)
        lo = lo_at.get(i, lo)
    return out
