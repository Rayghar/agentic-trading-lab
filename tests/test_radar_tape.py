"""Tape ledger + FakeChain poll tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from agentic_trading_lab.radar.tape import FakeChain, Tape
from agentic_trading_lab.radar.types import Fill


def _fill(tx: str, wallet: str = "0xAAA1", token: str = "ETH") -> Fill:
    return Fill(
        timestamp="2024-01-10T10:00:00",
        wallet=wallet,
        token=token,
        side="buy",
        size=1.0,
        price=10.0,
        tx_id=tx,
    )


def test_ingest_single_and_duplicate() -> None:
    tape = Tape()
    assert tape.ingest(_fill("tx1")) is True
    assert tape.ingest(_fill("tx1")) is False
    assert len(tape) == 1


def test_ingest_batch_and_query() -> None:
    tape = Tape()
    n = tape.ingest_batch(
        [
            _fill("a", token="ETH"),
            _fill("b", token="SOL", wallet="0xBBB2"),
            _fill("c", token="ETH", wallet="0xBBB2"),
        ]
    )
    assert n == 3
    assert len(tape.fills_for(token="ETH")) == 2
    assert len(tape.fills_for(wallet="0xBBB2")) == 2
    assert len(tape.fills_for(wallet="0xBBB2", token="SOL")) == 1


def test_sqlite_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "tape.db"
    tape = Tape(sqlite_path=path)
    tape.ingest(_fill("s1"))
    tape.close()
    again = Tape(sqlite_path=path)
    assert len(again) == 1
    assert again.all_fills()[0].tx_id == "s1"
    again.close()


def test_fake_chain_and_poll() -> None:
    fills = [_fill("p1"), _fill("p2"), _fill("p3")]
    chain = FakeChain(fills, interval_ms=0)
    tape = Tape()
    got = tape.poll(chain, max_events=2)
    assert [f.tx_id for f in got] == ["p1", "p2"]
    assert len(tape) == 2
    assert chain.remaining == 1
    rest = tape.poll(chain, max_events=5)
    assert [f.tx_id for f in rest] == ["p3"]
    assert chain.emit() is None
    chain.reset()
    assert chain.emit() is not None


def test_poll_rejects_zero_max() -> None:
    with pytest.raises(ValueError):
        Tape().poll(FakeChain([]), max_events=0)


def test_fake_chain_rejects_negative_interval() -> None:
    with pytest.raises(ValueError):
        FakeChain([], interval_ms=-1)
