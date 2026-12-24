"""Event study and paper account simulation for the ten signals (paper only)."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

START = 100_000.0
RISK = 0.01
FEE = 0.0005          # post: "Fee: 0.05% in, 0.05% out"
SLIP = 0.0002         # assumption: 0.02% slippage per side
SIDE_COST = FEE + SLIP
STOP_ATR = 2.0        # assumption: protective stop 2 x ATR(14) so the 1% risk cap has a distance to size on
MAX_NOTIONAL = 1.0    # assumption: spot, no leverage


def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean().to_numpy()


def hold_bars(tf_min: int, hold_min: int) -> int:
    return max(1, math.ceil(hold_min / tf_min))


def event_study(sig: np.ndarray, c: np.ndarray, bars: int) -> dict:
    """Direction check like the post: close of the signal candle vs close ``bars`` candles later."""
    n = len(c)
    idx = np.flatnonzero(sig != 0)
    idx = idx[idx + bars < n]
    r = sig[idx] * (c[idx + bars] / c[idx] - 1)
    if len(r) == 0:
        return {"signals": 0, "hit": float("nan"), "avg_win": float("nan"), "avg_loss": float("nan"),
                "avg": float("nan"), "avg_net": float("nan")}
    w, lo = r[r > 0], r[r < 0]
    return {"signals": int(len(r)), "hit": float((r > 0).mean()),
            "avg_win": float(w.mean()) if len(w) else 0.0, "avg_loss": float(-lo.mean()) if len(lo) else 0.0,
            "avg": float(r.mean()), "avg_net": float(r.mean() - 2 * FEE)}


def simulate(sig, o, h, l, c, bars, atr_, use_stop=True):
    """One position at a time. Signal at close i -> enter at open i+1, exit at close of i+bars,
    or earlier at the protective stop. Returns arrays of trade fields."""
    n = len(c)
    ent, ext, side, ep, xp, stopped = [], [], [], [], [], []
    busy_until = -1
    for i in np.flatnonzero(sig != 0):
        if i + 1 >= n or i <= busy_until:
            continue
        sd = int(sig[i])
        e_i = i + 1
        x_i = min(i + bars, n - 1)
        entry = o[e_i]
        stop = entry - sd * STOP_ATR * atr_[i]
        xp_ = c[x_i]
        st = False
        if use_stop:
            for k in range(e_i, x_i + 1):
                if sd == 1 and l[k] <= stop:
                    xp_ = min(stop, o[k]) if k > e_i else min(stop, entry)
                    x_i, st = k, True
                    break
                if sd == -1 and h[k] >= stop:
                    xp_ = max(stop, o[k]) if k > e_i else max(stop, entry)
                    x_i, st = k, True
                    break
        ent.append(e_i); ext.append(x_i); side.append(sd); ep.append(entry); xp.append(xp_); stopped.append(st)
        busy_until = x_i
    return (np.array(ent, int), np.array(ext, int), np.array(side, int), np.array(ep, float),
            np.array(xp, float), np.array(stopped, bool))


def account(trades, atr_sig, index: pd.DatetimeIndex, days: pd.DatetimeIndex, risk=RISK, stop_atr=STOP_ATR):
    """Size each trade so a stop-distance move loses 1% of equity (notional capped at 1x). P&L booked on exit day."""
    ent, ext, side, ep, xp, _ = trades
    equity = START
    day_eq = pd.Series(np.nan, index=days)
    rows = []
    exit_days = index[ext].floor("D") if len(ext) else []
    j = 0
    order = np.argsort(ext, kind="stable")
    for d in days:
        while j < len(order) and exit_days[order[j]] <= d:
            k = order[j]
            stop_dist = stop_atr * atr_sig[k]
            units = equity * risk / (stop_dist + 2 * SIDE_COST * ep[k])
            units = min(units, equity * MAX_NOTIONAL / ep[k])
            gross = units * side[k] * (xp[k] - ep[k])
            cost = units * SIDE_COST * (ep[k] + xp[k])
            pnl = gross - cost
            equity += pnl
            rows.append(pnl)
            j += 1
        day_eq[d] = equity
    eq = day_eq.to_numpy()
    rets = np.r_[eq[0] / START - 1, eq[1:] / eq[:-1] - 1]
    peak = np.maximum.accumulate(np.r_[START, eq])[1:]
    p = np.array(rows)
    sd = rets.std(ddof=1) if len(rets) > 1 else 0.0
    gw, gl = p[p > 0].sum(), -p[p < 0].sum()
    return {"equity": eq, "returns": rets, "trades": int(len(p)),
            "win_rate": float((p > 0).mean()) if len(p) else 0.0,
            "return": float(eq[-1] / START - 1), "final_equity": float(eq[-1]),
            "max_dd": float((1 - eq / peak).max()) if len(eq) else 0.0,
            "profit_factor": float(gw / gl) if gl > 0 else (math.inf if gw > 0 else 0.0),
            "sharpe": float(rets.mean() / sd * math.sqrt(365)) if sd > 0 else 0.0}


def buy_hold(c_day: pd.Series) -> dict:
    eq = START * c_day.to_numpy() / c_day.iloc[0]
    rets = np.r_[0.0, eq[1:] / eq[:-1] - 1]
    peak = np.maximum.accumulate(eq)
    sd = rets.std(ddof=1)
    return {"return": float(eq[-1] / START - 1), "max_dd": float((1 - eq / peak).max()),
            "sharpe": float(rets.mean() / sd * math.sqrt(365)) if sd > 0 else 0.0, "equity": eq}
