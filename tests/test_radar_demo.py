"""Radar demo smoke test — fully offline."""

from __future__ import annotations

from agentic_trading_lab.radar_demo import run_radar_demo


def test_radar_demo_prints_scores_burst_and_exit(capsys) -> None:
    code = run_radar_demo()
    assert code == 0
    out = capsys.readouterr().out
    assert "wallet Radar" in out
    assert "Judge scores" in out
    assert "Burst alerts" in out
    assert "Exit alerts" in out
    assert "PEPE" in out
    assert "CopyFlowAgent" in out
    # At least one numeric score line and both alert kinds with a row.
    assert "0xAAA1" in out or "whale_alpha" in out
    assert "wallets=" in out
    assert "sold" in out
