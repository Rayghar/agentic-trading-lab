"""Exit detector: trusted buyers flattening a watched token."""

from __future__ import annotations

from agentic_trading_lab.radar.types import (
    BurstAlert,
    ExitAlert,
    FillTag,
    TaggedFill,
    WalletScore,
)
from agentic_trading_lab.radar.util import parse_ts


class ExitDetector:
    """Emit an ExitAlert when a previously trusted buyer sells a token.

    If ``bursts`` (or ``watch_tokens``) is provided, only those tokens are
    watched — the usual copy-flow setting. With neither, any token a trusted
    wallet bought and later sold is reported.
    """

    def __init__(self, min_score: float = 80.0) -> None:
        if not 0.0 <= min_score <= 100.0:
            raise ValueError("min_score must be in [0, 100]")
        self.min_score = min_score

    def detect(
        self,
        fills: list[TaggedFill],
        scores: list[WalletScore] | dict[str, WalletScore],
        bursts: list[BurstAlert] | None = None,
        watch_tokens: set[str] | None = None,
    ) -> list[ExitAlert]:
        score_map = scores if isinstance(scores, dict) else {s.wallet_id: s for s in scores}
        watched: set[str] | None
        if watch_tokens is not None:
            watched = set(watch_tokens)
        elif bursts:
            watched = {alert.token for alert in bursts}
        else:
            watched = None

        trusted_buys: dict[tuple[str, str], str] = {}
        alerts: list[ExitAlert] = []
        ordered = sorted(fills, key=lambda t: (t.fill.timestamp, t.fill.tx_id))
        for item in ordered:
            if item.tag is not FillTag.CLEAN:
                continue
            wallet_score = score_map.get(item.wallet_id)
            if wallet_score is None or wallet_score.score < self.min_score:
                continue
            token = item.fill.token
            if watched is not None and token not in watched:
                continue
            key = (item.wallet_id, token)
            if item.fill.side == "buy":
                trusted_buys.setdefault(key, item.fill.timestamp)
                continue
            bought_at = trusted_buys.get(key)
            if bought_at is None:
                continue
            if parse_ts(item.fill.timestamp) < parse_ts(bought_at):
                continue
            alerts.append(
                ExitAlert(
                    token=token,
                    timestamp=item.fill.timestamp,
                    wallet_id=item.wallet_id,
                    score=wallet_score.score,
                    size=item.fill.size,
                    price=item.fill.price,
                    tx_id=item.fill.tx_id,
                )
            )
        alerts.sort(key=lambda a: (a.timestamp, a.wallet_id, a.token))
        return alerts
