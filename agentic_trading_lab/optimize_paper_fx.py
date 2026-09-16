"""CLI: grid-search MA params on Yahoo FX bars; persist best into FX paper account.

PAPER ONLY — NO REAL ORDERS

    python -m agentic_trading_lab.optimize_paper_fx

Fetches Yahoo FX OHLCV (e.g. EURUSD=X). Never places broker or FX-dealer orders.
Fills are simulated on Yahoo FX bars (price = rate); not a real FX broker.
"""

from __future__ import annotations

import argparse
import sys
from typing import Callable

from agentic_trading_lab.data.yahoo import (
    DEFAULT_FX_YAHOO_SYMBOLS,
    YahooFinanceError,
    fetch_yahoo_ohlcv,
    normalize_yahoo_symbol,
)
from agentic_trading_lab.engine.account import (
    DEFAULT_FX_ACCOUNT_PATH,
    DEFAULT_FX_SYMBOLS,
    StrategyParams,
    apply_session_result,
    load_account,
    save_account,
)
from agentic_trading_lab.engine.live_paper import PAPER_BANNER, RiskLimits
from agentic_trading_lab.optimize_paper import (
    DD_PENALTY,
    candidate_to_strategy,
    format_leaderboard,
    search_strategies,
)
from agentic_trading_lab.types import MarketData

Fetcher = Callable[..., MarketData]

FX_DISCLAIMER = (
    "FX paper book: simulated fills on Yahoo FX bars (rate quotes). "
    "Not a real FX broker. Pip-ish sizing stays share-like (price = rate)."
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m agentic_trading_lab.optimize_paper_fx",
        description=(
            "Grid-search MA fast/slow on Yahoo FX OHLCV and save the best params "
            f"into the FX paper account. {PAPER_BANNER}"
        ),
    )
    parser.add_argument(
        "--symbols",
        default=",".join(DEFAULT_FX_YAHOO_SYMBOLS),
        help="Yahoo FX tickers (default: EURUSD=X,GBPUSD=X,USDJPY=X)",
    )
    parser.add_argument("--cash", type=float, default=100_000.0)
    parser.add_argument("--period", default="6mo")
    parser.add_argument("--interval", default="1d")
    parser.add_argument("--top", type=int, default=5)
    parser.add_argument(
        "--account",
        default=str(DEFAULT_FX_ACCOUNT_PATH),
        help=f"FX paper account JSON path (default: {DEFAULT_FX_ACCOUNT_PATH})",
    )
    parser.add_argument("--max-position-pct", type=float, default=0.25)
    parser.add_argument("--max-daily-loss-pct", type=float, default=0.03)
    parser.add_argument("--max-trades-per-day", type=int, default=10)
    parser.add_argument("--dd-penalty", type=float, default=DD_PENALTY)
    return parser


def main(argv: list[str] | None = None, *, fetcher: Fetcher | None = None) -> int:
    args = build_parser().parse_args(argv)
    symbols = [normalize_yahoo_symbol(p) for p in args.symbols.split(",") if p.strip()]
    limits = RiskLimits(
        max_position_pct=args.max_position_pct,
        max_daily_loss_pct=args.max_daily_loss_pct,
        max_trades_per_day=args.max_trades_per_day,
    )
    fetch = fetcher or fetch_yahoo_ohlcv
    print(PAPER_BANNER)
    print(FX_DISCLAIMER)
    print(f"Fetching Yahoo FX OHLCV for {', '.join(symbols)} period={args.period} …")
    try:
        data = fetch(symbols, period=args.period, interval=args.interval)
    except YahooFinanceError as exc:
        print(f"FX optimize data error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"FX optimize failed (no orders were placed): {exc}", file=sys.stderr)
        return 1

    candidates = search_strategies(
        data,
        symbols,
        initial_cash=args.cash,
        limits=limits,
        dd_penalty=args.dd_penalty,
    )
    report = format_leaderboard(candidates, top=args.top)
    print(report)

    if not candidates:
        print("No candidates evaluated.", file=sys.stderr)
        return 1

    best = candidates[0]
    best_ma = next((c for c in candidates if c.kind == "ma-crossover"), None)
    chosen_for_agent = best if best.kind == "ma-crossover" else (best_ma or best)
    strategy = candidate_to_strategy(best, best_ma=best_ma)
    if best.kind == "buy_and_hold" and best_ma is not None:
        strategy.fast = int(best_ma.fast or 5)
        strategy.slow = int(best_ma.slow or 20)

    account = load_account(
        args.account,
        default_symbols=list(DEFAULT_FX_SYMBOLS),
        book="fx",
        asset_class="forex",
        cash=args.cash,
    )
    account.symbols = symbols
    account.initial_cash = args.cash
    account.book = "fx"
    account.asset_class = "forex"
    account.leaderboard = [c.to_leaderboard_row() for c in candidates[: max(args.top, 10)]]
    account = apply_session_result(
        account,
        final_equity=best.final_equity,
        cash=args.cash if not account.positions else account.cash,
        metrics=best.metrics,
        symbols=symbols,
        strategy=strategy,
        source="optimize_paper_fx",
        period=args.period,
        extra={
            "bars": len(data),
            "window": [data.dates[0], data.dates[-1]] if data.dates else [],
            "chosen_label": best.label,
            "book": "fx",
            "asset_class": "forex",
            "agent_ma": (
                {
                    "fast": chosen_for_agent.fast,
                    "slow": chosen_for_agent.slow,
                    "label": chosen_for_agent.label,
                }
                if chosen_for_agent.kind == "ma-crossover"
                else None
            ),
        },
    )
    path = save_account(account, args.account)
    print(f"Saved best FX strategy + metrics → {path}")
    print(PAPER_BANNER)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
