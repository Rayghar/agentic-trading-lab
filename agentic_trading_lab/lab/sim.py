"""Limit-order simulator, sizing, costs and metrics (paper only).

Fill rules: an order is live from the bar after its signal. A limit fills when
price trades to it (at the open if the bar gaps through). Stop is assumed first
when stop and target sit in the same bar; no target on the fill bar.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from agentic_trading_lab.lab.primitives import Series

RISK_PCT = 0.01
MAX_LEVERAGE = 30.0
MAX_TRADES_PER_DAY = 2
CASH = 100_000.0


@dataclass(frozen=True)
class Instrument:
    key: str
    symbol: str
    point_value: float  # $ per 1.0 price move per unit
    lot: int            # smallest tradable unit count
    cost: float         # round-trip spread + slippage + commission, price units


INSTRUMENTS = {
    i.key: i
    for i in (
        Instrument("EURUSD", "EURUSD=X", 1.0, 1000, 0.00010),  # 1.0 pip all-in
        Instrument("GBPUSD", "GBPUSD=X", 1.0, 1000, 0.00014),  # 1.4 pip all-in
        Instrument("GOLD", "GC=F", 10.0, 1, 0.35),             # MGC: 1 tick/side + $1.50
        Instrument("NQ", "NQ=F", 2.0, 1, 1.75),                # MNQ: 1 tick/side + $2.50
        Instrument("ES", "ES=F", 5.0, 1, 1.00),                # MES: 1 tick/side + $2.50
    )
}


@dataclass
class Order:
    signal: int       # bar whose close produced the order
    side: int         # +1 long, -1 short
    entry: float
    stop: float
    target: float
    expiry: int       # last bar that may fill
    exit_by: int      # exit at this bar's close at the latest
    start: int = 0    # first bar allowed to fill (0 = signal + 1)


@dataclass
class Trade:
    fill: int
    exit: int
    side: int
    entry: float
    stop: float
    target: float
    exit_price: float
    reason: str
    r: float          # net result in units of initial risk (incl. costs)
    exit_by: int


def walk_exit(s: Series, side: int, fill: int, stop: float, target: float, exit_by: int) -> tuple[int, float, str]:
    """Vectorised exit search from the fill bar."""
    end = min(exit_by, len(s) - 1)
    lo, hi = s.l[fill : end + 1], s.h[fill : end + 1]
    stopped = lo <= stop if side == 1 else hi >= stop
    hit = hi >= target if side == 1 else lo <= target
    hit = hit.copy()
    hit[0] = False
    any_ = stopped | hit
    if any_.any():
        k = int(np.argmax(any_))
        i = fill + k
        if stopped[k]:
            px = stop if k == 0 else (min(stop, s.o[i]) if side == 1 else max(stop, s.o[i]))
            return i, float(px), "stop"
        return i, float(target), "target"
    return end, float(s.c[end]), "time" if end == exit_by else "open"


def net_r(side: int, entry: float, exit_price: float, stop: float, cost: float) -> float:
    return (side * (exit_price - entry) - cost) / (abs(entry - stop) + cost)


def try_fill(s: Series, o: Order, inst: Instrument) -> Trade | None:
    risk = (o.entry - o.stop) * o.side
    if risk < 3 * inst.cost or (o.target - o.entry) * o.side <= 0:
        return None
    first = max(o.signal + 1, o.start)
    for i in range(first, min(o.expiry, o.exit_by, len(s) - 1) + 1):
        if (o.side == 1 and s.l[i] <= o.entry) or (o.side == -1 and s.h[i] >= o.entry):
            entry = min(o.entry, s.o[i]) if o.side == 1 else max(o.entry, s.o[i])
            if (entry - o.stop) * o.side < 3 * inst.cost:
                return None  # gapped to/through the stop
            x, px, why = walk_exit(s, o.side, i, o.stop, o.target, o.exit_by)
            return Trade(i, x, o.side, float(entry), o.stop, o.target, px, why,
                         net_r(o.side, entry, px, o.stop, inst.cost), o.exit_by)
    return None


def simulate(s: Series, orders: list[Order], inst: Instrument) -> list[Trade]:
    """One position at a time, at most MAX_TRADES_PER_DAY per trading day."""
    filled = [t for t in (try_fill(s, o, inst) for o in orders) if t]
    filled.sort(key=lambda t: t.fill)
    out: list[Trade] = []
    busy = -1
    per_day: dict = {}
    for t in filled:
        d = s.day[t.fill]
        if t.fill <= busy or per_day.get(d, 0) >= MAX_TRADES_PER_DAY:
            continue
        out.append(t)
        busy = t.exit
        per_day[d] = per_day.get(d, 0) + 1
    return out


def account(s: Series, trades: list[Trade], inst: Instrument, cash: float = CASH, first_day=None) -> dict:
    """Size at 1% risk (whole lots, leverage cap) and compound day by day."""
    days = sorted({d for d in s.day if d.weekday() < 5 and (first_day is None or d >= first_day)})
    by_day: dict = {d: [] for d in days}
    for t in trades:
        d = s.day[t.exit]
        if d in by_day:
            by_day[d].append(t)
    equity = peak = cash
    mdd = 0.0
    rets, rows = [], []
    gross_win = gross_loss = 0.0
    for d in days:
        start = equity
        for t in by_day[d]:
            per = (abs(t.entry - t.stop) + inst.cost) * inst.point_value
            units = math.floor(start * RISK_PCT / per / inst.lot) * inst.lot
            cap = start * MAX_LEVERAGE / (t.entry * inst.point_value)
            units = min(units, math.floor(cap / inst.lot) * inst.lot)
            if units <= 0:
                continue  # one lot already risks more than 1%: skip
            pnl = units * inst.point_value * (t.side * (t.exit_price - t.entry) - inst.cost)
            equity += pnl
            gross_win += max(pnl, 0.0)
            gross_loss += max(-pnl, 0.0)
            rows.append({
                "entry_time": s.ts[t.fill].isoformat(), "exit_time": s.ts[t.exit].isoformat(),
                "side": "long" if t.side == 1 else "short", "units": units,
                "entry": round(t.entry, 5), "stop": round(t.stop, 5), "target": round(t.target, 5),
                "exit": round(t.exit_price, 5), "reason": t.reason, "r": round(t.r, 3), "pnl": round(pnl, 2),
            })
            peak = max(peak, equity)
            mdd = max(mdd, 1 - equity / peak)
        rets.append(equity / start - 1 if start else 0.0)
    r = np.array(rets)
    sd = r.std(ddof=1) if len(r) > 1 else 0.0
    wins = sum(x["pnl"] > 0 for x in rows)
    return {
        "days": days, "returns": r, "trade_rows": rows, "trades": len(rows),
        "win_rate": wins / len(rows) if rows else 0.0,
        "net_pnl": equity - cash, "final_equity": equity, "return": equity / cash - 1,
        "max_drawdown": mdd,
        "profit_factor": gross_win / gross_loss if gross_loss else (math.inf if gross_win else 0.0),
        "sharpe": float(r.mean() / sd * math.sqrt(252)) if sd > 0 else 0.0,
    }
