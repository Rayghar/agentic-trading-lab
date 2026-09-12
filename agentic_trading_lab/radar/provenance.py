"""Filter fake, dust, and seeded fills; tag the rest as clean."""

from __future__ import annotations

from collections import defaultdict

from agentic_trading_lab.radar.resolver import Resolver
from agentic_trading_lab.radar.types import Fill, FillTag, TaggedFill
from agentic_trading_lab.radar.util import parse_ts


class ProvenanceFilter:
    """Offline provenance gate for the synthetic tape.

    * **fake** — zero/negative size or price, or a ``fake-`` / ``reject-`` tx id
    * **dust** — size below ``dust_threshold``
    * **seeded** — same funder → many wallets buying the same new token
    * **clean** — everything that survives the three gates
    """

    def __init__(
        self,
        resolver: Resolver | None = None,
        dust_threshold: float = 1.0,
        seeded_min_wallets: int = 3,
        fake_prefixes: tuple[str, ...] = ("fake-", "reject-", "fake_", "reject_"),
    ) -> None:
        if dust_threshold < 0:
            raise ValueError("dust_threshold must be non-negative")
        if seeded_min_wallets < 2:
            raise ValueError("seeded_min_wallets must be at least 2")
        self.resolver = resolver or Resolver()
        self.dust_threshold = dust_threshold
        self.seeded_min_wallets = seeded_min_wallets
        self.fake_prefixes = tuple(p.lower() for p in fake_prefixes)

    def _is_fake(self, fill: Fill) -> str | None:
        tx = fill.tx_id.lower()
        if any(tx.startswith(prefix) for prefix in self.fake_prefixes):
            return f"tx_id {fill.tx_id!r} matches a fake/reject prefix"
        if fill.size <= 0:
            return f"zero/negative size ({fill.size})"
        if fill.price <= 0:
            return f"zero/negative price ({fill.price})"
        return None

    def _is_dust(self, fill: Fill) -> str | None:
        if 0 < fill.size < self.dust_threshold:
            return f"size {fill.size} below dust threshold {self.dust_threshold}"
        return None

    def _seeded_tx_ids(self, candidates: list[tuple[Fill, str]]) -> dict[str, str]:
        """Return tx_id → reason for seeded buys."""

        buys_by_token: dict[str, list[tuple[Fill, str, str]]] = defaultdict(list)
        first_seen: dict[str, str] = {}
        for fill, wallet_id in candidates:
            prev = first_seen.get(fill.token)
            if prev is None or parse_ts(fill.timestamp) < parse_ts(prev):
                first_seen[fill.token] = fill.timestamp
            if fill.side != "buy":
                continue
            profile = self.resolver.profile(wallet_id)
            funder = profile.funder if profile else None
            if not funder:
                continue
            buys_by_token[fill.token].append((fill, wallet_id, funder))

        seeded: dict[str, str] = {}
        for token, rows in buys_by_token.items():
            by_funder: dict[str, set[str]] = defaultdict(set)
            for _fill, wallet_id, funder in rows:
                by_funder[funder].add(wallet_id)
            for funder, wallets in by_funder.items():
                if len(wallets) < self.seeded_min_wallets:
                    continue
                # "New" token: no buy from a wallet *not* funded by this funder
                # before (or with) the first clustered buy.
                cluster_ts = [
                    parse_ts(fill.timestamp)
                    for fill, wid, fnd in rows
                    if fnd == funder
                ]
                if not cluster_ts:
                    continue
                earliest = min(cluster_ts)
                outsider = False
                for fill, wallet_id in candidates:
                    if fill.token != token or fill.side != "buy":
                        continue
                    profile = self.resolver.profile(wallet_id)
                    other = profile.funder if profile else None
                    if other == funder:
                        continue
                    if parse_ts(fill.timestamp) <= earliest:
                        outsider = True
                        break
                if outsider:
                    continue
                reason = (
                    f"seeded pattern: funder {funder} → {len(wallets)} wallets "
                    f"buying new token {token}"
                )
                for fill, _wid, fnd in rows:
                    if fnd == funder:
                        seeded[fill.tx_id] = reason
        return seeded

    def tag(self, fills: list[Fill]) -> list[TaggedFill]:
        resolved: list[tuple[Fill, str]] = []
        prelim: list[tuple[Fill, str, FillTag, str]] = []
        survivors: list[tuple[Fill, str]] = []

        for fill in fills:
            wallet_id = self.resolver.resolve(fill.wallet)
            resolved.append((fill, wallet_id))
            fake_reason = self._is_fake(fill)
            if fake_reason:
                prelim.append((fill, wallet_id, FillTag.FAKE, fake_reason))
                continue
            dust_reason = self._is_dust(fill)
            if dust_reason:
                prelim.append((fill, wallet_id, FillTag.DUST, dust_reason))
                continue
            survivors.append((fill, wallet_id))
            prelim.append((fill, wallet_id, FillTag.CLEAN, "passed provenance filters"))

        seeded = self._seeded_tx_ids(survivors)
        tagged: list[TaggedFill] = []
        for fill, wallet_id, tag, reason in prelim:
            if tag is FillTag.CLEAN and fill.tx_id in seeded:
                tag = FillTag.SEEDED
                reason = seeded[fill.tx_id]
            tagged.append(
                TaggedFill(fill=fill, wallet_id=wallet_id, tag=tag, reason=reason)
            )
        return tagged

    def clean(self, fills: list[Fill]) -> list[TaggedFill]:
        return [t for t in self.tag(fills) if t.tag is FillTag.CLEAN]
