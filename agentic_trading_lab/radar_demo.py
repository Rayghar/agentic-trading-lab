"""CLI: run the wallet Radar pipeline on bundled synthetic sample data."""

from __future__ import annotations

from agentic_trading_lab.agents.copy_flow import CopyFlowAgent
from agentic_trading_lab.data.loader import load_sample_ohlcv
from agentic_trading_lab.engine.backtest import run_backtest
from agentic_trading_lab.radar.judge import ReasoningJudge
from agentic_trading_lab.radar.pipeline import RadarPipeline
from agentic_trading_lab.radar.tape import FakeChain, Tape


def _pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def run_radar_demo() -> int:
    pipeline = RadarPipeline.from_sample_data()
    result = pipeline.run()
    counts = result.tag_counts()

    # Tiny FakeChain poll so the demo exercises Tape.poll end-to-end.
    leftover = [
        fill
        for fill in pipeline.tape.all_fills()[:3]
    ]
    demo_feed = FakeChain(leftover, interval_ms=0)
    poll_tape = Tape()
    polled = poll_tape.poll(demo_feed, max_events=3)

    lines = [
        "=== Agentic Trading Lab — wallet Radar ===",
        "paper/research simulation — synthetic fills, no live chain, no execution advice",
        "",
        f"registry       : {len(pipeline.resolver)} wallet profiles",
        f"tape fills     : {len(pipeline.tape)}",
        f"fakechain poll : {len(polled)} event(s) (interval_ms=0)",
        (
            f"provenance     : clean={counts['clean']}  dust={counts['dust']}  "
            f"fake={counts['fake']}  seeded={counts['seeded']}"
        ),
        "",
        "Judge scores (MockJudge):",
    ]

    for score in result.scores:
        profile = pipeline.resolver.profile(score.wallet_id)
        label = profile.display_name if profile else score.wallet_id
        lines.append(
            f"  {score.wallet_id:8s}  {label:12s}  "
            f"{score.score:6.1f}  hit={score.hit_rate:5.1%}  "
            f"pnl={score.pnl:10.2f}  cons={score.consistency:.2f}"
        )

    high = [s for s in result.scores if s.score >= 80]
    lines.append(f"  ({len(high)} wallet(s) at or above copy threshold 80)")

    if result.scores:
        reasoned = ReasoningJudge().score(
            result.scores[0].wallet_id, result.tagged
        )
        lines.append("")
        lines.append("ReasoningJudge (top wallet, no LLM API):")
        lines.append(f"  {reasoned.reasoning}")

    lines.append("")
    lines.append(f"Burst alerts: {len(result.bursts)}")
    if not result.bursts:
        lines.append("  (none)")
    for alert in result.bursts:
        names = ", ".join(alert.wallets)
        lines.append(
            f"  {alert.timestamp}  {alert.token:8s}  "
            f"wallets={len(alert.wallets)}  window={alert.window_minutes}m  "
            f"[{names}]"
        )

    lines.append("")
    lines.append(f"Exit alerts: {len(result.exits)}")
    if not result.exits:
        lines.append("  (none)")
    for alert in result.exits:
        lines.append(
            f"  {alert.timestamp}  {alert.token:8s}  "
            f"{alert.wallet_id} sold {alert.size:.4g} @ {alert.price}  "
            f"score={alert.score:.1f}"
        )

    # Wire CopyFlowAgent into the existing backtest engine (PEPE → AAPL).
    data = load_sample_ohlcv()
    agent = CopyFlowAgent.from_radar(
        result, symbol="AAPL", token_map={"PEPE": "AAPL"}
    )
    bt = run_backtest(agent, data, initial_cash=100_000.0)
    lines.extend(
        [
            "",
            "CopyFlowAgent on sample OHLCV (token PEPE → symbol AAPL):",
            f"  total return : {_pct(bt.metrics['total_return'])}",
            f"  trade count  : {int(bt.metrics['trade_count'])}",
            f"  final equity : ${bt.metrics['final_equity']:,.2f}",
        ]
    )
    actionable = [(ts, d) for ts, d in bt.decisions if d.side.value != "hold"]
    for ts, decision in actionable[:6]:
        lines.append(
            f"  {ts}  {decision.side.value:4s}  size={decision.size:10.4f}  "
            f"{decision.reasoning}"
        )

    print("\n".join(lines))
    return 0


def main() -> int:
    return run_radar_demo()


if __name__ == "__main__":
    raise SystemExit(main())
