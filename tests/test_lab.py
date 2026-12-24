"""Offline tests for the strategy lab (synthetic bars only)."""

from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pytest

from agentic_trading_lab.lab import primitives as P
from agentic_trading_lab.lab import robustness as rb
from agentic_trading_lab.lab.books import build_book, save
from agentic_trading_lab.lab.sim import INSTRUMENTS, Order, account, simulate
from agentic_trading_lab.lab.strategies import STRATEGIES, Ctx

NQ = INSTRUMENTS["NQ"]


def series(rows, start="2025-03-03T09:30", minutes=5):
    t0 = datetime.fromisoformat(start).replace(tzinfo=P.ET)
    ts = [t0 + timedelta(minutes=minutes * i) for i in range(len(rows))]
    return P.Series(ts, *zip(*rows), minutes=minutes)


def walk(n, minutes, seed=1):
    rng = np.random.default_rng(seed)
    c = 20000 + np.cumsum(rng.normal(0, 25, n))
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) + rng.exponential(10, n)
    l = np.minimum(o, c) - rng.exponential(10, n)
    return series(list(zip(o, h, l, c)), "2025-03-02T18:00", minutes)


def test_trading_day_and_dst():
    for month in (1, 7):  # EST and EDT give the same local session minutes
        ts = datetime(2025, month, 6, 20, 0, tzinfo=P.ET)
        assert P.tm_of(ts) == P.ASIA[0]
        assert P.trading_day(ts).day == 7
    assert P.tm_of(datetime.fromisoformat("2025-07-07T13:30+00:00")) == 990  # 09:30 ET


def test_4h_anchor_and_forming_bar_not_closed():
    s = series([(1, 2, 0.5, 1.5)] * 6, "2025-03-02T17:00", 60)
    h4 = P.to_4h(s)
    assert [t.hour for t in h4.ts] == [17, 21]
    assert h4.end[1] - h4.ts[1].timestamp() == 4 * 3600  # not the last source bar


def test_fvg_order_block_inversion():
    s = series([(10, 11, 9, 10), (10, 10.5, 8, 9), (9, 14, 9, 13), (13, 15, 12, 14), (14, 14, 9, 9.5)])
    assert P.fvg(s, 3) == (1, 10.5, 12.0)
    assert P.order_block(s, 3, 1) == 1
    assert P.inversion(s, 3) == (4, -1, 10.5, 12.0)


def test_swings_sweep_ote_and_session_range():
    s = series([(5, 6, 4, 5), (5, 7, 4.5, 6), (6, 9, 5, 7), (7, 8, 3, 4), (4, 5, 2, 4.5), (4.5, 6, 4, 5)])
    highs, lows = P.swings(s, 2)
    assert highs == [2] and lows == []
    assert P.sweeps(s, 4, 3.0, 1) and not P.sweeps(s, 3, 3.5, -1)
    assert P.ote_level(100, 200, 1) == pytest.approx(129.5)
    assert P.ote_level(100, 200, -1) == pytest.approx(170.5)
    assert P.session_range(s, list(range(6)), 990, 1000) == (7.0, 4.0, 1)


def test_stop_assumed_first_and_no_target_on_fill_bar():
    s = series([(100, 101, 99, 100), (100, 130, 99, 120), (120, 125, 80, 100)])
    order = Order(0, 1, 100, 90, 120, 2, 2)
    (t,) = simulate(s, [order], NQ)
    assert (t.fill, t.exit, t.reason) == (1, 2, "stop")  # fill-bar 130 high ignored
    assert t.r < -0.9


def test_sizing_risks_one_percent():
    s = series([(100, 101, 99, 100), (100, 100, 99, 100), (100, 100, 40, 50)])
    trades = simulate(s, [Order(0, 1, 100, 50, 200, 2, 2)], NQ)
    a = account(s, trades, NQ)
    assert -1000 <= a["net_pnl"] <= -850


@pytest.mark.parametrize("strategy", STRATEGIES, ids=lambda s: s.key)
def test_no_lookahead(strategy):
    minutes = {"5m": 5, "15m": 15, "1h": 60}[strategy.interval]
    s = walk(2500, minutes, seed=3)
    htf = s if minutes == 60 else P.resample(s, lambda i: (s.day[i], s.tm[i] // 60), 60)
    n = 1800
    part = P.Series(s.ts[:n], s.o[:n], s.h[:n], s.l[:n], s.c[:n], minutes)
    keep = int((htf.end <= part.end[-1]).sum())
    cut = P.Series(htf.ts[:keep], htf.o[:keep], htf.h[:keep], htf.l[:keep], htf.c[:keep], 60)
    cut.end = htf.end[:keep]
    inst = strategy.instruments[0]
    full_ctx, part_ctx = Ctx(s, htf, inst), Ctx(part, cut, inst)
    for p in strategy.variants()[:3]:
        key = lambda o: (o.signal, o.side, round(o.entry, 6), round(o.stop, 6), round(o.target, 6))
        a = {key(o) for o in strategy.fn(full_ctx, p) if o.signal < n - 100}
        b = {key(o) for o in strategy.fn(part_ctx, p) if o.signal < n - 100}
        assert a == b


def test_pbo_luck_dsr():
    rng = np.random.default_rng(0)
    noise = rng.normal(0, 0.01, (500, 12))
    edge = noise.copy()
    edge[:, 0] += 0.006
    assert rb.pbo_cscv(edge) < 0.05 < rb.pbo_cscv(noise)
    assert rb.pbo_cscv(np.ones((100, 3))) is None
    assert rb.luck_percentile(5, [1, 2, 3, 4]) == 100
    var = 1 / 500
    assert rb.deflated_sharpe(edge[:, 0], 100, var) > 0.95
    assert rb.deflated_sharpe(noise[:, 1], 100, var) < 0.5


def test_book_roundtrip(tmp_path):
    s = walk(3000, 60)
    spec = {"id": "S09-NQ", "strategy": "S09", "instrument": "NQ", "promoted_on": "2025-05-01",
            "params": {"ratio": 0.705, "trend": False, "n": 2, "r": 2}}
    book = build_book(spec, s, s)
    assert book["banner"].startswith("PAPER ONLY")
    assert book["equity"] == pytest.approx(100_000 + sum(t["pnl"] for t in book["trades"]), abs=1)
    assert save(book, tmp_path).exists()
