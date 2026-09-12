"""Domain types for the wallet Radar research pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class FillTag(str, Enum):
    CLEAN = "clean"
    DUST = "dust"
    FAKE = "fake"
    SEEDED = "seeded"


@dataclass(frozen=True)
class WalletProfile:
    """Display identity mapped to a canonical wallet id."""

    wallet_id: str
    display_name: str
    aliases: tuple[str, ...] = ()
    funder: str | None = None
    tags: tuple[str, ...] = ()

    def all_names(self) -> tuple[str, ...]:
        names = (self.wallet_id, self.display_name, *self.aliases)
        return tuple(n for n in names if n)


@dataclass(frozen=True)
class Fill:
    """A single synthetic fill event on the tape."""

    timestamp: str
    wallet: str
    token: str
    side: str
    size: float
    price: float
    tx_id: str

    def __post_init__(self) -> None:
        side = self.side.lower()
        if side not in {"buy", "sell"}:
            raise ValueError(f"Fill.side must be 'buy' or 'sell', got {self.side!r}")
        object.__setattr__(self, "side", side)
        if not self.tx_id:
            raise ValueError("Fill.tx_id is required")
        if not self.token:
            raise ValueError("Fill.token is required")

    @property
    def notional(self) -> float:
        return self.size * self.price


@dataclass(frozen=True)
class TaggedFill:
    """A fill after resolver + provenance tagging."""

    fill: Fill
    wallet_id: str
    tag: FillTag
    reason: str


@dataclass(frozen=True)
class WalletScore:
    """0–100 wallet quality score plus the heuristic breakdown."""

    wallet_id: str
    score: float
    reasoning: str
    hit_rate: float
    pnl: float
    consistency: float
    n_clean_fills: int
    n_closed: int = 0

    def __post_init__(self) -> None:
        if not 0.0 <= self.score <= 100.0:
            raise ValueError("WalletScore.score must be in [0, 100]")
        if not 0.0 <= self.hit_rate <= 1.0:
            raise ValueError("WalletScore.hit_rate must be in [0, 1]")
        if not 0.0 <= self.consistency <= 1.0:
            raise ValueError("WalletScore.consistency must be in [0, 1]")


@dataclass(frozen=True)
class BurstAlert:
    """Cluster of high-score wallets buying the same token in a window."""

    token: str
    timestamp: str
    wallets: tuple[str, ...]
    scores: dict[str, float]
    window_minutes: int
    min_score: float = 80.0


@dataclass(frozen=True)
class ExitAlert:
    """A previously trusted buyer flattening a watched token."""

    token: str
    timestamp: str
    wallet_id: str
    score: float
    size: float
    price: float
    tx_id: str = ""


@dataclass
class RadarResult:
    """Full pipeline output for demos, tests, and CopyFlowAgent."""

    tagged: list[TaggedFill]
    scores: list[WalletScore]
    bursts: list[BurstAlert]
    exits: list[ExitAlert]

    def score_map(self) -> dict[str, WalletScore]:
        return {s.wallet_id: s for s in self.scores}

    def tag_counts(self) -> dict[str, int]:
        counts = {tag.value: 0 for tag in FillTag}
        for item in self.tagged:
            counts[item.tag.value] += 1
        return counts

    def clean_fills(self) -> list[TaggedFill]:
        return [t for t in self.tagged if t.tag is FillTag.CLEAN]
