"""CLI: one FX paper-trading step with persisted best strategy params.

PAPER ONLY — NO REAL ORDERS

    python -m agentic_trading_lab.trade_paper_fx

Loads ``data/paper_account_fx.json`` (or inits $100k FX book), fetches Yahoo FX
bars, runs a risk-capped MA agent with saved params (fallback 5/20), and updates
the FX account mark-to-market. Never places broker or FX-dealer orders.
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
from agentic_trading_lab.engine.live_paper import (
    PAPER_BANNER,
    PaperLiveSession,
    RiskLimits,
    format_session_report,
)
from agentic_trading_lab.trade_paper import resolve_ma_params
from agentic_trading_lab.types import MarketData

Fetcher = Callable[..., MarketData]

FX_DISCLAIMER = (
    "FX paper book: simulated fills on Yahoo FX bars (rate quotes). "
    "Not a real FX broker. Pip-ish sizing stays share-like (price = rate)."
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m agentic_trading_lab.trade_paper_fx",
        description=(
            "Run one risk-capped FX paper-live step with saved strategy params. "
            f"{PAPER_BANNER}"
        ),
    )
    parser.add_argument(
        "--account",
        default=str(DEFAULT_FX_ACCOUNT_PATH),
        help=f"FX paper account JSON path (default: {DEFAULT_FX_ACCOUNT_PATH})",
    )
    parser.add_argument(
        "--symbols",
        default=None,
        help="Override Yahoo FX symbols (default: from account or EURUSD=X,GBPUSD=X,USDJPY=X)",
    )
    parser.add_argument(
        "--cash",
        type=float,
        default=None,
        help="Override initial cash for this session (default: account.initial_cash)",
    )
    parser.add_argument("--period", default="3mo")
    parser.add_argument("--interval", default="1d")
    parser.add_argument("--max-position-pct", type=float, default=0.25)
    parser.add_argument("--max-daily-loss-pct", type=float, default=0.03)
    parser.add_argument("--max-trades-per-day", type=int, default=10)
    return parser


def main(argv: list[str] | None = None, *, fetcher: Fetcher | None = None) -> int:
    args = build_parser().parse_args(argv)
    print("=" * 64)
    print(PAPER_BANNER)
    print("Simulated FX portfolio only. No broker connection. No real money. No orders.")
    print(FX_DISCLAIMER)
    print("=" * 64)

    account = load_account(
        args.account,
        default_symbols=list(DEFAULT_FX_SYMBOLS),
        book="fx",
        asset_class="forex",
    )
    if args.symbols:
        symbols = [normalize_yahoo_symbol(p) for p in args.symbols.split(",") if p.strip()]
    else:
        symbols = list(account.symbols) or list(DEFAULT_FX_YAHOO_SYMBOLS)
    initial_cash = float(args.cash if args.cash is not None else account.initial_cash)
    fast, slow = resolve_ma_params(account.strategy)
    limits = RiskLimits(
        max_position_pct=args.max_position_pct,
        max_daily_loss_pct=args.max_daily_loss_pct,
        max_trades_per_day=args.max_trades_per_day,
    )
    fetch = fetcher or fetch_yahoo_ohlcv

    print(
        f"Loaded FX account equity=${account.equity:,.2f}  "
        f"strategy={account.strategy.kind} ma({fast}/{slow})  "
        f"symbols={','.join(symbols)}"
    )

    session = PaperLiveSession(
        symbols=symbols,
        initial_cash=initial_cash,
        fast=fast,
        slow=slow,
        period=args.period,
        interval=args.interval,
        limits=limits,
        fetcher=fetch,
    )
    try:
        data = session.fetch()
        result = session.run(data)
    except YahooFinanceError as exc:
        print(f"FX paper trade data error: {exc}", file=sys.stderr)
        print(PAPER_BANNER, file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"FX paper trade failed (no orders were placed): {exc}", file=sys.stderr)
        print(PAPER_BANNER, file=sys.stderr)
        return 1

    print(
        format_session_report(
            result,
            data,
            fast=fast,
            slow=slow,
            period=args.period,
            interval=args.interval,
        )
    )

    tr = float(result.metrics.get("total_return", 0.0))
    dd = float(result.metrics.get("max_drawdown", 0.0))
    strategy = StrategyParams(
        kind="ma-crossover",
        fast=fast,
        slow=slow,
        symbol=account.strategy.symbol,
        score=tr - 0.5 * dd,
        total_return=tr,
        max_drawdown=dd,
        sharpe=float(result.metrics.get("sharpe", 0.0)),
        trade_count=float(result.metrics.get("trade_count", 0.0)),
        final_equity=float(result.final_equity),
    )
    account.book = "fx"
    account.asset_class = "forex"
    account = apply_session_result(
        account,
        final_equity=result.final_equity,
        cash=result.final_cash,
        positions=result.final_positions,
        trades=result.trades,
        metrics=result.metrics,
        symbols=symbols,
        strategy=strategy,
        source="trade_paper_fx",
        period=args.period,
        extra={
            "bars": len(data),
            "window": [data.dates[0], data.dates[-1]] if data.dates else [],
            "rejected": len(result.rejected),
            "buy_and_hold_metrics": dict(result.buy_and_hold_metrics),
            "book": "fx",
            "asset_class": "forex",
        },
    )
    path = save_account(account, args.account)
    print(f"Updated FX paper account → {path}")
    print(f"FX paper equity mark: ${account.equity:,.2f}")
    print(PAPER_BANNER)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
