"""Map display profiles and aliases to canonical wallet IDs."""

from __future__ import annotations

import csv
from pathlib import Path

from agentic_trading_lab.radar.types import Fill, WalletProfile


def _norm(name: str) -> str:
    return name.strip().lower()


class Resolver:
    """Synthetic registry: display name / alias → canonical wallet id."""

    def __init__(self, profiles: list[WalletProfile] | None = None) -> None:
        self._by_id: dict[str, WalletProfile] = {}
        self._index: dict[str, str] = {}
        for profile in profiles or []:
            self.register(profile)

    def register(self, profile: WalletProfile) -> None:
        if not profile.wallet_id:
            raise ValueError("WalletProfile.wallet_id is required")
        self._by_id[profile.wallet_id] = profile
        for name in profile.all_names():
            key = _norm(name)
            existing = self._index.get(key)
            if existing and existing != profile.wallet_id:
                raise ValueError(
                    f"Alias {name!r} already bound to {existing}, "
                    f"cannot rebind to {profile.wallet_id}"
                )
            self._index[key] = profile.wallet_id

    def resolve(self, display_or_alias: str) -> str:
        """Return the canonical id, or the stripped input if unknown."""

        if not display_or_alias or not display_or_alias.strip():
            raise ValueError("cannot resolve an empty wallet name")
        raw = display_or_alias.strip()
        return self._index.get(_norm(raw), raw)

    def profile(self, display_or_alias: str) -> WalletProfile | None:
        wallet_id = self.resolve(display_or_alias)
        return self._by_id.get(wallet_id)

    def aliases(self, display_or_alias: str) -> tuple[str, ...]:
        """All known names that share the same canonical identity."""

        profile = self.profile(display_or_alias)
        if profile is None:
            name = display_or_alias.strip()
            return (name,) if name else ()
        return profile.all_names()

    def same_identity(self, left: str, right: str) -> bool:
        return self.resolve(left) == self.resolve(right)

    def detect(self, name: str) -> tuple[str, tuple[str, ...]]:
        """Resolve ``name`` and list every alias of that identity."""

        wallet_id = self.resolve(name)
        return wallet_id, self.aliases(wallet_id)

    def canonicalize_fill(self, fill: Fill) -> Fill:
        wallet_id = self.resolve(fill.wallet)
        if wallet_id == fill.wallet:
            return fill
        return Fill(
            timestamp=fill.timestamp,
            wallet=wallet_id,
            token=fill.token,
            side=fill.side,
            size=fill.size,
            price=fill.price,
            tx_id=fill.tx_id,
        )

    def __len__(self) -> int:
        return len(self._by_id)

    def __contains__(self, name: str) -> bool:
        return _norm(name) in self._index

    def profiles(self) -> list[WalletProfile]:
        return list(self._by_id.values())

    @classmethod
    def from_csv(cls, path: str | Path) -> Resolver:
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(f"wallet registry not found: {path}")
        profiles: list[WalletProfile] = []
        with path.open(newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                raise ValueError("wallet CSV has no header")
            required = {"wallet_id", "display_name"}
            missing = required - set(reader.fieldnames)
            if missing:
                raise ValueError(f"wallet CSV missing columns: {sorted(missing)}")
            for row in reader:
                aliases_raw = (row.get("aliases") or "").strip()
                aliases = tuple(
                    part.strip() for part in aliases_raw.split("|") if part.strip()
                )
                funder = (row.get("funder") or "").strip() or None
                tags_raw = (row.get("tags") or "").strip()
                tags = tuple(part.strip() for part in tags_raw.split("|") if part.strip())
                profiles.append(
                    WalletProfile(
                        wallet_id=row["wallet_id"].strip(),
                        display_name=row["display_name"].strip(),
                        aliases=aliases,
                        funder=funder,
                        tags=tags,
                    )
                )
        return cls(profiles)
