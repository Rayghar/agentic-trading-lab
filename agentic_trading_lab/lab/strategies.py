"""Mechanical versions of the video strategies (Motion King "MK", AtifHussainOG "A").

Each ``rule`` records how discretionary wording was turned into code. Every
strategy returns limit orders built only from bars closed at signal time.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Callable

import numpy as np

from agentic_trading_lab.lab import primitives as P
from agentic_trading_lab.lab.sim import Order

ALL = ("EURUSD", "GBPUSD", "GOLD", "NQ", "ES")
INDICES = ("NQ", "ES")


class Ctx:
    """Bars for one instrument plus cached higher-timeframe context."""

    def __init__(self, s: P.Series, htf: P.Series, inst: str):
        """``s``: entry bars. ``htf``: 1h history used to build 4H and daily bars."""
        self.s, self.inst = s, inst
        self.h4, self.d1 = P.to_4h(htf), P.to_daily(htf)
        self.d1_bias = P.structure_bias(self.d1)
        self.d1_days = self.d1.day
        self.atr = P.atr(s)
        self._sw: dict = {}
        self.days: dict = {}
        for i, d in enumerate(s.day):
            self.days.setdefault(d, []).append(i)
        self.close_idx = {}
        for d, idx in self.days.items():
            inside = [i for i in idx if s.tm[i] < P.SESSION_CLOSE]
            self.close_idx[d] = inside[-1] if inside else idx[-1]
        self.day_pos = {d: k for k, d in enumerate(self.d1_days)}
        self.week_end = {}
        for d in self.days:
            self.week_end[d.isocalendar()[:2]] = self.close_idx[d]

    # ---- context -----------------------------------------------------------
    def bias(self, i: int) -> int:
        """Daily structure bias from completed days only."""
        k = self.day_pos.get(self.s.day[i])
        return int(self.d1_bias[k - 1]) if k else 0

    def prev_day(self, i: int):
        k = self.day_pos.get(self.s.day[i])
        return (float(self.d1.h[k - 1]), float(self.d1.l[k - 1])) if k else None

    def swing(self, n: int):
        if n not in self._sw:
            self._sw[n] = P.swings(self.s, n)
        return self._sw[n]

    def last_swing(self, i: int, n: int, kind: str) -> float | None:
        """Latest swing high ('h') / low ('l') confirmed by the close of bar i-1."""
        arr = np.asarray(self.swing(n)[0 if kind == "h" else 1])
        k = int(np.searchsorted(arr, i - 1 - n, side="right")) - 1
        if k < 0:
            return None
        return float((self.s.h if kind == "h" else self.s.l)[arr[k]])

    def window_end(self, i: int, tm: int) -> int:
        """Last bar of i's trading day that opens before ``tm``."""
        j = i
        for k in self.days[self.s.day[i]]:
            if k >= i and self.s.tm[k] < tm:
                j = k
        return j

    def swing_exit(self, i: int, bars: int = 120) -> int:
        """Up to ``bars`` entry bars, never past the last close of that week."""
        week = self.week_end[self.s.day[i].isocalendar()[:2]]
        return min(i + bars, week if week > i else i + bars, len(self.s) - 1)


def fvg_order(ctx: Ctx, j: int, side: int, p: dict, extreme: float, expiry: int, exit_by: int,
              *, liq: float | None = None, start: int = 0) -> Order | None:
    """Build an order from the FVG completed at bar j. ``extreme`` = sweep/swing stop."""
    s = ctx.s
    g = P.fvg(s, j)
    if not g:
        return None
    _, bot, top = g
    kind = p.get("entry", "edge")
    if kind == "edge":
        entry = top if side == 1 else bot
    elif kind == "mid":
        entry = (top + bot) / 2
    elif kind == "ob":
        k = P.order_block(s, j, side)
        if k is None:
            return None
        entry = float(max(s.o[k], s.c[k]) if side == 1 else min(s.o[k], s.c[k]))
    else:  # fib retracement of the leg from the extreme to the latest point
        other = float(s.h[max(0, j - 3): j + 1].max() if side == 1 else s.l[max(0, j - 3): j + 1].min())
        lo, hi = (extreme, other) if side == 1 else (other, extreme)
        entry = P.ote_level(lo, hi, side, p.get("ratio", 0.705))
    stop_kind = p.get("stop", "sweep")
    if stop_kind == "fvg":
        stop = float(s.l[j - 2] if side == 1 else s.h[j - 2])
    elif stop_kind == "ob":
        k = P.order_block(s, j, side)
        if k is None:
            return None
        stop = float(s.l[k] if side == 1 else s.h[k])
    else:
        stop = float(extreme)
    return _order(j, side, entry, stop, p.get("r", 2), expiry, exit_by, liq, start)


def _order(j, side, entry, stop, r, expiry, exit_by, liq=None, start=0) -> Order | None:
    risk = (entry - stop) * side
    if risk <= 0:
        return None
    if r == "liq":
        if liq is None or (liq - entry) * side < risk:
            return None
        target = entry + side * min((liq - entry) * side, 3 * risk)
    else:
        target = entry + side * r * risk
    return Order(j, side, float(entry), float(stop), float(target), expiry, exit_by, start)


def first_fvg(ctx: Ctx, a: int, b: int, side: int | None = None) -> tuple[int, int] | None:
    for j in range(max(a, 2), min(b + 1, len(ctx.s))):
        g = P.fvg(ctx.s, j)
        if g and (side is None or g[0] == side):
            return j, g[0]
    return None


def after_sweep(ctx: Ctx, k: int, side: int, wait: int = 12) -> tuple[int, float] | None:
    """First FVG toward ``side`` after a sweep at bar k; void if the extreme breaks."""
    s = ctx.s
    ext = float(min(s.l[k - 1], s.l[k]) if side == 1 else max(s.h[k - 1], s.h[k]))
    for j in range(k + 1, min(k + 1 + wait, len(s))):
        if (side == 1 and s.l[j] < ext) or (side == -1 and s.h[j] > ext):
            return None
        g = P.fvg(s, j)
        if g and g[0] == side:
            return j, ext
    return None


def day_sweeps(ctx: Ctx, idx, window, high, low, sides=(1, -1)):
    """First sweep per side of the given levels inside the tm window."""
    done = set()
    for k in idx:
        if k < 2 or not (window[0] <= ctx.s.tm[k] < window[1]):
            continue
        for side, level in ((1, low), (-1, high)):
            if side in sides and side not in done and level is not None and P.sweeps(ctx.s, k, level, side):
                done.add(side)
                yield k, side


# ---- session models ---------------------------------------------------------
def sweep_fvg_bias(ctx: Ctx, p: dict, use_bias: bool = True, window=(540, 1080)):
    """Sweep of the latest swing (or previous-day level) then the first FVG."""
    s, out = ctx.s, []
    for k in range(20, len(s)):
        if use_bias and not (window[0] <= s.tm[k] < window[1]):
            continue
        for side in (1, -1):
            if use_bias and ctx.bias(k) != side:
                continue
            kind = "l" if side == 1 else "h"
            levels = [ctx.last_swing(k, p["n"], kind)]
            pd = ctx.prev_day(k)
            if pd:
                levels.append(pd[1] if side == 1 else pd[0])
            if not any(v is not None and P.sweeps(s, k, v, side) for v in levels):
                continue
            hit = after_sweep(ctx, k, side)
            if hit:
                j, ext = hit
                o = fvg_order(ctx, j, side, p, ext, j + 16, ctx.close_idx[s.day[j]])
                if o:
                    out.append(o)
    return out


def sweep_retrace_15m(ctx, p):
    return sweep_fvg_bias(ctx, p, use_bias=False)


def gold_scalp(ctx, p):
    """A6: sweep of a ~15M swing (9 bars of 5m each side) in Asia/London, 5m FVG entry."""
    s, out = ctx.s, []
    for k in range(30, len(s)):
        if not (180 <= s.tm[k] < 720):
            continue
        for side in (1, -1):
            level = ctx.last_swing(k, p["n"], "l" if side == 1 else "h")
            if level is None or not P.sweeps(s, k, level, side):
                continue
            hit = after_sweep(ctx, k, side)
            if hit:
                j, ext = hit
                liq = ctx.last_swing(j, p["n"], "h" if side == 1 else "l")
                o = fvg_order(ctx, j, side, p, ext, ctx.window_end(j, 840), ctx.close_idx[s.day[j]], liq=liq)
                if o:
                    out.append(o)
    return out


def _range_sweep(ctx, p, ref, window, fill_until, *, fill_from=None, wait=12, liq_opposite=True):
    s, out = ctx.s, []
    for d, idx in ctx.days.items():
        rng = P.session_range(s, idx, *ref)
        if not rng:
            continue
        hi, lo, last = rng
        for k, side in day_sweeps(ctx, [i for i in idx if i > last], window, hi, lo):
            hit = after_sweep(ctx, k, side, wait)
            if not hit:
                continue
            j, ext = hit
            start = 0
            if fill_from is not None:
                later = [i for i in idx if i > j and s.tm[i] >= fill_from]
                if not later:
                    continue
                start = later[0]
            o = fvg_order(ctx, j, side, p, ext, ctx.window_end(j, fill_until), ctx.close_idx[d],
                          liq=(hi if side == 1 else lo) if liq_opposite else None, start=start)
            if o:
                out.append(o)
    return out


def london_asia_sweep(ctx, p):
    return _range_sweep(ctx, p, P.ASIA, (p["from"], 720), 840)


def ny_london_sweep(ctx, p):
    return _range_sweep(ctx, p, P.LONDON, (840, 1020), 1080)


def ny_gold_asia(ctx, p):
    return _range_sweep(ctx, p, P.ASIA, P.LONDON, 1020, fill_from=840)


def silver_bullet(ctx, p):
    """A13: first FVG tradable inside each window (may form up to 30 min before)."""
    s, out = ctx.s, []
    idxs = ctx.inst in INDICES
    london = (540, 600) if idxs else (540, 720)
    windows = {"all": [london, (840, 960), (1020, 1080)], "core": [london, (1020, 1080)]}[p["windows"]]
    for d, idx in ctx.days.items():
        for a, b in windows:
            inside = [i for i in idx if a - 30 <= s.tm[i] < b]
            if not inside:
                continue
            hit = first_fvg(ctx, inside[0], inside[-1])
            if not hit:
                continue
            j, side = hit
            later = [i for i in inside if i > j and s.tm[i] >= a]
            if not later:
                continue
            ext = float(s.l[max(0, j - 10): j + 1].min() if side == 1 else s.h[max(0, j - 10): j + 1].max())
            o = fvg_order(ctx, j, side, p, ext, inside[-1], ctx.close_idx[d], start=later[0])
            if o:
                out.append(o)
    return out


def ict_2022(ctx, p):
    """A14: daily bias, sweep of Asia/previous-day level, close beyond swing (MSS), FVG
    in the discount/premium half of the sweep-to-high leg. London and NY only."""
    s, out = ctx.s, []
    for d, idx in ctx.days.items():
        asia = P.session_range(s, idx, *P.ASIA)
        later = [i for i in idx if 540 <= s.tm[i] < 1020]
        if not later:
            continue
        bias = ctx.bias(later[0])
        if not bias:
            continue
        pd = ctx.prev_day(later[0])
        levels = []
        if asia:
            levels.append(asia[1] if bias == 1 else asia[0])
        if pd:
            levels.append(pd[1] if bias == 1 else pd[0])
        used = set()
        for level in levels:
            for k, side in day_sweeps(ctx, later, (540, 1020), level, level, sides=(bias,)):
                if k in used:
                    continue
                used.add(k)
                hit = after_sweep(ctx, k, side)
                if not hit:
                    continue
                j, ext = hit
                swing = ctx.last_swing(k, p["n"], "h" if side == 1 else "l")
                if swing is None:
                    continue
                mss = any((s.c[i] - swing) * side > 0 for i in range(k, j + 1))
                if not mss:
                    continue
                o = fvg_order(ctx, j, side, p, ext, ctx.window_end(j, 1080), ctx.close_idx[d])
                if not o:
                    continue
                leg = s.h[max(0, k - 24): j + 1].max() if side == 1 else s.l[max(0, k - 24): j + 1].min()
                if (o.entry - (ext + leg) / 2) * side <= 0:
                    out.append(o)
    return out


def inversion_fvg(ctx, p):
    """A15: FVG closed through (07:00-11:00 or London), retrace entry. Target sentence
    in the source was garbled, so 2R/3R are stand-ins."""
    s, out = ctx.s, []
    for i in range(2, len(s)):
        if not (540 <= s.tm[i] < 1080):
            continue
        inv = P.inversion(s, i, max_wait=24)
        if not inv:
            continue
        k, side, bot, top = inv
        if not (540 <= s.tm[k] < 1080):
            continue
        entry = (top if side == 1 else bot) if p["entry"] == "edge" else (top + bot) / 2
        if p["stop"] == "candle":
            stop = float(s.l[k] if side == 1 else s.h[k])
        else:
            stop = float(s.l[i - 2: k + 1].min() if side == 1 else s.h[i - 2: k + 1].max())
        o = _order(k, side, entry, stop, p["r"], k + 12, ctx.close_idx[s.day[k]])
        if o:
            out.append(o)
    return out


def ny_prevday_sweep(ctx, p):
    """A17: 07:00-10:00 sweep of previous-day high/low, then FVG."""
    s, out = ctx.s, []
    for d, idx in ctx.days.items():
        pd = ctx.prev_day(idx[0])
        if not pd:
            continue
        for k, side in day_sweeps(ctx, idx, (840, 1020), pd[0], pd[1]):
            hit = after_sweep(ctx, k, side)
            if hit:
                j, ext = hit
                o = fvg_order(ctx, j, side, p, ext, ctx.window_end(j, 1080), ctx.close_idx[d])
                if o:
                    out.append(o)
    return out


def ny_830_killzone(ctx, p):
    """A18: daily trend; 08:30-10:00 sweep of the 07:00-08:30 range, FVG; liq = prev day."""
    s, out = ctx.s, []
    for d, idx in ctx.days.items():
        rng = P.session_range(s, idx, 840, 930)
        if not rng:
            continue
        bias = ctx.bias(idx[0])
        if not bias:
            continue
        for k, side in day_sweeps(ctx, idx, (930, 1020), rng[0], rng[1], sides=(bias,)):
            hit = after_sweep(ctx, k, side)
            if hit:
                j, ext = hit
                pd = ctx.prev_day(j)
                o = fvg_order(ctx, j, side, p, ext, ctx.window_end(j, 1080), ctx.close_idx[d],
                              liq=(pd[0] if side == 1 else pd[1]) if pd else None)
                if o:
                    out.append(o)
    return out


def asia_fvg(ctx, p):
    """A19: first Asia-session FVG with a same-direction swing sweep in the prior 3 hours."""
    s, out = ctx.s, []
    for d, idx in ctx.days.items():
        inside = [i for i in idx if P.ASIA[0] <= s.tm[i] < P.ASIA[1]]
        for j in inside:
            g = P.fvg(s, j)
            if not g or j < 50:
                continue
            side = g[0]
            swept = None
            for k in range(j - 1, j - 37, -1):
                level = ctx.last_swing(k, 3, "l" if side == 1 else "h")
                if level is not None and P.sweeps(s, k, level, side):
                    swept = k
                    break
            if swept is None:
                continue
            ext = float(s.l[swept: j + 1].min() if side == 1 else s.h[swept: j + 1].max())
            o = fvg_order(ctx, j, side, p, ext, inside[-1], ctx.close_idx[d])
            if o:
                out.append(o)
                break
    return out


def index_10am(ctx, p):
    """MK6/A20: 09:30-10:00 range; first FVG 10:00-11:00 (5m stands in for 1m)."""
    s, out = ctx.s, []
    for d, idx in ctx.days.items():
        rng = P.session_range(s, idx, 990, 1020)
        inside = [i for i in idx if 1020 <= s.tm[i] < 1080]
        if not rng or not inside:
            continue
        hi, lo, _ = rng
        if p["need_sweep"]:
            for k, side in day_sweeps(ctx, inside, (1020, 1080), hi, lo):
                hit = after_sweep(ctx, k, side, 8)
                if hit and s.tm[hit[0]] < 1080:
                    j, ext = hit
                    o = fvg_order(ctx, j, side, p, ext, inside[-1], ctx.close_idx[d])
                    if o:
                        out.append(o)
        else:
            hit = first_fvg(ctx, inside[0] + 2, inside[-1])
            if hit:
                j, side = hit
                ext = float(s.l[inside[0]: j + 1].min() if side == 1 else s.h[inside[0]: j + 1].max())
                o = fvg_order(ctx, j, side, p, ext, inside[-1], ctx.close_idx[d])
                if o:
                    out.append(o)
    return out


# ---- 4H models --------------------------------------------------------------
def _zones_4h(ctx, use_ob: bool):
    """(known_at_epoch, side, bottom, top) for every completed 4H FVG (or its order block)."""
    h4, zones = ctx.h4, []
    for i in range(2, len(h4)):
        g = P.fvg(h4, i)
        if not g:
            continue
        side, bot, top = g
        if use_ob:
            k = P.order_block(h4, i, side)
            if k is None:
                continue
            bot, top = float(h4.l[k]), float(h4.h[k])
        zones.append((float(h4.end[i]), side, bot, top))
    return zones


def _taps(ctx, use_ob: bool):
    """Yield (tap bar, side) for the first touch of each 'most recent' 4H zone.
    A close beyond the far side voids it; a newer zone replaces it."""
    s = ctx.s
    zones = _zones_4h(ctx, use_ob)
    z = 0
    cur = None
    for i in range(len(s)):
        while z < len(zones) and zones[z][0] <= s.start[i]:
            cur = zones[z][1:]
            z += 1
        if cur is None:
            continue
        side, bot, top = cur
        if (side == 1 and s.l[i] <= top) or (side == -1 and s.h[i] >= bot):
            if not ((side == 1 and s.c[i] < bot) or (side == -1 and s.c[i] > top)):
                yield i, side
            cur = None


def _h4_model(ctx, p, *, use_ob=False, wait=12):
    s, out = ctx.s, []
    for i, side in _taps(ctx, use_ob):
        hit = first_fvg(ctx, i + 1, i + wait, side)
        if not hit:
            continue
        j = hit[0]
        ext = float(s.l[i: j + 1].min() if side == 1 else s.h[i: j + 1].max())
        o = fvg_order(ctx, j, side, p, ext, j + 24, ctx.swing_exit(j))
        if o:
            out.append(o)
    return out


def h4_fvg_fvg(ctx, p):
    return _h4_model(ctx, p)


def h4_fvg_fib(ctx, p):
    return _h4_model(ctx, p)


def h4_fvg_ob(ctx, p):
    return _h4_model(ctx, p)


def h4_ob_ob(ctx, p):
    return _h4_model(ctx, p, use_ob=True)


def h4_ote(ctx, p):
    """MK7/A7/A21: 4H swing leg, limit at the Fib level, stop at the leg origin."""
    s, h4, n = ctx.s, ctx.h4, p["n"]
    highs, lows = P.swings(h4, n)
    events = sorted([(j + n, j, "h") for j in highs] + [(j + n, j, "l") for j in lows])
    trend = P.structure_bias(h4, n)
    last: dict = {}
    out = []
    for known, j, kind in events:
        last[kind] = j
        if "h" not in last or "l" not in last:
            continue
        side = 1 if last["h"] > last["l"] else -1
        lo, hi = float(h4.l[last["l"]]), float(h4.h[last["h"]])
        if hi <= lo or (p["trend"] and trend[known] != side):
            continue
        i = int(np.searchsorted(s.start, h4.end[known]))  # first 1h bar after confirmation
        if i <= 0 or i >= len(s):
            continue
        entry = P.ote_level(lo, hi, side, p["ratio"])
        if (s.c[i - 1] - entry) * side <= 0:
            continue  # already traded past the level
        o = _order(i - 1, side, entry, lo if side == 1 else hi, p["r"], i + 60, ctx.swing_exit(i - 1))
        if o:
            out.append(o)
    return out


def three_candle(ctx, p):
    """A22: 4H FVG tapped in Asia/London/NY, then first same-side 5m FVG."""
    s, out = ctx.s, []
    for i, side in _taps(ctx, False):
        t = s.tm[i]
        if not any(a <= t < b for a, b in (P.ASIA, P.LONDON, (840, 1080))):
            continue
        hit = first_fvg(ctx, i + 1, i + 24, side)
        if not hit:
            continue
        j = hit[0]
        ext = float(s.l[max(0, i - 6): j + 1].min() if side == 1 else s.h[max(0, i - 6): j + 1].max())
        o = fvg_order(ctx, j, side, p, ext, j + 12, ctx.close_idx[s.day[j]])
        if o:
            out.append(o)
    return out


# ---- registry ---------------------------------------------------------------
@dataclass(frozen=True)
class Strategy:
    key: str
    name: str
    sources: str
    interval: str
    instruments: tuple[str, ...]
    fn: Callable
    grid: dict  # first value of each list = the stated / default reading
    rule: str

    def variants(self) -> list[dict]:
        return [dict(zip(self.grid, v)) for v in product(*self.grid.values())]


def S(key, name, sources, interval, instruments, fn, grid, rule):
    return Strategy(key, name, sources, interval, instruments, fn, grid, rule)


E, R = ["edge", "mid"], [2, 3]
STRATEGIES: list[Strategy] = [
    S("S01", "HTF bias + sweep + FVG (BSE)", "MK1, A2, A3, A12", "15m", ALL, sweep_fvg_bias,
      {"entry": ["edge", "fib"], "n": [3, 6], "r": [3, 2]},
      "Bias = last daily close beyond a confirmed swing. Sweep = wick through latest swing/previous-day level and close back. First FVG within 12 bars. London+NY."),
    S("S02", "15M sweep then retracement", "A11", "15m", ALL, sweep_retrace_15m,
      {"entry": E, "n": [5, 10], "r": [3, 2]},
      "No bias, any time. 'Major' level = swing with n bars each side, or previous-day level."),
    S("S03", "Gold scalp Asia/London", "A6", "5m", ("GOLD",), gold_scalp,
      {"entry": E, "n": [9, 18], "r": ["liq", 2]},
      "15M sweep/1M entry approximated on 5m. Stop unclear in source: sweep extreme. liq target capped 3R."),
    S("S04", "4H FVG + lower-TF FVG", "MK2, A1", "1h", ALL, h4_fvg_fvg,
      {"entry": E, "stop": ["fvg", "sweep"], "r": [3, 2]},
      "15M confirmation approximated by a 1h FVG within 12 bars of first tap."),
    S("S05", "4H FVG + Fibonacci entry", "A8", "1h", ALL, h4_fvg_fib,
      {"entry": ["fib"], "ratio": [0.705, 0.62, 0.79], "stop": ["sweep"], "r": [3, 2]},
      "5M entry approximated on 1h; spoken Fib level was unclear, 0.705 used."),
    S("S06", "4H FVG + lower-TF order block", "A9", "1h", ALL, h4_fvg_ob,
      {"entry": ["ob"], "stop": ["ob", "sweep"], "r": [3, 2]},
      "15M order block approximated on 1h; displacement = FVG."),
    S("S07", "4H order block + lower-TF order block", "MK3, A10", "1h", ALL, h4_ob_ob,
      {"entry": ["ob", "edge"], "stop": ["ob", "sweep"], "r": [3, 2]},
      "4H order block = last opposite candle before a 4H FVG; 15M/5M block approximated on 1h."),
    S("S09", "4H OTE swing", "MK7, A7, A21", "1h", ALL, h4_ote,
      {"ratio": [0.705, 0.62, 0.79], "trend": [False, True], "n": [2, 3], "r": [3, 2]},
      "Swing = 4H fractal; trend filter (A21) = 4H structure."),
    S("S10", "London sweep of Asia high/low", "MK4, A16", "5m", ALL, london_asia_sweep,
      {"entry": E, "stop": ["sweep", "fvg"], "from": [540, 600], "r": [3, 2]},
      "Asia 20:00-00:00 ET; sweep 02:00 (or 03:00)-05:00; fill until 07:00."),
    S("S11", "NY sweep of London high/low", "MK5, A4", "5m", ("EURUSD", "GBPUSD", "GOLD"), ny_london_sweep,
      {"entry": E, "stop": ["fvg", "sweep"], "r": [2, "liq", 3]},
      "London 02:00-05:00; sweep 07:00-10:00; fill until 11:00."),
    S("S12", "NY gold: Asia range, London sweep", "A5", "5m", ("GOLD",), ny_gold_asia,
      {"entry": E, "stop": ["sweep", "fvg"], "r": ["liq", 2]},
      "Stop not stated in source: sweep extreme. Target opposite Asia side, capped 3R."),
    S("S13", "ICT Silver Bullet", "A13 (MK4 window)", "5m", ALL, silver_bullet,
      {"entry": E, "stop": ["fvg", "sweep"], "windows": ["all", "core"], "r": [2, 3]},
      "London 03:00-05:00 (indices 03:00-04:00), 07:00-09:00, 10:00-11:00; first FVG per window."),
    S("S14", "ICT 2022 model", "A14", "5m", ALL, ict_2022,
      {"entry": E, "n": [3, 6], "r": [2, 3]},
      "Bias as S01; MSS = close beyond swing; discount/premium of the sweep leg."),
    S("S15", "Inversion FVG", "A15", "5m", ALL, inversion_fvg,
      {"entry": E, "stop": ["candle", "swing"], "r": [2, 3]},
      "Target garbled in source: 2R/3R stand-in."),
    S("S16", "NY sweep then FVG", "A17", "5m", ALL, ny_prevday_sweep,
      {"entry": E, "stop": ["sweep", "fvg"], "r": [3, 2]},
      "'Major level' = previous-day high/low."),
    S("S17", "NY 8:30 killzone", "A18", "5m", ALL, ny_830_killzone,
      {"entry": E, "stop": ["fvg", "sweep"], "r": [3, "liq"]},
      "News sweep = sweep of the 07:00-08:30 range in the daily-bias direction."),
    S("S18", "Asia session FVG", "A19", "5m", ALL, asia_fvg,
      {"entry": ["edge", "fib"], "stop": ["sweep", "fvg"], "r": [2, 1.5]},
      "Sweep = 5m swing taken within 3h before the FVG."),
    S("S19", "Indices 10-11am first FVG", "MK6, A20", "5m", INDICES, index_10am,
      {"need_sweep": [False, True], "entry": ["edge", "ob"], "stop": ["sweep", "fvg"], "r": [2, 1.5]},
      "1m approximated on 5m."),
    S("S20", "3-candle rule (4H FVG at key time)", "A22", "5m", ALL, three_candle,
      {"entry": E, "stop": ["sweep", "fvg"], "r": [3, 2]},
      "1M/5M entry on 5m; stop = recent swing."),
]
BY_KEY = {s.key: s for s in STRATEGIES}
