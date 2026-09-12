"""Burst and Exit detectors."""

from __future__ import annotations

import pytest

from agentic_trading_lab.radar.burst import BurstDetector
from agentic_trading_lab.radar.exits import ExitDetector
from agentic_trading_lab.radar.types import (
    BurstAlert,
    Fill,
    FillTag,
    TaggedFill,
    WalletScore,
)


def _score(wallet: str, score: float) -> WalletScore:
    return WalletScore(
        wallet_id=wallet,
        score=score,
        reasoning="t",
        hit_rate=1.0 if score >= 80 else 0.2,
        pnl=1000.0,
        consistency=0.8,
        n_clean_fills=4,
        n_closed=2,
    )


def _buy(wallet: str, token: str, ts: str, tx: str, tag=FillTag.CLEAN) -> TaggedFill:
    fill = Fill(timestamp=ts, wallet=wallet, token=token, side="buy", size=10, price=1, tx_id=tx)
    return TaggedFill(fill=fill, wallet_id=wallet, tag=tag, reason="t")


def _sell(wallet: str, token: str, ts: str, tx: str) -> TaggedFill:
    fill = Fill(timestamp=ts, wallet=wallet, token=token, side="sell", size=10, price=2, tx_id=tx)
    return TaggedFill(fill=fill, wallet_id=wallet, tag=FillTag.CLEAN, reason="t")


def test_burst_fires_for_four_high_score_wallets() -> None:
    wallets = ["w1", "w2", "w3", "w4"]
    scores = [_score(w, 90) for w in wallets]
    fills = [
        _buy("w1", "PEPE", "2024-02-01T14:00:00", "a"),
        _buy("w2", "PEPE", "2024-02-01T14:05:00", "b"),
        _buy("w3", "PEPE", "2024-02-01T14:10:00", "c"),
        _buy("w4", "PEPE", "2024-02-01T14:15:00", "d"),
    ]
    alerts = BurstDetector().detect(fills, scores)
    assert len(alerts) == 1
    assert alerts[0].token == "PEPE"
    assert set(alerts[0].wallets) == set(wallets)


def test_burst_requires_four_wallets() -> None:
    scores = [_score(w, 90) for w in ("w1", "w2", "w3")]
    fills = [
        _buy("w1", "PEPE", "2024-02-01T14:00:00", "a"),
        _buy("w2", "PEPE", "2024-02-01T14:05:00", "b"),
        _buy("w3", "PEPE", "2024-02-01T14:10:00", "c"),
    ]
    assert BurstDetector().detect(fills, scores) == []


def test_burst_ignores_low_score_and_dust() -> None:
    scores = [
        _score("w1", 90),
        _score("w2", 90),
        _score("w3", 90),
        _score("w4", 40),
        _score("w5", 90),
    ]
    fills = [
        _buy("w1", "PEPE", "2024-02-01T14:00:00", "a"),
        _buy("w2", "PEPE", "2024-02-01T14:05:00", "b"),
        _buy("w3", "PEPE", "2024-02-01T14:10:00", "c"),
        _buy("w4", "PEPE", "2024-02-01T14:12:00", "d"),
        _buy("w5", "PEPE", "2024-02-01T14:14:00", "e", tag=FillTag.DUST),
    ]
    assert BurstDetector().detect(fills, scores) == []


def test_burst_outside_window_does_not_fire() -> None:
    scores = [_score(w, 90) for w in ("w1", "w2", "w3", "w4")]
    fills = [
        _buy("w1", "PEPE", "2024-02-01T14:00:00", "a"),
        _buy("w2", "PEPE", "2024-02-01T14:05:00", "b"),
        _buy("w3", "PEPE", "2024-02-01T14:10:00", "c"),
        _buy("w4", "PEPE", "2024-02-01T15:00:00", "d"),
    ]
    assert BurstDetector(window_minutes=30).detect(fills, scores) == []


def test_exit_after_trusted_buy() -> None:
    scores = [_score("w1", 92)]
    fills = [
        _buy("w1", "PEPE", "2024-02-01T14:00:00", "b"),
        _sell("w1", "PEPE", "2024-02-15T10:00:00", "s"),
    ]
    bursts = [
        BurstAlert(
            token="PEPE",
            timestamp="2024-02-01T14:00:00",
            wallets=("w1",),
            scores={"w1": 92.0},
            window_minutes=30,
        )
    ]
    alerts = ExitDetector().detect(fills, scores, bursts=bursts)
    assert len(alerts) == 1
    assert alerts[0].wallet_id == "w1"
    assert alerts[0].token == "PEPE"


def test_exit_ignores_untrusted_and_unbought() -> None:
    scores = [_score("w1", 40), _score("w2", 90)]
    fills = [
        _sell("w1", "PEPE", "2024-02-15T10:00:00", "s1"),
        _sell("w2", "PEPE", "2024-02-15T10:00:00", "s2"),
    ]
    assert ExitDetector().detect(fills, scores) == []


def test_burst_rejects_bad_params() -> None:
    with pytest.raises(ValueError):
        BurstDetector(min_wallets=1)
    with pytest.raises(ValueError):
        BurstDetector(window_minutes=0)

def test_overlapping_bursts_on_same_token_merge() -> None:
    wallets = ["w1", "w2", "w3", "w4", "w5"]
    scores = [_score(w, 90) for w in wallets]
    fills = [
        _buy("w1", "PEPE", "2024-02-01T14:00:00", "a"),
        _buy("w2", "PEPE", "2024-02-01T14:05:00", "b"),
        _buy("w3", "PEPE", "2024-02-01T14:10:00", "c"),
        _buy("w4", "PEPE", "2024-02-01T14:15:00", "d"),
        _buy("w5", "PEPE", "2024-02-01T14:20:00", "e"),
    ]
    alerts = BurstDetector().detect(fills, scores)
    assert len(alerts) == 1
    assert set(alerts[0].wallets) == set(wallets)
    assert alerts[0].timestamp == "2024-02-01T14:20:00"
