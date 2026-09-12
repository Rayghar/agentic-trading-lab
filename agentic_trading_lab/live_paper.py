"""CLI: paper-live session on real Yahoo Finance bars.

PAPER ONLY — NO REAL ORDERS

    python -m agentic_trading_lab.live_paper --symbols AAPL,MSFT --cash 100000 \\
        --fast 5 --slow 20 --period 3mo

Simulated portfolio only. This entry point never places broker orders.
"""

from __future__ import annotations

import argparse
import sys

from agentic_trading_lab.data.yahoo import YahooFinanceError, fetch_yahoo_ohlcv
from agentic_trading_lab.engine.live_paper import (
    PAPER_BANNER,
    PaperLiveSession,
    RiskLimits,
    format_session_report,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m agentic_trading_lab.live_paper",
        description=(
            "Walk a simulated paper portfolio over real Yahoo Finance OHLCV. "
            f"{PAPER_BANNER}"
        ),
    )
    parser.add_argument(
        "--symbols",
        default="AAPL,MSFT",
        help="Comma-separated tickers (default: AAPL,MSFT)",
    )
    parser.add_argument(
        "--cash",
        type=float,
        default=100_000.0,
        help="Starting paper cash (default: 100000)",
    )
    parser.add_argument("--fast", type=int, default=5, help="Fast MA window")
    parser.add_argument("--slow", type=int, default=20, help="Slow MA window")
    parser.add_argument(
        "--period",
        default="3mo",
        help="Yahoo period (3mo, 6mo, 1y, …) or a day count (90 / 90d)",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=None,
        help="Optional day count; overrides --period as <N>d",
    )
    parser.add_argument(
        "--interval",
        default="1d",
        help="Yahoo bar interval (default: 1d)",
    )
    parser.add_argument(
        "--max-position-pct",
        type=float,
        default=0.25,
        help="Per-symbol notional cap as a fraction of equity (default: 0.25)",
    )
    parser.add_argument(
        "--max-daily-loss-pct",
        type=float,
        default=0.03,
        help="Halt new BUYs after this fractional daily loss (default: 0.03)",
    )
    parser.add_argument(
        "--max-trades-per-day",
        type=int,
        default=10,
        help="Max paper fills (BUY/SELL intents) per calendar day (default: 10)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    period: str | int = args.days if args.days is not None else args.period
    symbols = [part.strip() for part in args.symbols.split(",") if part.strip()]
    limits = RiskLimits(
        max_position_pct=args.max_position_pct,
        max_daily_loss_pct=args.max_daily_loss_pct,
        max_trades_per_day=args.max_trades_per_day,
    )
    session = PaperLiveSession(
        symbols=symbols,
        initial_cash=args.cash,
        fast=args.fast,
        slow=args.slow,
        period=period,
        interval=args.interval,
        limits=limits,
        fetcher=fetch_yahoo_ohlcv,
    )
    try:
        data = session.fetch()
        result = session.run(data)
    except YahooFinanceError as exc:
        print(PAPER_BANNER, file=sys.stderr)
        print(f"Paper-live data error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(PAPER_BANNER, file=sys.stderr)
        print(f"Paper-live failed (no orders were placed): {exc}", file=sys.stderr)
        return 1

    print(
        format_session_report(
            result,
            data,
            fast=args.fast,
            slow=args.slow,
            period=period,
            interval=args.interval,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
