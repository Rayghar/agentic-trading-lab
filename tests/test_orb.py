"""Tests for the Nasdaq ORB paper engine (offline, synthetic bars)."""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from agentic_trading_lab.engine.orb import IntraBar, run_orb

ET = ZoneInfo("America/New_York")


def day(date: str, path: list[tuple[float, float, float, float]], start_hour=9, start_min=30):
    base = datetime.fromisoformat(date).replace(hour=start_hour, minute=start_min, tzinfo=ET)
    return [IntraBar(base + timedelta(minutes=5 * i), *ohlc) for i, ohlc in enumerate(path)]


# Opening range 09:30-09:55: high 110, low 100 (range 10). Then flat until a breakout.
RANGE = [(105, 110, 100, 105)] * 6


def flat(n, px=105):
    return [(px, px + 1, px - 1, px)] * n


def test_long_breakout_time_exit_primary():
    bars = day("2026-12-01", RANGE + [(105, 111, 104, 110)] + flat(52, 112) + [(112, 113, 111, 112)] * 6)
    res = run_orb(bars, "primary")
    assert len(res.trades) == 1
    t = res.trades[0]
    assert t.side == "long"
    assert t.exit_reason == "time_exit_1430"
    assert t.entry_price == 110.25          # range high + 1 tick
    assert t.stop_price == 90.0             # 110 - 2*10 (levels from raw entry 110)
    assert t.target_price == 160.0          # 110 + 2.5*20
    # stop 20 pts * $2 MNQ + slippage + commission > $1000? no: ~ $43 -> MNQ used? NQ: 20*20=400 -> 2 NQ
    assert t.contract == "NQ=F" and t.contracts == 2


def test_stop_assumed_when_both_hit_same_bar():
    bars = day("2026-12-01", RANGE + [(105, 111, 104, 110), (110, 125, 89, 100)] + flat(50))
    res = run_orb(bars, "example")  # target 130? example: stop 100, target 110+20=130 -> 125 not target
    t = res.trades[0]
    assert t.exit_reason == "stop"
    bars2 = day("2026-12-01", RANGE + [(105, 111, 104, 110), (110, 131, 99, 100)] + flat(50))
    t2 = run_orb(bars2, "example").trades[0]
    assert t2.exit_reason == "stop_same_bar_as_target"
    assert t2.exit_price == 99.75


def test_short_breakout_and_target_alt():
    # alt_target: stop 2x range (20), target 2.5x range (25)
    bars = day("2026-12-01", RANGE + [(105, 106, 99, 100), (100, 101, 74, 75)] + flat(50, 80))
    t = run_orb(bars, "alt_target").trades[0]
    assert t.side == "short"
    assert t.stop_price == 120.0
    assert t.target_price == 75.0
    assert t.exit_reason == "target"
    assert t.exit_price == 75.25


def test_risk_reject_when_one_micro_exceeds_cap():
    wide = [(105, 900, 100, 105)] + [(105, 110, 100, 105)] * 5  # range 800 -> stop 1600 pts
    bars = day("2026-12-01", wide + [(105, 901, 104, 900)] + flat(52, 905))
    res = run_orb(bars, "primary")
    assert res.trades == []
    assert res.rejected and res.rejected[0]["reason"] == "risk_reject_zero_contracts"


def test_dst_and_timezone_handling():
    # Bars given in UTC must be converted by the fetcher; here bars are ET already.
    bars = day("2026-10-20", RANGE + [(105, 111, 104, 110)] + flat(52, 112) + [(112, 113, 111, 112)] * 6)
    bars += day("2026-12-01", RANGE + [(105, 111, 104, 110)] + flat(52, 112) + [(112, 113, 111, 112)] * 6)
    res = run_orb(bars, "primary")
    assert [t.date for t in res.trades] == ["2026-10-20", "2026-12-01"]
    assert all(t.entry_time[11:16] == "10:00" for t in res.trades)
