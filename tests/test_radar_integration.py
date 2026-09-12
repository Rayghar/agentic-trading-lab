"""End-to-end Radar pipeline on bundled synthetic sample data."""

from __future__ import annotations

from agentic_trading_lab.agents.copy_flow import CopyFlowAgent
from agentic_trading_lab.data import load_sample_ohlcv
from agentic_trading_lab.engine import run_backtest
from agentic_trading_lab.radar import (
    FillTag,
    MockJudge,
    RadarPipeline,
    ReasoningJudge,
    load_sample_fills,
    load_sample_wallets,
)
from agentic_trading_lab.types import Side


def test_sample_pipeline_scores_burst_and_exit() -> None:
    pipeline = RadarPipeline.from_sample_data()
    result = pipeline.run()
    counts = result.tag_counts()

    assert counts["clean"] >= 30
    assert counts["dust"] >= 1
    assert counts["fake"] >= 1
    assert counts["seeded"] >= 3

    high = [s for s in result.scores if s.score >= 80]
    assert len(high) >= 4
    assert all(s.wallet_id.startswith("0x") for s in high)

    assert result.bursts, "expected at least one BurstAlert on sample PEPE cluster"
    pepe = [b for b in result.bursts if b.token == "PEPE"]
    assert pepe
    assert len(pepe[0].wallets) >= 4

    assert result.exits, "expected at least one ExitAlert (whale_alpha PEPE sell)"
    assert any(e.token == "PEPE" for e in result.exits)


def test_aliases_on_sample_tape_resolve() -> None:
    resolver = load_sample_wallets()
    fills = load_sample_fills()
    aliases_used = {f.wallet for f in fills if f.wallet in {"alpha.eth", "WhaleAlpha", "beta.sol"}}
    assert aliases_used
    for name in aliases_used:
        assert resolver.resolve(name) in {"0xAAA1", "0xBBB2"}


def test_seeded_newcoin_not_in_burst() -> None:
    result = RadarPipeline.from_sample_data().run()
    assert all(item.tag is FillTag.SEEDED for item in result.tagged if item.fill.token == "NEWCOIN")
    assert all(b.token != "NEWCOIN" for b in result.bursts)


def test_reason_judge_pipeline_and_copy_flow_backtest() -> None:
    pipeline = RadarPipeline.from_sample_data(judge=ReasoningJudge(MockJudge()))
    result = pipeline.run()
    assert result.scores[0].reasoning.startswith("REASONING-JUDGE:")

    data = load_sample_ohlcv()
    agent = CopyFlowAgent.from_radar(result, symbol="AAPL", token_map={"PEPE": "AAPL"})
    bt = run_backtest(agent, data, initial_cash=50_000.0)
    sides = [t.side for t in bt.trades]
    assert Side.BUY in sides
    assert Side.SELL in sides
    assert any("BurstAlert" in d.reasoning for _, d in bt.decisions)
    assert any("ExitAlert" in d.reasoning for _, d in bt.decisions)
