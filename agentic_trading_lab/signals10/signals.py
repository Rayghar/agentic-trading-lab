"""Mechanical readings of the ten signals named on the TikTok slides.

Each function returns an int array aligned to the candles: +1 = "up" call,
-1 = "down" call, 0 = no signal, decided at the CLOSE of that candle.
The slides give one line per signal and no parameters beyond those quoted, so
every pattern threshold below is an assumption (see RULES).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

RULES = {
    "HS": ("Head and shoulders", "Breaks the neckline: go with it.", 41.9, 1223,
           "Swing pivots (9 candles each side, known 9 candles later). Bearish: pivot highs L,H,R with H above both "
           "shoulders and shoulders within 3% of each other; neckline = horizontal line at the lower of the two lows between "
           "L-H and H-R; signal = first close below the neckline within 40 candles of R. Bullish = inverse, mirrored. "
           "(Pivot width and horizontal neckline chosen to reproduce the post's 1,223 signals.)"),
    "GC": ("Golden cross", "50 average crosses the 200: go with it.", 44.8, 1542,
           "SMA50 crosses above SMA200 -> up; crosses below (death cross) -> down. Close of the crossing candle."),
    "DT": ("Double top and bottom", "Breaks the line between: go with it.", 47.0, 3950,
           "Two consecutive pivot highs (3 each side) 5-60 candles apart, within 1% of each other, with a dip of >= 1% between; "
           "line = lowest low between them; signal = first close below that line within 40 candles of the second top. "
           "Double bottom mirrored."),
    "MACD": ("MACD", "The lines cross: go with it. 12, 26, 9.", 49.2, 18924,
             "MACD line (EMA12-EMA26) crosses above its EMA9 signal line -> up; below -> down."),
    "FIB": ("Fibonacci", "Back to 61.8% of the leg: the leg goes on.", 50.9, 10302,
            "Leg = consecutive opposite swing pivots (5 each side) at least 1% tall. After the leg's end pivot is "
            "confirmed, the first candle whose range reaches the 61.8% retracement -> trade in the leg's direction. "
            "Void if price closes beyond the leg start first; expires 60 candles after the end pivot."),
    "FVG": ("Fair value gap", "Price comes back to the gap: go with the gap.", 51.9, 42642,
            "Bullish gap: low of candle 3 > high of candle 1; zone [high1, low3]. First later candle that trades back "
            "into the zone -> up. Bearish mirrored. A touch counts even if that candle closes through the gap; untouched gaps expire after 50 candles."),
    "LS": ("Liquidity sweep", "Yesterday's low or high taken, closed back: turn.", 53.2, 4972,
           "Yesterday = previous UTC day. Candle trades below yesterday's low but closes back above it -> up; "
           "above yesterday's high and closes back below -> down. One signal per excursion beyond the level."),
    "SR": ("Support and resistance", "First touch of yesterday's low or high: bounce.", 54.7, 2258,
           "First candle of the UTC day whose low reaches yesterday's low -> up (bounce); first whose high reaches "
           "yesterday's high -> down."),
    "RSI": ("RSI", "Under 30: up. Over 70: down. 14 candles.", 55.3, 5980,
            "Wilder RSI(14) crosses below 30 -> up; crosses above 70 -> down."),
    "BB": ("Bollinger Bands", "Closes outside the band: back in. 20, 2.", 56.2, 14697,
           "Close below the lower band (SMA20 - 2 population std) -> up; close above the upper band -> down. "
           "Only the first candle of each run outside the band."),
    "HS_OPP": ("Head and shoulders, opposite", "Do the opposite and you beat all ten.", None, None,
               "The head-and-shoulders signal with its direction flipped."),
}
ORDER = ["HS", "GC", "DT", "MACD", "FIB", "FVG", "LS", "SR", "RSI", "BB"]


def sma(x, n):
    return pd.Series(x).rolling(n).mean().to_numpy()


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up = pd.Series(np.maximum(d, 0)).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
    dn = pd.Series(np.maximum(-d, 0)).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        rs = up / dn
    out = 100 - 100 / (1 + rs)
    out[:n] = np.nan
    return out


def pivots(h, l, n=3):
    """Fractal pivots; returns (index, kind, confirm_index) sorted by confirm time. kind +1 high, -1 low."""
    N = len(h)
    hs = pd.Series(h)
    ls = pd.Series(l)
    left_h = hs.shift(1).rolling(n).max().to_numpy()
    right_h = hs[::-1].shift(1).rolling(n).max().to_numpy()[::-1]
    left_l = ls.shift(1).rolling(n).min().to_numpy()
    right_l = ls[::-1].shift(1).rolling(n).min().to_numpy()[::-1]
    ph = np.flatnonzero((h > left_h) & (h >= right_h))
    pl = np.flatnonzero((l < left_l) & (l <= right_l))
    ph = ph[(ph >= n) & (ph + n < N)]
    pl = pl[(pl >= n) & (pl + n < N)]
    idx = np.concatenate([ph, pl])
    kind = np.concatenate([np.ones(len(ph), int), -np.ones(len(pl), int)])
    o = np.lexsort((kind, idx))
    return idx[o], kind[o], idx[o] + n


def zigzag(h, l, n=3):
    """Alternating pivots: consecutive same-kind pivots collapse to the more extreme one."""
    idx, kind, conf = pivots(h, l, n)
    zi, zk, zc = [], [], []
    for i, k, c in zip(idx, kind, conf):
        if zk and zk[-1] == k:
            better = h[i] > h[zi[-1]] if k == 1 else l[i] < l[zi[-1]]
            if better:
                zi[-1], zc[-1] = i, c
            continue
        zi.append(i); zk.append(k); zc.append(c)
    return np.array(zi, int), np.array(zk, int), np.array(zc, int)


def golden_cross(o, h, l, c):
    a, b = sma(c, 50), sma(c, 200)
    s = np.zeros(len(c), int)
    up = (a > b) & (np.roll(a, 1) <= np.roll(b, 1))
    dn = (a < b) & (np.roll(a, 1) >= np.roll(b, 1))
    up[:200] = dn[:200] = False
    s[up] = 1
    s[dn] = -1
    return s


def macd(o, h, l, c):
    m = ema(c, 12) - ema(c, 26)
    sg = ema(m, 9)
    s = np.zeros(len(c), int)
    up = (m > sg) & (np.roll(m, 1) <= np.roll(sg, 1))
    dn = (m < sg) & (np.roll(m, 1) >= np.roll(sg, 1))
    up[:35] = dn[:35] = False
    s[up] = 1
    s[dn] = -1
    return s


def rsi_signal(o, h, l, c):
    r = rsi(c, 14)
    s = np.zeros(len(c), int)
    prev = np.roll(r, 1)
    s[(r < 30) & (prev >= 30)] = 1
    s[(r > 70) & (prev <= 70)] = -1
    s[0] = 0
    return s


def bollinger(o, h, l, c):
    m = sma(c, 20)
    sd = pd.Series(c).rolling(20).std(ddof=0).to_numpy()
    lo, hi = m - 2 * sd, m + 2 * sd
    below, above = c < lo, c > hi
    s = np.zeros(len(c), int)
    s[below & ~np.roll(below, 1)] = 1
    s[above & ~np.roll(above, 1)] = -1
    s[:20] = 0
    return s


def _prev_day_levels(index: pd.DatetimeIndex, h, l):
    day = index.floor("D")
    df = pd.DataFrame({"d": day, "h": h, "l": l})
    g = df.groupby("d").agg({"h": "max", "l": "min"})
    prev = g.shift(1)
    ph = prev["h"].reindex(day).to_numpy()
    pl = prev["l"].reindex(day).to_numpy()
    newday = np.r_[True, day[1:] != day[:-1]]
    return ph, pl, newday, day


def liquidity_sweep(index, o, h, l, c):
    """Excursions beyond yesterday's low/high that close back inside; one signal per excursion."""
    ph, pl, newday, day = _prev_day_levels(index, h, l)
    s = np.zeros(len(c), int)
    in_lo = in_hi = False
    for i in range(len(c)):
        if newday[i]:
            in_lo = in_hi = False
        if np.isnan(pl[i]):
            continue
        up = dn = False
        if l[i] < pl[i]:
            if not in_lo and c[i] > pl[i]:
                up = True
            in_lo = c[i] < pl[i]
        else:
            in_lo = False
        if h[i] > ph[i]:
            if not in_hi and c[i] < ph[i]:
                dn = True
            in_hi = c[i] > ph[i]
        else:
            in_hi = False
        if up and not dn:
            s[i] = 1
        elif dn and not up:
            s[i] = -1
    return s


def support_resistance(index, o, h, l, c):
    ph, pl, newday, day = _prev_day_levels(index, h, l)
    s = np.zeros(len(c), int)
    used_lo = used_hi = False
    for i in range(len(c)):
        if newday[i]:
            used_lo = used_hi = False
        if np.isnan(pl[i]):
            continue
        t_lo = (not used_lo) and l[i] <= pl[i]
        t_hi = (not used_hi) and h[i] >= ph[i]
        used_lo |= t_lo
        used_hi |= t_hi
        if t_lo and not t_hi:
            s[i] = 1
        elif t_hi and not t_lo:
            s[i] = -1
    return s


def fvg_signal(o, h, l, c, expiry=50):
    N = len(c)
    s = np.zeros(N, int)
    bull: list = []
    bear: list = []
    for i in range(N):
        nb, nr = len(bull), len(bear)
        bull = [(k, top) for (k, top) in bull if i - k <= expiry]
        bear = [(k, bot) for (k, bot) in bear if i - k <= expiry]
        nb, nr = len(bull), len(bear)
        bull = [(k, top) for (k, top) in bull if l[i] > top]
        bear = [(k, bot) for (k, bot) in bear if h[i] < bot]
        hit_up, hit_dn = len(bull) < nb, len(bear) < nr  # traded back into the gap
        if hit_up and not hit_dn:
            s[i] = 1
        elif hit_dn and not hit_up:
            s[i] = -1
        elif hit_up and hit_dn:
            s[i] = 1 if c[i] >= o[i] else -1
        if i >= 2:
            if l[i] > h[i - 2]:
                bull.append((i, l[i]))
            elif h[i] < l[i - 2]:
                bear.append((i, h[i]))
    return s


def fibonacci(o, h, l, c, min_leg=0.01, expiry=60, n=5):
    N = len(c)
    s = np.zeros(N, int)
    zi, zk, zc = zigzag(h, l, n)
    events = []
    for j in range(1, len(zi)):
        a, b = zi[j - 1], zi[j]
        if zk[j] == 1:  # up leg low -> high
            lo, hi = l[a], h[b]
            if hi / lo - 1 < min_leg:
                continue
            events.append((zc[j], 1, hi - 0.618 * (hi - lo), lo))
        else:
            hi, lo = h[a], l[b]
            if hi / lo - 1 < min_leg:
                continue
            events.append((zc[j], -1, lo + 0.618 * (hi - lo), hi))
    events.sort()
    # walk candles once, keeping pending legs
    pending = []
    e = 0
    for i in range(N):
        while e < len(events) and events[e][0] <= i:
            pending.append(events[e] + (events[e][0],))
            e += 1
        up = dn = False
        keep = []
        for (conf, side, lvl, inval, _) in pending:
            if i <= conf:
                keep.append((conf, side, lvl, inval, conf))
                continue
            if i - conf > expiry:
                continue
            if side == 1:
                if l[i] <= lvl:
                    if c[i] > inval:
                        up = True
                    continue
            else:
                if h[i] >= lvl:
                    if c[i] < inval:
                        dn = True
                    continue
            keep.append((conf, side, lvl, inval, conf))
        pending = keep
        if up and not dn:
            s[i] = 1
        elif dn and not up:
            s[i] = -1
    return s


def double_top_bottom(o, h, l, c, tol=0.01, min_dip=0.01, span=(5, 60), wait=40, n=3):
    N = len(c)
    s = np.zeros(N, int)
    idx, kind, _ = pivots(h, l, n)
    for kk in (1, -1):  # kk=+1: pivot highs -> double top -> short on the break
        piv = idx[kind == kk]
        for x in range(1, len(piv)):
            a, b = piv[x - 1], piv[x]
            if not span[0] <= b - a <= span[1]:
                continue
            if kk == 1:
                if abs(h[a] / h[b] - 1) > tol:
                    continue
                neck = l[a : b + 1].min()
                if min(h[a], h[b]) / neck - 1 < min_dip:
                    continue
            else:
                if abs(l[a] / l[b] - 1) > tol:
                    continue
                neck = h[a : b + 1].max()
                if neck / max(l[a], l[b]) - 1 < min_dip:
                    continue
            for i in range(b + n + 1, min(b + wait, N - 1) + 1):
                if (kk == 1 and c[i] < neck) or (kk == -1 and c[i] > neck):
                    if s[i] == 0:
                        s[i] = -kk
                    break
    return s


def head_shoulders(o, h, l, c, tol=0.03, wait=40, n=9, horizontal=True):
    N = len(c)
    s = np.zeros(N, int)
    zi, zk, zc = zigzag(h, l, n)
    cands = []
    for j in range(4, len(zi)):
        pts = zi[j - 4 : j + 1]
        ks = zk[j - 4 : j + 1]
        conf = zc[j]
        if list(ks) == [1, -1, 1, -1, 1]:
            L, a, H, b, R = pts
            if h[H] > h[L] and h[H] > h[R] and abs(h[L] / h[R] - 1) <= tol:
                # neckline through lows at a and b, extended right
                slope = 0.0 if horizontal else (l[b] - l[a]) / max(1, b - a)
                cands.append((conf, -1, b, min(l[a], l[b]) if horizontal else l[b], slope, R + wait))
        elif list(ks) == [-1, 1, -1, 1, -1]:
            L, a, H, b, R = pts
            if l[H] < l[L] and l[H] < l[R] and abs(l[L] / l[R] - 1) <= tol:
                slope = 0.0 if horizontal else (h[b] - h[a]) / max(1, b - a)
                cands.append((conf, 1, b, max(h[a], h[b]) if horizontal else h[b], slope, R + wait))
    cands.sort()
    for (start, side, b, base, slope, limit) in cands:
        for i in range(start + 1, min(limit, N - 1) + 1):
            neck = base + slope * (i - b)
            if side == -1 and c[i] < neck:
                if s[i] == 0:
                    s[i] = -1
                break
            if side == 1 and c[i] > neck:
                if s[i] == 0:
                    s[i] = 1
                break
    return s


def all_signals(df: pd.DataFrame) -> dict[str, np.ndarray]:
    o, h, l, c = (df[k].to_numpy(float) for k in "ohlc")
    out = {
        "HS": head_shoulders(o, h, l, c),
        "GC": golden_cross(o, h, l, c),
        "DT": double_top_bottom(o, h, l, c),
        "MACD": macd(o, h, l, c),
        "FIB": fibonacci(o, h, l, c),
        "FVG": fvg_signal(o, h, l, c),
        "LS": liquidity_sweep(df.index, o, h, l, c),
        "SR": support_resistance(df.index, o, h, l, c),
        "RSI": rsi_signal(o, h, l, c),
        "BB": bollinger(o, h, l, c),
    }
    out["HS_OPP"] = -out["HS"]
    return out
