"""CLI: grid-search MA params on Yahoo bars; persist best into paper account.

PAPER ONLY — NO REAL ORDERS

    python -m agentic_trading_lab.optimize_paper --symbols AAPL,MSFT --period 6mo

Fetches market data only. Never places broker orders.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from typing import Callable

from agentic_trading_lab.data.yahoo import YahooFinanceError, fetch_yahoo_ohlcv
from agentic_trading_lab.engine.account import (
    DEFAULT_ACCOUNT_PATH,
    StrategyParams,
    apply_session_result,
    load_account,
    save_account,
)
from agentic_trading_lab.engine.backtest import _buy_and_hold
from agentic_trading_lab.engine.live_paper import (
    PAPER_BANNER,
    PaperLiveSession,
    RiskLimits,
)
from agentic_trading_lab.engine.metrics import compute_metrics
from agentic_trading_lab.types import MarketData

Fetcher = Callable[..., MarketData]

DEFAULT_FAST = (3, 5, 8, 10)
DEFAULT_SLOW = (15, 20, 30, 40)
DD_PENALTY = 0.5


@dataclass(frozen=True)
class CandidateResult:
    label: str
    kind: str
    fast: int | None
    slow: int | None
    symbol: str | None
    total_return: float
    max_drawdown: float
    sharpe: float
    trade_count: float
    final_equity: float
    score: float
    metrics: dict[str, float]

    def to_leaderboard_row(self) -> dict:
        return {
            "label": self.label,
            "kind": self.kind,
            "fast": self.fast,
            "slow": self.slow,
            "symbol": self.symbol,
            "score": self.score,
            "total_return": self.total_return,
            "max_drawdown": self.max_drawdown,
            "sharpe": self.sharpe,
            "trade_count": self.trade_count,
            "final_equity": self.final_equity,
        }


def score_metrics(metrics: dict[str, float], dd_penalty: float = DD_PENALTY) -> float:
    """Rank key: total return minus a drawdown penalty."""

    return float(metrics.get("total_return", 0.0)) - dd_penalty * float(
        metrics.get("max_drawdown", 0.0)
    )


def ma_grid(
    fast_values: tuple[int, ...] = DEFAULT_FAST,
    slow_values: tuple[int, ...] = DEFAULT_SLOW,
) -> list[tuple[int, int]]:
    return [(f, s) for f in fast_values for s in slow_values if f < s]


def _from_metrics(
    *,
    label: str,
    kind: str,
    metrics: dict[str, float],
    fast: int | None = None,
    slow: int | None = None,
    symbol: str | None = None,
    dd_penalty: float = DD_PENALTY,
) -> CandidateResult:
    return CandidateResult(
        label=label,
        kind=kind,
        fast=fast,
        slow=slow,
        symbol=symbol,
        total_return=float(metrics.get("total_return", 0.0)),
        max_drawdown=float(metrics.get("max_drawdown", 0.0)),
        sharpe=float(metrics.get("sharpe", 0.0)),
        trade_count=float(metrics.get("trade_count", 0.0)),
        final_equity=float(metrics.get("final_equity", 0.0)),
        score=score_metrics(metrics, dd_penalty=dd_penalty),
        metrics=dict(metrics),
    )


def evaluate_ma_candidate(
    data: MarketData,
    symbols: list[str],
    fast: int,
    slow: int,
    *,
    initial_cash: float,
    limits: RiskLimits,
    commission_rate: float = 0.001,
    slippage_bps: float = 5.0,
    dd_penalty: float = DD_PENALTY,
) -> CandidateResult:
    session = PaperLiveSession(
        symbols=symbols,
        initial_cash=initial_cash,
        fast=fast,
        slow=slow,
        limits=limits,
        commission_rate=commission_rate,
        slippage_bps=slippage_bps,
        fetcher=lambda *_a, **_k: data,
    )
    result = session.run(data=data)
    return _from_metrics(
        label=f"ma({fast}/{slow})",
        kind="ma-crossover",
        metrics=result.metrics,
        fast=fast,
        slow=slow,
        dd_penalty=dd_penalty,
    )


def evaluate_buy_and_hold(
    data: MarketData,
    symbol: str,
    *,
    initial_cash: float,
    commission_rate: float = 0.001,
    slippage_bps: float = 5.0,
    dd_penalty: float = DD_PENALTY,
) -> CandidateResult:
    curve, trades = _buy_and_hold(
        data, initial_cash, commission_rate, slippage_bps, symbol
    )
    metrics = compute_metrics(curve, trades, initial_cash)
    return _from_metrics(
        label=f"buy_and_hold({symbol})",
        kind="buy_and_hold",
        metrics=metrics,
        symbol=symbol,
        dd_penalty=dd_penalty,
    )


def search_strategies(
    data: MarketData,
    symbols: list[str],
    *,
    initial_cash: float = 100_000.0,
    limits: RiskLimits | None = None,
    fast_values: tuple[int, ...] = DEFAULT_FAST,
    slow_values: tuple[int, ...] = DEFAULT_SLOW,
    dd_penalty: float = DD_PENALTY,
    commission_rate: float = 0.001,
    slippage_bps: float = 5.0,
) -> list[CandidateResult]:
    """Grid-search MA pairs + per-symbol buy-and-hold; return ranked candidates."""

    limits = limits or RiskLimits()
    results: list[CandidateResult] = []
    for fast, slow in ma_grid(fast_values, slow_values):
        results.append(
            evaluate_ma_candidate(
                data,
                symbols,
                fast,
                slow,
                initial_cash=initial_cash,
                limits=limits,
                commission_rate=commission_rate,
                slippage_bps=slippage_bps,
                dd_penalty=dd_penalty,
            )
        )
    for symbol in symbols:
        if symbol not in data.symbols:
            continue
        results.append(
            evaluate_buy_and_hold(
                data,
                symbol,
                initial_cash=initial_cash,
                commission_rate=commission_rate,
                slippage_bps=slippage_bps,
                dd_penalty=dd_penalty,
            )
        )
    results.sort(key=lambda c: c.score, reverse=True)
    return results


def format_leaderboard(candidates: list[CandidateResult], top: int = 5) -> str:
    lines = [
        PAPER_BANNER,
        "",
        f"Strategy search leaderboard (top {top})  score = return - {DD_PENALTY}*max_dd",
        f"{'#':>3}  {'label':<22}  {'score':>8}  {'return':>8}  {'max_dd':>8}  {'sharpe':>7}  {'trades':>6}  {'equity':>12}",
        "-" * 90,
    ]
    for idx, cand in enumerate(candidates[:top], start=1):
        lines.append(
            f"{idx:3d}  {cand.label:<22}  {cand.score*100:7.2f}%  "
            f"{cand.total_return*100:7.2f}%  {cand.max_drawdown*100:7.2f}%  "
            f"{cand.sharpe:7.3f}  {int(cand.trade_count):6d}  ${cand.final_equity:11,.2f}"
        )
    if candidates:
        best = candidates[0]
        lines.append("")
        lines.append(
            f"Chosen: {best.label}  score={best.score*100:.2f}%  "
            f"return={best.total_return*100:.2f}%  max_dd={best.max_drawdown*100:.2f}%"
        )
    lines.append("")
    lines.append(PAPER_BANNER)
    return "\n".join(lines)


def candidate_to_strategy(
    cand: CandidateResult,
    *,
    best_ma: CandidateResult | None = None,
) -> StrategyParams:
    """Map a ranked candidate into persisted strategy params.

    When buy-and-hold wins the leaderboard, still attach the best MA fast/slow
    so ``trade_paper`` can run the risk-capped agent (not a blind 5/20).
    """

    if cand.kind == "buy_and_hold":
        ma_fast = int(best_ma.fast) if best_ma and best_ma.fast else 5
        ma_slow = int(best_ma.slow) if best_ma and best_ma.slow else 20
        return StrategyParams(
            kind="buy_and_hold",
            fast=ma_fast,
            slow=ma_slow,
            symbol=cand.symbol,
            score=cand.score,
            total_return=cand.total_return,
            max_drawdown=cand.max_drawdown,
            sharpe=cand.sharpe,
            trade_count=cand.trade_count,
            final_equity=cand.final_equity,
        )
    return StrategyParams(
        kind="ma-crossover",
        fast=int(cand.fast or 5),
        slow=int(cand.slow or 20),
        symbol=None,
        score=cand.score,
        total_return=cand.total_return,
        max_drawdown=cand.max_drawdown,
        sharpe=cand.sharpe,
        trade_count=cand.trade_count,
        final_equity=cand.final_equity,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m agentic_trading_lab.optimize_paper",
        description=(
            "Grid-search MA fast/slow on Yahoo OHLCV and save the best params "
            f"into the persistent paper account. {PAPER_BANNER}"
        ),
    )
    parser.add_argument("--symbols", default="AAPL,MSFT")
    parser.add_argument("--cash", type=float, default=100_000.0)
    parser.add_argument("--period", default="6mo")
    parser.add_argument("--interval", default="1d")
    parser.add_argument("--top", type=int, default=5)
    parser.add_argument(
        "--account",
        default=str(DEFAULT_ACCOUNT_PATH),
        help=f"Paper account JSON path (default: {DEFAULT_ACCOUNT_PATH})",
    )
    parser.add_argument("--max-position-pct", type=float, default=0.25)
    parser.add_argument("--max-daily-loss-pct", type=float, default=0.03)
    parser.add_argument("--max-trades-per-day", type=int, default=10)
    parser.add_argument("--dd-penalty", type=float, default=DD_PENALTY)
    parser.add_argument(
        "--robustness",
        action="store_true",
        help="also print overfitting (PBO) and deflated Sharpe checks for the MA grid",
    )
    return parser


def main(argv: list[str] | None = None, *, fetcher: Fetcher | None = None) -> int:
    args = build_parser().parse_args(argv)
    symbols = [p.strip().upper() for p in args.symbols.split(",") if p.strip()]
    limits = RiskLimits(
        max_position_pct=args.max_position_pct,
        max_daily_loss_pct=args.max_daily_loss_pct,
        max_trades_per_day=args.max_trades_per_day,
    )
    fetch = fetcher or fetch_yahoo_ohlcv
    print(PAPER_BANNER)
    print(f"Fetching Yahoo OHLCV for {', '.join(symbols)} period={args.period} …")
    try:
        data = fetch(symbols, period=args.period, interval=args.interval)
    except YahooFinanceError as exc:
        print(f"Optimize data error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Optimize failed (no orders were placed): {exc}", file=sys.stderr)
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

    if args.robustness:
        from agentic_trading_lab.lab.ma_check import ma_robustness

        print(ma_robustness(data, symbols, ma_grid(), initial_cash=args.cash, limits=limits))

    if not candidates:
        print("No candidates evaluated.", file=sys.stderr)
        return 1

    best = candidates[0]
    best_ma = next((c for c in candidates if c.kind == "ma-crossover"), None)
    # Prefer the best MA for the live trading agent when it exists; still record
    # overall winner (may be buy-and-hold) on the leaderboard / strategy.kind.
    chosen_for_agent = best if best.kind == "ma-crossover" else (best_ma or best)
    strategy = candidate_to_strategy(best, best_ma=best_ma)
    if best.kind == "buy_and_hold" and best_ma is not None:
        # Persist agent windows from best MA; keep B&H metrics as search winner.
        strategy.fast = int(best_ma.fast or 5)
        strategy.slow = int(best_ma.slow or 20)
    account = load_account(args.account)
    account.symbols = symbols
    account.initial_cash = args.cash
    account.leaderboard = [c.to_leaderboard_row() for c in candidates[: max(args.top, 10)]]
    account = apply_session_result(
        account,
        final_equity=best.final_equity,
        cash=args.cash if not account.positions else account.cash,
        metrics=best.metrics,
        symbols=symbols,
        strategy=strategy,
        source="optimize_paper",
        period=args.period,
        extra={
            "bars": len(data),
            "window": [data.dates[0], data.dates[-1]] if data.dates else [],
            "chosen_label": best.label,
            "agent_ma": (
                {"fast": chosen_for_agent.fast, "slow": chosen_for_agent.slow, "label": chosen_for_agent.label}
                if chosen_for_agent.kind == "ma-crossover"
                else None
            ),
        },
    )
    # Optimize sets the demo equity mark to the best backtest final equity.
    path = save_account(account, args.account)
    print(f"Saved best strategy + metrics → {path}")
    print(PAPER_BANNER)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
