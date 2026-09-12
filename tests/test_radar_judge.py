"""MockJudge + ReasoningJudge scoring tests."""

from __future__ import annotations

from agentic_trading_lab.radar.judge import MockJudge, ReasoningJudge
from agentic_trading_lab.radar.types import Fill, FillTag, TaggedFill


def _tf(wallet: str, token: str, side: str, size: float, price: float, ts: str, tx: str, tag=FillTag.CLEAN) -> TaggedFill:
    fill = Fill(timestamp=ts, wallet=wallet, token=token, side=side, size=size, price=price, tx_id=tx)
    return TaggedFill(fill=fill, wallet_id=wallet, tag=tag, reason="test")


def _winner_book(wallet: str = "0xWIN") -> list[TaggedFill]:
    return [
        _tf(wallet, "ETH", "buy", 10, 2000, "2024-01-10T10:00:00", "b1"),
        _tf(wallet, "ETH", "sell", 10, 2400, "2024-01-18T10:00:00", "s1"),
        _tf(wallet, "SOL", "buy", 50, 80, "2024-01-12T10:00:00", "b2"),
        _tf(wallet, "SOL", "sell", 50, 110, "2024-01-22T10:00:00", "s2"),
        _tf(wallet, "BONK", "buy", 1_000_000_000, 0.000012, "2024-01-14T10:00:00", "b3"),
        _tf(wallet, "BONK", "sell", 1_000_000_000, 0.000022, "2024-01-25T10:00:00", "s3"),
    ]


def test_winner_scores_high() -> None:
    score = MockJudge().score("0xWIN", _winner_book())
    assert 80 <= score.score <= 100
    assert score.hit_rate == 1.0
    assert score.pnl > 0
    assert score.n_closed == 3
    assert "hit_rate" in score.reasoning


def test_loser_scores_low() -> None:
    book = [
        _tf("0xLOSE", "ETH", "buy", 5, 2400, "2024-01-18T10:00:00", "b1"),
        _tf("0xLOSE", "ETH", "sell", 5, 2000, "2024-01-28T10:00:00", "s1"),
    ]
    score = MockJudge().score("0xLOSE", book)
    assert score.score < 50
    assert score.hit_rate == 0.0
    assert score.pnl < 0


def test_no_clean_fills_scores_zero() -> None:
    book = [
        _tf("0xBOT", "ETH", "buy", 0.1, 10, "2024-01-01T00:00:00", "d1", tag=FillTag.DUST)
    ]
    score = MockJudge().score("0xBOT", book)
    assert score.score == 0
    assert score.n_clean_fills == 0


def test_mock_judge_is_deterministic() -> None:
    book = _winner_book()
    a = MockJudge().score("0xWIN", book)
    b = MockJudge().score("0xWIN", book)
    assert a == b


def test_reason_judge_wraps_without_llm() -> None:
    book = _winner_book()
    score = ReasoningJudge().score("0xWIN", book)
    assert 80 <= score.score <= 100
    assert score.reasoning.startswith("REASONING-JUDGE:")
    assert "copy candidate" in score.reasoning.lower() or "Composite score" in score.reasoning


def test_score_all_sorts_descending() -> None:
    fills = _winner_book("0xWIN") + [
        _tf("0xLOSE", "ETH", "buy", 5, 2400, "2024-01-18T10:00:00", "lb"),
        _tf("0xLOSE", "ETH", "sell", 5, 2000, "2024-01-28T10:00:00", "ls"),
    ]
    scores = MockJudge().score_all(fills)
    assert scores[0].wallet_id == "0xWIN"
    assert scores[0].score >= scores[-1].score
