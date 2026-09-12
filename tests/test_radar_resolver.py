"""Resolver: display names and aliases → canonical wallet ids."""

from __future__ import annotations

from pathlib import Path

import pytest

from agentic_trading_lab.radar.loader import SAMPLE_WALLETS_CSV, load_sample_wallets
from agentic_trading_lab.radar.resolver import Resolver
from agentic_trading_lab.radar.types import Fill, WalletProfile


def _resolver() -> Resolver:
    return Resolver(
        [
            WalletProfile(
                wallet_id="0xAAA1",
                display_name="whale_alpha",
                aliases=("alpha.eth", "WhaleAlpha"),
            )
        ]
    )


def test_resolve_display_name_and_aliases() -> None:
    r = _resolver()
    assert r.resolve("whale_alpha") == "0xAAA1"
    assert r.resolve("alpha.eth") == "0xAAA1"
    assert r.resolve("WhaleAlpha") == "0xAAA1"
    assert r.resolve("WHALE_ALPHA") == "0xAAA1"
    assert r.same_identity("alpha.eth", "WhaleAlpha")


def test_unknown_name_passthrough() -> None:
    r = Resolver()
    assert r.resolve("0xDEAD") == "0xDEAD"
    assert r.profile("0xDEAD") is None


def test_empty_name_rejected() -> None:
    with pytest.raises(ValueError):
        Resolver().resolve("   ")


def test_detect_returns_id_and_aliases() -> None:
    r = _resolver()
    wallet_id, names = r.detect("alpha.eth")
    assert wallet_id == "0xAAA1"
    assert "whale_alpha" in names
    assert "alpha.eth" in names


def test_alias_collision_rejected() -> None:
    r = _resolver()
    with pytest.raises(ValueError, match="already bound"):
        r.register(
            WalletProfile(wallet_id="0xOTHER", display_name="x", aliases=("alpha.eth",))
        )


def test_canonicalize_fill_rewrites_wallet() -> None:
    r = _resolver()
    fill = Fill(
        timestamp="2024-01-01T00:00:00",
        wallet="alpha.eth",
        token="ETH",
        side="buy",
        size=1,
        price=10,
        tx_id="t1",
    )
    assert r.canonicalize_fill(fill).wallet == "0xAAA1"


def test_sample_registry_loads() -> None:
    assert SAMPLE_WALLETS_CSV.is_file()
    r = load_sample_wallets()
    assert len(r) >= 8
    assert r.resolve("whale_alpha") == "0xAAA1"
    assert r.resolve("sybil_1") == "0xS001"
    assert r.profile("sybil_1").funder == "0xFUND"


def test_from_csv_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        Resolver.from_csv(tmp_path / "missing.csv")
