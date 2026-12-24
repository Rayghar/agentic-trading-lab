"""Nasdaq futures 30-minute opening-range breakout (ORB) paper engine.

PAPER ONLY — NO REAL ORDERS

Simulated fills on real Yahoo Finance intraday bars (NQ=F by default).
No broker connection, no order routing.

Strategy (from the @thatonequant TikTok, settings as stated there):
  * Opening range = high/low of 09:30-10:00 America/New_York.
  * First breakout of the day: long above the range high, short below the
    range low (stop-entry at the level, or at the open if the bar gaps past).
  * One trade per day, both directions allowed. No filter (none was given).
  * Flat at the open of the 14:30 ET bar at the latest (earlier if the
    session ends early, e.g. a holiday half-day).
  * If stop and target are both touched in the same bar, assume the stop.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, asdict
from datetime import datetime, time, timedelta
from typing import Any, Iterable
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
PAPER_BANNER = "PAPER ONLY — NO REAL ORDERS"

RTH_OPEN = time(9, 30)
RANGE_END = time(10, 0)   # first bar that may break out
FLAT_BY = time(14, 30)    # exit at the open of this bar (or earlier)
TICK = 0.25


@dataclass(frozen=True)
class ContractSpec:
    symbol: str
    point_value: float
    commission_rt: float = 2.50  # $ per contract, round trip
    slippage_ticks: int = 1      # per side
    tick: float = TICK


CONTRACTS: dict[str, ContractSpec] = {
    "NQ": ContractSpec("NQ=F", 20.0),
    "MNQ": ContractSpec("MNQ=F", 2.0),
}


@dataclass(frozen=True)
class Variant:
    key: str
    label: str
    stop_range_mult: float | None   # stop distance = mult * range; None = opposite side of range
    target_mode: str                # "stop_mult" (mult * stop distance) | "range_mult" (mult * range)
    target_mult: float


VARIANTS: dict[str, Variant] = {
    "primary": Variant(
        "primary",
        "stop 2x range, target 2.5x stop (=5x range) [stated settings, default]",
        2.0, "stop_mult", 2.5,
    ),
    "alt_target": Variant(
        "alt_target",
        "stop 2x range, target 2.5x range [alternative reading]",
        2.0, "range_mult", 2.5,
    ),
    "example": Variant(
        "example",
        "stop at opposite side of range, target 2x range [transcript example]",
        None, "range_mult", 2.0,
    ),
}
DEFAULT_VARIANT = "primary"


@dataclass
class IntraBar:
    ts: datetime  # tz-aware, America/New_York
    open: float
    high: float
    low: float
    close: float


@dataclass
class DayTrade:
    date: str
    side: str
    contract: str
    contracts: int
    point_value: float
    range_high: float
    range_low: float
    range_size: float
    entry_time: str
    entry_price: float
    stop_price: float
    target_price: float
    exit_time: str
    exit_price: float
    exit_reason: str
    stop_points: float
    risk_dollars: float
    gross_pnl: float
    commission: float
    slippage_cost: float
    net_pnl: float
    r_multiple: float
    equity_after: float
    open_at_end: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class OrbResult:
    variant: str
    initial_cash: float
    final_equity: float
    trades: list[DayTrade] = field(default_factory=list)
    daily_equity: list[tuple[str, float]] = field(default_factory=list)
    skipped: list[dict[str, str]] = field(default_factory=list)
    rejected: list[dict[str, str]] = field(default_factory=list)
    days: list[str] = field(default_factory=list)
    open_position: dict[str, Any] | None = None
    metrics: dict[str, float] = field(default_factory=dict)


# ---------------------------------------------------------------- data


def fetch_intraday(symbol: str = "NQ=F", period: str = "60d", interval: str = "5m") -> list[IntraBar]:
    """Fetch tz-aware intraday bars from Yahoo via yfinance (market data only)."""

    try:
        import yfinance as yf  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError('yfinance is not installed. pip install -e ".[live]"') from exc
    hist = yf.Ticker(symbol).history(period=period, interval=interval, auto_adjust=False, prepost=False)
    bars: list[IntraBar] = []
    if hist is None or len(hist) == 0:
        return bars
    idx = hist.index
    if getattr(idx, "tz", None) is None:
        idx = idx.tz_localize("UTC")
    idx = idx.tz_convert(ET)
    for ts, row in zip(idx, hist.itertuples(index=False)):
        o, h, l, c = float(row.Open), float(row.High), float(row.Low), float(row.Close)
        if any(math.isnan(v) for v in (o, h, l, c)):
            continue
        bars.append(IntraBar(ts.to_pydatetime(), o, h, l, c))
    bars.sort(key=lambda b: b.ts)
    return bars


def group_rth_days(bars: Iterable[IntraBar]) -> dict[str, list[IntraBar]]:
    days: dict[str, list[IntraBar]] = {}
    for b in bars:
        t = b.ts.timetz().replace(tzinfo=None)
        if t < RTH_OPEN or t >= time(16, 0):
            continue
        days.setdefault(b.ts.date().isoformat(), []).append(b)
    return days


# ---------------------------------------------------------------- simulation


def _levels(variant: Variant, side: str, entry: float, rh: float, rl: float) -> tuple[float, float, float]:
    rng = rh - rl
    if variant.stop_range_mult is None:
        stop = rl if side == "long" else rh
        stop_dist = abs(entry - stop)
    else:
        stop_dist = variant.stop_range_mult * rng
        stop = entry - stop_dist if side == "long" else entry + stop_dist
    if variant.target_mode == "stop_mult":
        tgt_dist = variant.target_mult * stop_dist
    else:
        tgt_dist = variant.target_mult * rng
    target = entry + tgt_dist if side == "long" else entry - tgt_dist
    return stop, target, stop_dist


def _size(
    equity: float,
    risk_pct: float,
    stop_dist: float,
    prefer: str,
    allow_micro_fallback: bool,
) -> tuple[ContractSpec | None, int, float]:
    """Integer contracts so that loss at stop incl. exit slippage + commission <= risk_pct*equity."""

    budget = equity * risk_pct
    order = [prefer] + (["MNQ"] if prefer == "NQ" and allow_micro_fallback else [])
    for name in order:
        spec = CONTRACTS[name]
        per = (stop_dist + spec.slippage_ticks * spec.tick) * spec.point_value + spec.commission_rt
        n = int(math.floor(budget / per)) if per > 0 else 0
        if n >= 1:
            return spec, n, per * n
    return None, 0, 0.0


def _day_in_progress(date: str, bars: list[IntraBar], now: datetime | None, bar_minutes: int) -> bool:
    """True if the day is today (ET) and the last bar ends before 14:30 ET."""

    if now is None or not bars:
        return False
    now_et = now.astimezone(ET)
    if now_et.date().isoformat() != date:
        return False
    last_end = (bars[-1].ts + timedelta(minutes=bar_minutes)).timetz().replace(tzinfo=None)
    return last_end < FLAT_BY


def simulate_day(
    date: str,
    bars: list[IntraBar],
    variant: Variant,
    equity: float,
    *,
    risk_pct: float,
    prefer: str,
    allow_micro_fallback: bool,
    now: datetime | None = None,
    bar_minutes: int = 5,
) -> tuple[DayTrade | None, str | None]:
    """Simulate one RTH day. Returns (trade or None, skip/reject reason or None)."""

    def t_of(b: IntraBar) -> time:
        return b.ts.timetz().replace(tzinfo=None)

    rng_bars = [b for b in bars if RTH_OPEN <= t_of(b) < RANGE_END]
    expected = 30 // bar_minutes
    if len(rng_bars) < expected:
        return None, "incomplete_opening_range"
    rh = max(b.high for b in rng_bars)
    rl = min(b.low for b in rng_bars)
    rng = rh - rl
    if rng <= 0:
        return None, "zero_range"

    after = [b for b in bars if t_of(b) >= RANGE_END]
    trade_bars = [b for b in after if t_of(b) < FLAT_BY]
    flat_bars = [b for b in after if t_of(b) >= FLAT_BY]

    side: str | None = None
    entry_raw: float | None = None
    entry_idx: int | None = None
    for i, b in enumerate(trade_bars):
        up = b.high > rh
        dn = b.low < rl
        if up and dn:
            if b.open > rh:
                side, entry_raw = "long", b.open
            elif b.open < rl:
                side, entry_raw = "short", b.open
            else:
                return None, "ambiguous_both_sides_same_bar"
        elif up:
            side, entry_raw = "long", (b.open if b.open > rh else rh)
        elif dn:
            side, entry_raw = "short", (b.open if b.open < rl else rl)
        if side:
            entry_idx = i
            break
    if side is None:
        if not flat_bars and _day_in_progress(date, bars, now, bar_minutes):
            return None, "pending_no_breakout_yet"
        return None, "no_breakout"

    assert entry_raw is not None and entry_idx is not None
    stop, target, stop_dist = _levels(variant, side, entry_raw, rh, rl)
    spec, n, risk_dollars = _size(equity, risk_pct, stop_dist, prefer, allow_micro_fallback)
    if spec is None:
        return None, "risk_reject_zero_contracts"
    slip = spec.slippage_ticks * spec.tick
    entry = entry_raw + slip if side == "long" else entry_raw - slip

    exit_raw: float | None = None
    exit_reason: str | None = None
    exit_time: datetime | None = None
    open_at_end = False
    for b in trade_bars[entry_idx:]:
        if side == "long":
            hit_stop = b.low <= stop
            hit_tgt = b.high >= target
        else:
            hit_stop = b.high >= stop
            hit_tgt = b.low <= target
        if hit_stop:  # includes "both hit" -> stop (conservative)
            if side == "long":
                exit_raw = b.open if b.open < stop else stop
            else:
                exit_raw = b.open if b.open > stop else stop
            exit_reason = "stop_same_bar_as_target" if hit_tgt else "stop"
        elif hit_tgt:
            if side == "long":
                exit_raw = b.open if b.open > target else target
            else:
                exit_raw = b.open if b.open < target else target
            exit_reason = "target"
        if exit_reason:
            exit_time = b.ts
            break
    if exit_reason is None:
        if flat_bars:
            fb = flat_bars[0]
            exit_raw, exit_reason, exit_time = fb.open, "time_exit_1430", fb.ts
        else:
            last = trade_bars[-1] if trade_bars else rng_bars[-1]
            exit_time = last.ts
            if _day_in_progress(date, bars, now, bar_minutes):
                exit_raw, exit_reason = last.close, "open_marked_to_market"
                open_at_end = True
            else:
                exit_raw, exit_reason = last.close, "session_end_early_close"

    assert exit_raw is not None and exit_time is not None and exit_reason is not None
    exit = exit_raw if open_at_end else (exit_raw - slip if side == "long" else exit_raw + slip)
    direction = 1.0 if side == "long" else -1.0
    gross = direction * (exit_raw - entry_raw) * spec.point_value * n
    slip_cost = (abs(entry - entry_raw) + abs(exit - exit_raw)) * spec.point_value * n
    commission = spec.commission_rt * n * (0.5 if open_at_end else 1.0)
    net = direction * (exit - entry) * spec.point_value * n - commission
    r_mult = net / risk_dollars if risk_dollars > 0 else 0.0
    eb = trade_bars[entry_idx]
    return DayTrade(
        date=date,
        side=side,
        contract=spec.symbol,
        contracts=n,
        point_value=spec.point_value,
        range_high=rh,
        range_low=rl,
        range_size=rng,
        entry_time=eb.ts.isoformat(),
        entry_price=entry,
        stop_price=stop,
        target_price=target,
        exit_time=exit_time.isoformat(),
        exit_price=exit,
        exit_reason=exit_reason,
        stop_points=stop_dist,
        risk_dollars=risk_dollars,
        gross_pnl=gross,
        commission=commission,
        slippage_cost=slip_cost,
        net_pnl=net,
        r_multiple=r_mult,
        equity_after=equity + net,
        open_at_end=open_at_end,
    ), None


def run_orb(
    bars: list[IntraBar],
    variant_key: str = DEFAULT_VARIANT,
    *,
    initial_cash: float = 100_000.0,
    risk_pct: float = 0.01,
    prefer: str = "NQ",
    allow_micro_fallback: bool = True,
    now: datetime | None = None,
    bar_minutes: int = 5,
) -> OrbResult:
    variant = VARIANTS[variant_key]
    days = group_rth_days(bars)
    res = OrbResult(variant=variant_key, initial_cash=initial_cash, final_equity=initial_cash)
    equity = initial_cash
    for date in sorted(days):
        res.days.append(date)
        trade, reason = simulate_day(
            date, days[date], variant, equity,
            risk_pct=risk_pct, prefer=prefer, allow_micro_fallback=allow_micro_fallback,
            now=now, bar_minutes=bar_minutes,
        )
        if trade is not None:
            equity = trade.equity_after
            res.trades.append(trade)
            if trade.open_at_end:
                res.open_position = {
                    "symbol": trade.contract,
                    "contracts": trade.contracts if trade.side == "long" else -trade.contracts,
                    "side": trade.side,
                    "entry_price": trade.entry_price,
                    "stop_price": trade.stop_price,
                    "target_price": trade.target_price,
                    "marked_at": trade.exit_time,
                    "mark_price": trade.exit_price,
                }
        elif reason and reason.startswith("risk_reject"):
            res.rejected.append({"date": date, "reason": reason})
        elif reason and reason != "no_breakout":
            res.skipped.append({"date": date, "reason": reason})
        res.daily_equity.append((date, equity))
    res.final_equity = equity
    res.metrics = compute_orb_metrics(res)
    return res


# ---------------------------------------------------------------- metrics


def compute_orb_metrics(res: OrbResult) -> dict[str, float]:
    closed = [t for t in res.trades if not t.open_at_end]
    eq = [res.initial_cash] + [v for _, v in res.daily_equity]
    peak = eq[0]
    mdd = 0.0
    for v in eq:
        peak = max(peak, v)
        mdd = max(mdd, (peak - v) / peak if peak > 0 else 0.0)
    rets = [(b - a) / a for a, b in zip(eq, eq[1:]) if a]
    if len(rets) >= 2:
        mean = sum(rets) / len(rets)
        sd = math.sqrt(sum((r - mean) ** 2 for r in rets) / (len(rets) - 1))
        sharpe = (mean / sd) * math.sqrt(252) if sd > 0 else 0.0
    else:
        sharpe = 0.0
    wins = [t.net_pnl for t in closed if t.net_pnl > 0]
    losses = [t.net_pnl for t in closed if t.net_pnl <= 0]
    gp, gl = sum(wins), -sum(losses)
    pf = (gp / gl) if gl > 0 else (float("inf") if gp > 0 else 0.0)
    n = len(closed)
    return {
        "trades": float(n),
        "wins": float(len(wins)),
        "losses": float(len(losses)),
        "win_rate": (len(wins) / n) if n else 0.0,
        "net_pnl": res.final_equity - res.initial_cash,
        "total_return": (res.final_equity - res.initial_cash) / res.initial_cash,
        "final_equity": res.final_equity,
        "max_drawdown": mdd,
        "profit_factor": pf,
        "sharpe": sharpe,
        "avg_r": (sum(t.r_multiple for t in closed) / n) if n else 0.0,
        "long_trades": float(sum(1 for t in closed if t.side == "long")),
        "short_trades": float(sum(1 for t in closed if t.side == "short")),
        "trading_days": float(len(res.days)),
        "commission_total": sum(t.commission for t in res.trades),
        "slippage_total": sum(t.slippage_cost for t in res.trades),
    }


def buy_and_hold(bars: list[IntraBar], initial_cash: float = 100_000.0) -> dict[str, Any]:
    """Buy at the first RTH open of the window, hold to the last RTH close.

    Reports the index price return, the same % applied to initial_cash,
    and the dollar P&L of holding 1 NQ contract ($20/pt).
    """

    days = group_rth_days(bars)
    if not days:
        return {}
    keys = sorted(days)
    first_open = days[keys[0]][0].open
    closes = [(d, days[d][-1].close) for d in keys]
    curve = [initial_cash * c / first_open for _, c in closes]
    peak, mdd = curve[0], 0.0
    for v in curve:
        peak = max(peak, v)
        mdd = max(mdd, (peak - v) / peak)
    eq = [initial_cash] + curve
    rets = [(b - a) / a for a, b in zip(eq, eq[1:])]
    if len(rets) >= 2:
        mean = sum(rets) / len(rets)
        sd = math.sqrt(sum((r - mean) ** 2 for r in rets) / (len(rets) - 1))
        sharpe = (mean / sd) * math.sqrt(252) if sd > 0 else 0.0
    else:
        sharpe = 0.0
    last_close = closes[-1][1]
    return {
        "start_date": keys[0],
        "end_date": keys[-1],
        "first_open": first_open,
        "last_close": last_close,
        "total_return": last_close / first_open - 1.0,
        "final_equity_pct_scaled": initial_cash * last_close / first_open,
        "one_nq_contract_pnl": (last_close - first_open) * CONTRACTS["NQ"].point_value,
        "max_drawdown": mdd,
        "sharpe": sharpe,
    }
