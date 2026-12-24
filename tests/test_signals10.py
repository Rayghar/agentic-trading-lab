"""Tests for the ten TikTok signals (paper only)."""

import numpy as np
import pandas as pd

from agentic_trading_lab.signals10 import backtest as bt
from agentic_trading_lab.signals10 import signals as sg


def frame(c, spread=0.5):
    c = np.asarray(c, float)
    o = np.r_[c[0], c[:-1]]
    idx = pd.date_range("2024-01-01", periods=len(c), freq="15min", tz="UTC")
    return pd.DataFrame({"o": o, "h": np.maximum(o, c) + spread, "l": np.minimum(o, c) - spread, "c": c}, index=idx)


def test_golden_cross_directions():
    c = np.r_[np.linspace(100, 80, 250), np.linspace(80, 130, 250), np.linspace(130, 70, 250)]
    df = frame(c)
    s = sg.golden_cross(*(df[k].to_numpy() for k in "ohlc"))
    assert (s == 1).sum() >= 1 and (s == -1).sum() >= 1
    first_up = np.flatnonzero(s == 1)[0]
    assert 250 < first_up < 500


def test_rsi_and_bollinger_fade():
    rng = np.random.default_rng(0)
    c = 100 + np.cumsum(rng.normal(0, 1, 3000))
    df = frame(c)
    o, h, l, cc = (df[k].to_numpy() for k in "ohlc")
    r = sg.rsi(cc)
    s = sg.rsi_signal(o, h, l, cc)
    ups = np.flatnonzero(s == 1)
    assert len(ups) > 0 and np.all(r[ups] < 30)
    m = sg.sma(cc, 20)
    sd = pd.Series(cc).rolling(20).std(ddof=0).to_numpy()
    b = sg.bollinger(o, h, l, cc)
    dn = np.flatnonzero(b == 1)
    assert len(dn) > 0 and np.all(cc[dn] < (m - 2 * sd)[dn])


def test_support_resistance_first_touch_only():
    # day 1 ranges 99..101; day 2 dips to the prior low once, bounces, dips again
    idx = pd.date_range("2024-01-01", periods=192, freq="15min", tz="UTC")
    c = np.full(192, 100.0)
    df = pd.DataFrame({"o": c, "h": c + 1, "l": c - 1, "c": c}, index=idx)
    df.iloc[96:, df.columns.get_loc("h")] = 100.5  # day 2 stays below yesterday's high
    df.iloc[96:, df.columns.get_loc("l")] = 99.5   # and above yesterday's low unless set below
    df.iloc[100, df.columns.get_loc("l")] = 98.5
    df.iloc[120, df.columns.get_loc("l")] = 98.0
    s = sg.support_resistance(idx, *(df[k].to_numpy() for k in "ohlc"))
    assert s[100] == 1
    assert s[120] == 0
    assert (s[:96] == 0).all()


def test_liquidity_sweep_close_back():
    idx = pd.date_range("2024-01-01", periods=192, freq="15min", tz="UTC")
    c = np.full(192, 100.0)
    df = pd.DataFrame({"o": c, "h": c + 1, "l": c - 1, "c": c}, index=idx)
    df.iloc[96:, df.columns.get_loc("h")] = 100.5
    df.iloc[96:, df.columns.get_loc("l")] = 99.5
    df.iloc[110, df.columns.get_loc("l")] = 98.0   # takes yesterday's low (99) and closes back at 100
    df.iloc[130, df.columns.get_loc("h")] = 102.0  # takes yesterday's high and closes back
    df.iloc[131, df.columns.get_loc("h")] = 102.5
    s = sg.liquidity_sweep(idx, *(df[k].to_numpy() for k in "ohlc"))
    assert s[110] == 1
    assert s[130] == -1
    assert s[131] == -1  # closed back inside, went out again: a new excursion


def test_fvg_return_to_gap():
    o = [10, 10.2, 12, 12.3, 12.2, 11.6]
    h = [10.5, 11.9, 12.5, 12.6, 12.4, 11.9]
    l = [9.5, 10, 11.5, 11.8, 11.7, 11.0]
    c = [10, 10.8, 12.3, 12.2, 11.9, 11.4]
    s = sg.fvg_signal(np.array(o, float), np.array(h, float), np.array(l, float), np.array(c, float))
    # bullish gap between candle 0 high 10.5 and candle 2 low 11.5; candle 5 trades back into it
    assert s[5] == 1
    assert (s[:5] == 0).all()


def test_event_study_and_hold_bars():
    c = np.array([100, 101, 102, 101, 103, 104], float)
    sig = np.array([1, 0, -1, 0, 0, 0])
    ev = bt.event_study(sig, c, 2)
    assert ev["signals"] == 2 and ev["hit"] == 0.5
    assert bt.hold_bars(240, 30) == 1 and bt.hold_bars(15, 120) == 8


def test_simulation_costs_and_risk_cap():
    rng = np.random.default_rng(1)
    c = 100 + np.cumsum(rng.normal(0, 0.5, 2000))
    df = frame(c)
    o, h, l, cc = (df[k].to_numpy() for k in "ohlc")
    a = bt.atr(h, l, cc)
    sig = np.zeros(len(c), int)
    sig[::20] = 1
    tr = bt.simulate(sig, o, h, l, cc, 8, a)
    assert len(tr[0]) > 10
    assert np.all(tr[1] >= tr[0])
    assert np.all(tr[0][1:] > tr[1][:-1])  # one position at a time
    days = pd.date_range(df.index[0].floor("D"), df.index[-1].floor("D"), freq="D", tz="UTC")
    ac = bt.account(tr, a[tr[0] - 1], df.index, days)
    free = bt.simulate(np.zeros(len(c), int), o, h, l, cc, 8, a)
    assert len(free[0]) == 0
    assert ac["trades"] == len(tr[0])
    assert ac["max_dd"] >= 0
