"""Provenance filter: fake, dust, seeded, clean."""

from __future__ import annotations

from agentic_trading_lab.radar.provenance import ProvenanceFilter
from agentic_trading_lab.radar.resolver import Resolver
from agentic_trading_lab.radar.types import Fill, FillTag, WalletProfile


def _fill(**kwargs) -> Fill:
    base = dict(
        timestamp="2024-01-30T10:00:00",
        wallet="w1",
        token="AAA",
        side="buy",
        size=10.0,
        price=1.0,
        tx_id="tx",
    )
    base.update(kwargs)
    return Fill(**base)


def test_zero_size_and_prefix_are_fake() -> None:
    filt = ProvenanceFilter()
    tagged = filt.tag(
        [
            _fill(tx_id="z1", size=0.0),
            _fill(tx_id="fake-wash", size=5.0, price=1.0),
            _fill(tx_id="reject-me", size=5.0, price=1.0),
            _fill(tx_id="zpx", size=5.0, price=0.0),
        ]
    )
    assert all(t.tag is FillTag.FAKE for t in tagged)


def test_small_size_is_dust() -> None:
    filt = ProvenanceFilter(dust_threshold=1.0)
    tagged = filt.tag([_fill(tx_id="d1", size=0.2)])
    assert tagged[0].tag is FillTag.DUST
    assert "dust" in tagged[0].reason


def test_normal_fill_is_clean() -> None:
    filt = ProvenanceFilter(dust_threshold=1.0)
    tagged = filt.tag([_fill(tx_id="c1", size=25.0, price=2.0)])
    assert tagged[0].tag is FillTag.CLEAN
    assert filt.clean([_fill(tx_id="c1", size=25.0, price=2.0)])


def test_seeded_cluster_same_funder_new_token() -> None:
    resolver = Resolver(
        [
            WalletProfile("0xS1", "s1", funder="0xFUND"),
            WalletProfile("0xS2", "s2", funder="0xFUND"),
            WalletProfile("0xS3", "s3", funder="0xFUND"),
            WalletProfile("0xAAA1", "whale"),
        ]
    )
    filt = ProvenanceFilter(resolver=resolver, seeded_min_wallets=3)
    fills = [
        _fill(tx_id="s1", wallet="s1", token="NEWCOIN", timestamp="2024-01-30T10:00:00"),
        _fill(tx_id="s2", wallet="s2", token="NEWCOIN", timestamp="2024-01-30T10:01:00"),
        _fill(tx_id="s3", wallet="s3", token="NEWCOIN", timestamp="2024-01-30T10:02:00"),
        _fill(tx_id="w1", wallet="whale", token="ETH", timestamp="2024-01-10T10:00:00"),
    ]
    tagged = {t.fill.tx_id: t for t in filt.tag(fills)}
    assert tagged["s1"].tag is FillTag.SEEDED
    assert tagged["s2"].tag is FillTag.SEEDED
    assert tagged["s3"].tag is FillTag.SEEDED
    assert tagged["w1"].tag is FillTag.CLEAN


def test_seeded_skipped_if_outsider_already_traded() -> None:
    resolver = Resolver(
        [
            WalletProfile("0xS1", "s1", funder="0xFUND"),
            WalletProfile("0xS2", "s2", funder="0xFUND"),
            WalletProfile("0xS3", "s3", funder="0xFUND"),
            WalletProfile("0xAAA1", "whale"),
        ]
    )
    filt = ProvenanceFilter(resolver=resolver, seeded_min_wallets=3)
    fills = [
        _fill(tx_id="w1", wallet="whale", token="NEWCOIN", timestamp="2024-01-29T09:00:00"),
        _fill(tx_id="s1", wallet="s1", token="NEWCOIN", timestamp="2024-01-30T10:00:00"),
        _fill(tx_id="s2", wallet="s2", token="NEWCOIN", timestamp="2024-01-30T10:01:00"),
        _fill(tx_id="s3", wallet="s3", token="NEWCOIN", timestamp="2024-01-30T10:02:00"),
    ]
    tags = {t.fill.tx_id: t.tag for t in filt.tag(fills)}
    assert tags["s1"] is FillTag.CLEAN
    assert tags["w1"] is FillTag.CLEAN
