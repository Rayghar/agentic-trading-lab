"""Wallet judges: deterministic heuristic plus an offline reasoning stub."""

from __future__ import annotations

import math
import statistics
from abc import ABC, abstractmethod
from collections import defaultdict

from agentic_trading_lab.radar.types import FillTag, TaggedFill, WalletScore


class Judge(ABC):
    """Score a wallet from its clean fill book + cost bases."""

    name: str = "judge"

    @abstractmethod
    def score(self, wallet_id: str, fills: list[TaggedFill]) -> WalletScore:
        """Score one wallet. ``fills`` may be the full tagged book."""

    def score_all(self, fills: list[TaggedFill]) -> list[WalletScore]:
        by_wallet: dict[str, list[TaggedFill]] = defaultdict(list)
        for item in fills:
            by_wallet[item.wallet_id].append(item)
        scores = [self.score(wallet_id, items) for wallet_id, items in by_wallet.items()]
        scores.sort(key=lambda s: (-s.score, s.wallet_id))
        return scores


def _clean_for(wallet_id: str, fills: list[TaggedFill]) -> list[TaggedFill]:
    return [
        item
        for item in fills
        if item.wallet_id == wallet_id and item.tag is FillTag.CLEAN
    ]


def _book_stats(clean: list[TaggedFill]) -> tuple[float, float, float, int, int]:
    """Return (hit_rate, realized_pnl, consistency, n_clean, n_closed)."""

    if not clean:
        return 0.0, 0.0, 0.0, 0, 0

    ordered = sorted(clean, key=lambda t: (t.fill.timestamp, t.fill.tx_id))
    qty: dict[str, float] = defaultdict(float)
    cost: dict[str, float] = defaultdict(float)
    last_price: dict[str, float] = {}
    closed_pnl: list[float] = []
    closed_ret: list[float] = []

    for item in ordered:
        fill = item.fill
        last_price[fill.token] = fill.price
        if fill.side == "buy":
            qty[fill.token] += fill.size
            cost[fill.token] += fill.size * fill.price
            continue
        held = qty[fill.token]
        if held <= 1e-15:
            continue
        sold = min(fill.size, held)
        avg = cost[fill.token] / held
        pnl = (fill.price - avg) * sold
        closed_pnl.append(pnl)
        basis = avg * sold
        closed_ret.append(pnl / basis if basis else 0.0)
        qty[fill.token] = held - sold
        cost[fill.token] -= avg * sold
        if qty[fill.token] <= 1e-15:
            qty[fill.token] = 0.0
            cost[fill.token] = 0.0

    unrealized = 0.0
    for token, held in qty.items():
        if held <= 1e-15:
            continue
        avg = cost[token] / held
        mark = last_price.get(token, avg)
        unrealized += (mark - avg) * held

    realized = sum(closed_pnl)
    n_closed = len(closed_pnl)
    hits = sum(1 for pnl in closed_pnl if pnl > 0)
    hit_rate = hits / n_closed if n_closed else 0.0

    if n_closed == 0:
        consistency = 0.5 if unrealized > 0 else 0.0
    elif n_closed == 1:
        consistency = 0.7 if closed_pnl[0] > 0 else 0.25
    else:
        mean_r = statistics.mean(closed_ret)
        std_r = statistics.pstdev(closed_ret)
        consistency = max(0.0, min(1.0, 1.0 - std_r / (abs(mean_r) + std_r + 1e-9)))
        if hit_rate >= 0.99:
            consistency = max(consistency, 0.55)

    return hit_rate, realized + unrealized, consistency, len(clean), n_closed


def _composite(hit_rate: float, pnl: float, consistency: float, n_closed: int) -> float:
    pnl_score = 1.0 / (1.0 + math.exp(-pnl / 3000.0))
    raw = 100.0 * (0.40 * hit_rate + 0.40 * pnl_score + 0.20 * consistency)
    if n_closed >= 3 and hit_rate >= 0.8:
        raw += 5.0
    return max(0.0, min(100.0, raw))


class MockJudge(Judge):
    """Deterministic heuristic: hit rate, PnL, consistency. No API keys."""

    name = "mock-judge"

    def score(self, wallet_id: str, fills: list[TaggedFill]) -> WalletScore:
        clean = _clean_for(wallet_id, fills)
        hit_rate, pnl, consistency, n_clean, n_closed = _book_stats(clean)
        score = _composite(hit_rate, pnl, consistency, n_closed) if n_clean else 0.0
        if n_clean == 0:
            reasoning = (
                f"MockJudge: {wallet_id} has no clean fills after provenance; score 0."
            )
        else:
            reasoning = (
                f"MockJudge: {wallet_id} hit_rate={hit_rate:.1%} pnl={pnl:.2f} "
                f"consistency={consistency:.2f} closed={n_closed} clean={n_clean} "
                f"→ {score:.1f}/100."
            )
        return WalletScore(
            wallet_id=wallet_id,
            score=round(score, 4),
            reasoning=reasoning,
            hit_rate=hit_rate,
            pnl=pnl,
            consistency=consistency,
            n_clean_fills=n_clean,
            n_closed=n_closed,
        )


class ReasoningJudge(Judge):
    """Attaches a narrative string without calling a real LLM API.

    Wraps :class:`MockJudge` (or any inner judge) and rewrites ``reasoning``.
    """

    name = "reasoning-judge"

    def __init__(self, inner: Judge | None = None) -> None:
        self.inner = inner or MockJudge()

    def score(self, wallet_id: str, fills: list[TaggedFill]) -> WalletScore:
        base = self.inner.score(wallet_id, fills)
        if base.score >= 80:
            verdict = "High-conviction copy candidate on the synthetic tape."
        elif base.score >= 50:
            verdict = "Mixed book — watch, do not size as a lead."
        else:
            verdict = "Below copy threshold; ignore for Burst / Exit leads."
        narrative = (
            f"REASONING-JUDGE: Wallet {wallet_id} shows hit_rate={base.hit_rate:.1%}, "
            f"PnL={base.pnl:.2f}, consistency={base.consistency:.2f} over "
            f"{base.n_clean_fills} clean fill(s) ({base.n_closed} closed). "
            f"Composite score {base.score:.1f}/100. {verdict}"
        )
        return WalletScore(
            wallet_id=base.wallet_id,
            score=base.score,
            reasoning=narrative,
            hit_rate=base.hit_rate,
            pnl=base.pnl,
            consistency=base.consistency,
            n_clean_fills=base.n_clean_fills,
            n_closed=base.n_closed,
        )
