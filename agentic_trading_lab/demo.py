"""CLI demo: backtest the MA-crossover agent on bundled sample data."""

from __future__ import annotations

from agentic_trading_lab.agents.ma_crossover import MovingAverageCrossoverAgent
from agentic_trading_lab.data.loader import load_sample_ohlcv
from agentic_trading_lab.engine.backtest import run_backtest


def _pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def _fmt_metrics(title: str, metrics: dict[str, float]) -> list[str]:
    return [
        f"{title}",
        f"  total return : {_pct(metrics['total_return'])}",
        f"  max drawdown : {_pct(metrics['max_drawdown'])}",
        f"  sharpe       : {metrics['sharpe']:.3f}",
        f"  trade count  : {int(metrics['trade_count'])}",
        f"  final equity : ${metrics['final_equity']:,.2f}",
    ]


def run_demo() -> int:
    data = load_sample_ohlcv()
    agent = MovingAverageCrossoverAgent(symbol=data.symbols[0], fast=5, slow=20)
    result = run_backtest(agent, data, initial_cash=100_000.0)

    lines = [
        "=== Agentic Trading Lab — demo backtest ===",
        f"agent          : {agent.name} ({agent.symbol}  fast={agent.fast} slow={agent.slow})",
        f"bars           : {len(data)}  symbols={', '.join(data.symbols)}",
        f"window         : {data.dates[0]} → {data.dates[-1]}",
        f"initial cash   : ${result.initial_cash:,.2f}",
        "",
        *_fmt_metrics("MA-crossover agent", result.metrics),
        "",
        *_fmt_metrics("Buy-and-hold baseline", result.buy_and_hold_metrics),
        "",
        "Recent decisions:",
    ]

    shown = 0
    for timestamp, decision in result.decisions:
        if decision.side.value == "hold" and shown >= 3:
            continue
        lines.append(
            f"  {timestamp}  {decision.side.value:4s}  "
            f"size={decision.size:10.4f}  {decision.reasoning}"
        )
        shown += 1
        if shown >= 8:
            break

    lines.append("")
    lines.append("Trades:")
    if not result.trades:
        lines.append("  (none)")
    else:
        for trade in result.trades[:8]:
            lines.append(
                f"  {trade.timestamp}  {trade.side.value:4s}  "
                f"{trade.quantity:.4f} {trade.symbol} @ {trade.price:.4f}  "
                f"comm={trade.commission:.2f}"
            )
        if len(result.trades) > 8:
            lines.append(f"  ... {len(result.trades) - 8} more trade(s)")

    print("\n".join(lines))
    return 0


def main() -> int:
    return run_demo()


if __name__ == "__main__":
    raise SystemExit(main())
