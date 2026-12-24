"""CLI: Nasdaq futures 30-min opening-range breakout (ORB) paper book.

PAPER ONLY — NO REAL ORDERS

    python -m agentic_trading_lab.trade_paper_orb

Re-simulates the rolling Yahoo intraday window (default NQ=F, 5m bars, 60d)
from the book's initial cash ($100k), for the default variant and the two
alternative stop/target readings, and writes data/paper_account_orb.json plus
PAPER_ORB_RUN.txt. Designed for a weekday routine around 9:00 PM WAT (after
the 14:30 ET / 20:30 WAT flat-by time). Never places broker orders.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from zoneinfo import ZoneInfo

from agentic_trading_lab.engine.orb import (
    CONTRACTS,
    DEFAULT_VARIANT,
    PAPER_BANNER,
    VARIANTS,
    IntraBar,
    OrbResult,
    buy_and_hold,
    fetch_intraday,
    group_rth_days,
)

_PACKAGE_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ORB_ACCOUNT_PATH = _PACKAGE_ROOT / "data" / "paper_account_orb.json"
DEFAULT_ORB_REPORT_PATH = _PACKAGE_ROOT / "PAPER_ORB_RUN.txt"
LAGOS = ZoneInfo("Africa/Lagos")
SYMBOL_FALLBACKS = ("NQ=F", "MNQ=F", "QQQ")

Fetcher = Callable[..., list[IntraBar]]


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _clean(value: Any) -> Any:
    if isinstance(value, float):
        if math.isinf(value):
            return "inf"
        if math.isnan(value):
            return None
        return float(value)
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    if hasattr(value, "item"):
        return _clean(value.item())
    return value


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m agentic_trading_lab.trade_paper_orb",
        description="Re-simulate the Nasdaq ORB paper book on Yahoo intraday bars. " + PAPER_BANNER,
    )
    p.add_argument("--account", default=str(DEFAULT_ORB_ACCOUNT_PATH))
    p.add_argument("--report", default=str(DEFAULT_ORB_REPORT_PATH), help="Text report path ('' to skip)")
    p.add_argument("--symbol", default=None, help="Yahoo symbol (default NQ=F, fallback MNQ=F, QQQ)")
    p.add_argument("--period", default="60d")
    p.add_argument("--interval", default="5m", choices=["1m", "2m", "5m", "15m"])
    p.add_argument("--variant", default=DEFAULT_VARIANT, choices=sorted(VARIANTS))
    p.add_argument("--cash", type=float, default=None, help="Initial cash (default account initial_cash or 100000)")
    p.add_argument("--risk-pct", type=float, default=0.01, help="Max risk per trade as fraction of equity (<= 0.01)")
    p.add_argument("--contract", default="NQ", choices=["NQ", "MNQ"], help="Preferred contract for sizing")
    p.add_argument("--no-micro-fallback", action="store_true", help="Do not fall back to MNQ when NQ rounds to 0")
    return p


def _load_existing(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        raw = json.load(fh)
    return raw if isinstance(raw, dict) else {}


def _save(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(_clean(payload), fh, indent=2)
        fh.write("\n")
    tmp.replace(path)


def _fmt_money(x: float) -> str:
    return f"${x:,.2f}"


def _fmt_pf(x: float) -> str:
    return "inf" if math.isinf(x) else f"{x:.2f}"


def variant_summary(res: OrbResult) -> dict[str, Any]:
    m = res.metrics
    return {
        "variant": res.variant,
        "label": VARIANTS[res.variant].label,
        "trades": int(m["trades"]),
        "wins": int(m["wins"]),
        "losses": int(m["losses"]),
        "win_rate": m["win_rate"],
        "net_pnl": m["net_pnl"],
        "total_return": m["total_return"],
        "final_equity": m["final_equity"],
        "max_drawdown": m["max_drawdown"],
        "profit_factor": m["profit_factor"],
        "sharpe": m["sharpe"],
        "avg_r": m["avg_r"],
        "long_trades": int(m["long_trades"]),
        "short_trades": int(m["short_trades"]),
        "risk_rejects": len(res.rejected),
        "skipped_days": res.skipped,
        "commission_total": m["commission_total"],
        "slippage_total": m["slippage_total"],
        "exit_reasons": _count(t.exit_reason for t in res.trades),
        "contracts_used": _count(f"{t.contract}x{t.contracts}" for t in res.trades),
    }


def _count(items) -> dict[str, int]:
    out: dict[str, int] = {}
    for it in items:
        out[it] = out.get(it, 0) + 1
    return dict(sorted(out.items()))


def trade_fills(res: OrbResult) -> list[dict[str, Any]]:
    """Round trips as entry/exit fill pairs, in the lab's trade-record shape."""

    fills: list[dict[str, Any]] = []
    for t in res.trades:
        entry_side = "buy" if t.side == "long" else "sell"
        exit_side = "sell" if t.side == "long" else "buy"
        common = {"symbol": t.contract, "quantity": float(t.contracts), "position_side": t.side, "date": t.date}
        fills.append({
            "timestamp": t.entry_time, **common, "side": entry_side, "price": t.entry_price,
            "commission": t.commission / (1.0 if t.open_at_end else 2.0),
            "slippage": 0.25,
        })
        if not t.open_at_end:
            fills.append({
                "timestamp": t.exit_time, **common, "side": exit_side, "price": t.exit_price,
                "commission": t.commission / 2.0, "slippage": 0.25, "exit_reason": t.exit_reason,
                "net_pnl": t.net_pnl, "r_multiple": t.r_multiple,
            })
    return fills


def format_report(
    *,
    symbol: str,
    interval: str,
    period: str,
    window: list[str],
    trading_days: int,
    initial_cash: float,
    risk_pct: float,
    primary: str,
    results: dict[str, OrbResult],
    bh: dict[str, Any],
    account_path: str,
    generated: str,
) -> str:
    lines = [
        PAPER_BANNER,
        "Agentic Trading Lab — Nasdaq opening-range breakout (ORB) paper book run",
        f"Generated: {generated} (Africa/Lagos)",
        "",
        "Strategy: 30-min opening range 09:30-10:00 ET; first breakout long above high / short below low;",
        "one trade per day; flat at 14:30 ET open at the latest; stop assumed if stop+target in same bar;",
        "no filter. Source: @thatonequant TikTok (genetic-algorithm settings; failed 2 of 3 robustness tests).",
        f"Data: Yahoo Finance {symbol} {interval} bars, period {period}; RTH window {window[0]} to {window[-1]}"
        f" ({trading_days} trading days).",
        f"Account: {_fmt_money(initial_cash)} start; risk <= {risk_pct:.2%} of equity per trade; integer contracts"
        " (NQ $20/pt, MNQ $2/pt fallback); $2.50 RT commission/contract; 1 tick (0.25) slippage per side.",
        "",
        "=== Variants ===",
        f"{'variant':<11}{'trades':>7}{'win%':>7}{'net P&L':>13}{'return':>9}{'maxDD':>8}{'PF':>7}{'Sharpe':>8}{'avgR':>7}{'rejects':>9}",
        "-" * 86,
    ]
    for key in ("primary", "alt_target", "example"):
        res = results[key]
        m = res.metrics
        tag = key + ("*" if key == primary else "")
        lines.append(
            f"{tag:<11}{int(m['trades']):>7}{m['win_rate'] * 100:>6.1f}%{_fmt_money(m['net_pnl']):>13}"
            f"{m['total_return'] * 100:>8.2f}%{m['max_drawdown'] * 100:>7.2f}%{_fmt_pf(m['profit_factor']):>7}"
            f"{m['sharpe']:>8.2f}{m['avg_r']:>7.2f}{len(res.rejected):>9}"
        )
    for key in ("primary", "alt_target", "example"):
        lines.append(f"  {key:<11}: {VARIANTS[key].label}")
    lines.append("  * = variant stored as the book")
    lines.append("  rejects = breakout days skipped because even 1 MNQ would risk more than the cap")
    lines.append("")
    if bh:
        lines += [
            "=== Buy-and-hold NQ (same window, RTH first open -> last close) ===",
            f"  {bh['start_date']} open {bh['first_open']:,.2f} -> {bh['end_date']} close {bh['last_close']:,.2f}",
            f"  price return {bh['total_return'] * 100:.2f}%  ({_fmt_money(bh['final_equity_pct_scaled'])} on {_fmt_money(initial_cash)})",
            f"  1 NQ contract held: {_fmt_money(bh['one_nq_contract_pnl'])}",
            f"  max drawdown {bh['max_drawdown'] * 100:.2f}%  Sharpe {bh['sharpe']:.2f}",
            "",
        ]
    pr = results[primary]
    lines.append(f"=== Book ({primary}) trades ===")
    for t in pr.trades:
        lines.append(
            f"  {t.date} {t.side:<5} {t.contracts} {t.contract:<5} rng {t.range_size:>7.2f} "
            f"in {t.entry_time[11:16]} {t.entry_price:>10.2f} out {t.exit_time[11:16]} {t.exit_price:>10.2f} "
            f"{t.exit_reason:<24} net {_fmt_money(t.net_pnl):>11} R {t.r_multiple:>5.2f}"
        )
    if pr.rejected:
        lines.append("  risk-rejected days: " + ", ".join(r["date"] for r in pr.rejected))
    if pr.skipped:
        lines.append("  skipped days: " + ", ".join(f"{s['date']}({s['reason']})" for s in pr.skipped))
    pos = pr.open_position
    lines += [
        "",
        "=== ORB paper account ===",
        f"  equity    : {_fmt_money(pr.final_equity)}",
        f"  position  : {json.dumps(pos) if pos else 'flat'}",
        f"  account   : {account_path} (gitignored)",
        "",
        "Caveats: ~60 days of Yahoo 5m history only; 5m bars cannot order events inside a bar",
        "(stop assumed when stop and target share a bar); Yahoo NQ=F is a continuous front-month",
        "series; entry assumes a stop order at the range edge.",
        "",
        PAPER_BANNER,
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None, *, fetcher: Fetcher | None = None, now: datetime | None = None) -> int:
    args = build_parser().parse_args(argv)
    print("=" * 64)
    print(PAPER_BANNER)
    print("Simulated Nasdaq futures ORB book only. No broker connection. No real money. No orders.")
    print("=" * 64)

    if not 0 < args.risk_pct <= 0.01 + 1e-12:
        print("--risk-pct must be in (0, 0.01]; the book caps risk at 1% per trade.", file=sys.stderr)
        return 2

    account_path = Path(args.account)
    existing = _load_existing(account_path)
    initial_cash = float(args.cash if args.cash is not None else existing.get("initial_cash", 100_000.0))

    fetch = fetcher or fetch_intraday
    symbols = [args.symbol] if args.symbol else list(SYMBOL_FALLBACKS)
    bars: list[IntraBar] = []
    symbol = ""
    errors: list[str] = []
    for sym in symbols:
        try:
            bars = fetch(sym, period=args.period, interval=args.interval)
        except Exception as exc:  # network / parse
            errors.append(f"{sym}: {exc}")
            bars = []
        if bars and group_rth_days(bars):
            symbol = sym
            break
    if not symbol:
        print("ORB paper trade data error: no intraday bars for " + ", ".join(symbols)
              + (f" ({'; '.join(errors)})" if errors else ""), file=sys.stderr)
        print(PAPER_BANNER, file=sys.stderr)
        return 1
    if symbol == "QQQ":
        print("WARNING: futures intraday unavailable; QQQ proxy not supported for futures sizing.", file=sys.stderr)
        return 1

    bar_minutes = int(args.interval.rstrip("m"))
    now = now or datetime.now(timezone.utc)
    from agentic_trading_lab.engine.orb import run_orb

    results = {
        key: run_orb(
            bars, key, initial_cash=initial_cash, risk_pct=args.risk_pct, prefer=args.contract,
            allow_micro_fallback=not args.no_micro_fallback, now=now, bar_minutes=bar_minutes,
        )
        for key in VARIANTS
    }
    bh = buy_and_hold(bars, initial_cash)
    days = sorted(group_rth_days(bars))
    window = [days[0], days[-1]]
    primary = args.variant
    pr = results[primary]

    generated = datetime.now(LAGOS).replace(microsecond=0).isoformat()
    report = format_report(
        symbol=symbol, interval=args.interval, period=args.period, window=window, trading_days=len(days),
        initial_cash=initial_cash, risk_pct=args.risk_pct, primary=primary, results=results, bh=bh,
        account_path=str(account_path), generated=generated,
    )
    print(report)

    pos = pr.open_position
    positions = {pos["symbol"]: float(pos["contracts"])} if pos else {}
    realized_equity = pr.final_equity
    cash = realized_equity  # futures P&L settles to cash; margin not modelled
    payload = {
        "schema_version": 1,
        "banner": PAPER_BANNER,
        "cash": cash,
        "positions": positions,
        "open_position": pos,
        "equity": realized_equity,
        "initial_cash": initial_cash,
        "trades": trade_fills(pr),
        "round_trips": [t.to_dict() for t in pr.trades],
        "last_run": {
            "at": _utc_now(),
            "source": "trade_paper_orb",
            "period": args.period,
            "interval": args.interval,
            "data_symbol": symbol,
            "metrics": dict(pr.metrics),
            "final_equity": realized_equity,
            "strategy": {
                "kind": "orb-30m",
                "variant": primary,
                "label": VARIANTS[primary].label,
                "opening_range": "09:30-10:00 America/New_York",
                "flat_by": "14:30 America/New_York",
                "risk_pct": args.risk_pct,
            },
            "trading_days": len(days),
            "window": window,
            "rejected": len(pr.rejected),
            "rejected_days": pr.rejected,
            "skipped_days": pr.skipped,
            "variants": {k: variant_summary(v) for k, v in results.items()},
            "buy_and_hold_metrics": bh,
            "costs": {
                "commission_rt_per_contract": 2.50,
                "slippage_ticks_per_side": 1,
                "tick": 0.25,
                "point_values": {k: v.point_value for k, v in CONTRACTS.items()},
            },
            "book": "orb",
            "asset_class": "futures",
        },
        "symbols": [symbol],
        "strategy": {
            "kind": "orb-30m",
            "variant": primary,
            "label": VARIANTS[primary].label,
        },
        "leaderboard": sorted(
            [
                {
                    "label": k,
                    "kind": "orb-30m",
                    "score": v.metrics["total_return"] - 0.5 * v.metrics["max_drawdown"],
                    "total_return": v.metrics["total_return"],
                    "max_drawdown": v.metrics["max_drawdown"],
                    "sharpe": v.metrics["sharpe"],
                    "trade_count": v.metrics["trades"],
                    "final_equity": v.metrics["final_equity"],
                }
                for k, v in results.items()
            ]
            + ([{
                "label": f"buy_and_hold({symbol})",
                "kind": "buy_and_hold",
                "score": bh["total_return"] - 0.5 * bh["max_drawdown"],
                "total_return": bh["total_return"],
                "max_drawdown": bh["max_drawdown"],
                "sharpe": bh["sharpe"],
                "trade_count": 1.0,
                "final_equity": bh["final_equity_pct_scaled"],
            }] if bh else []),
            key=lambda r: r["score"], reverse=True,
        ),
        "book": "orb",
        "asset_class": "futures",
        "created_at": existing.get("created_at") or _utc_now(),
        "updated_at": _utc_now(),
    }
    _save(account_path, payload)
    if args.report:
        Path(args.report).write_text(report, encoding="utf-8")
        print(f"Wrote report → {args.report}")
    print(f"Updated ORB paper account → {account_path}")
    print(f"ORB paper equity mark: {_fmt_money(realized_equity)}")
    print(PAPER_BANNER)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
