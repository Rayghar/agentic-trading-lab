"""Burst detector: clustered high-score buys of the same token."""

from __future__ import annotations

from collections import defaultdict

from agentic_trading_lab.radar.types import (
    BurstAlert,
    FillTag,
    TaggedFill,
    WalletScore,
)
from agentic_trading_lab.radar.util import parse_ts, within_window


class BurstDetector:
    """Alert when ≥N wallets with score ≥threshold buy the same token in a window.

    Defaults match the copy-flow research sketch: 4 wallets, score ≥ 80,
    30-minute window. Only **clean** buys count. Overlapping windows on the
    same token collapse to one alert (union of wallets, last buy time).
    """

    def __init__(
        self,
        min_wallets: int = 4,
        min_score: float = 80.0,
        window_minutes: int = 30,
    ) -> None:
        if min_wallets < 2:
            raise ValueError("min_wallets must be at least 2")
        if not 0.0 <= min_score <= 100.0:
            raise ValueError("min_score must be in [0, 100]")
        if window_minutes <= 0:
            raise ValueError("window_minutes must be positive")
        self.min_wallets = min_wallets
        self.min_score = min_score
        self.window_minutes = window_minutes

    def _merge(self, alerts: list[BurstAlert]) -> list[BurstAlert]:
        """Collapse overlapping clusters on the same token."""

        by_token: dict[str, list[BurstAlert]] = defaultdict(list)
        for alert in alerts:
            by_token[alert.token].append(alert)
        merged: list[BurstAlert] = []
        for token, group in by_token.items():
            group.sort(key=lambda a: a.timestamp)
            current: BurstAlert | None = None
            for alert in group:
                if current is None:
                    current = alert
                    continue
                if within_window(current.timestamp, alert.timestamp, self.window_minutes):
                    wallets = tuple(dict.fromkeys([*current.wallets, *alert.wallets]))
                    scores = dict(current.scores)
                    scores.update(alert.scores)
                    current = BurstAlert(
                        token=token,
                        timestamp=alert.timestamp,
                        wallets=wallets,
                        scores=scores,
                        window_minutes=self.window_minutes,
                        min_score=self.min_score,
                    )
                else:
                    merged.append(current)
                    current = alert
            if current is not None:
                merged.append(current)
        merged.sort(key=lambda a: (a.timestamp, a.token))
        return merged

    def detect(
        self,
        fills: list[TaggedFill],
        scores: list[WalletScore] | dict[str, WalletScore],
    ) -> list[BurstAlert]:
        score_map = scores if isinstance(scores, dict) else {s.wallet_id: s for s in scores}
        qualified: dict[str, list[TaggedFill]] = defaultdict(list)
        for item in fills:
            if item.tag is not FillTag.CLEAN or item.fill.side != "buy":
                continue
            wallet_score = score_map.get(item.wallet_id)
            if wallet_score is None or wallet_score.score < self.min_score:
                continue
            qualified[item.fill.token].append(item)

        raw: list[BurstAlert] = []
        window = self.window_minutes
        for token, items in qualified.items():
            items.sort(key=lambda t: (t.fill.timestamp, t.fill.tx_id))
            left = 0
            emitted: set[frozenset[str]] = set()
            for right, current in enumerate(items):
                right_ts = parse_ts(current.fill.timestamp)
                while left <= right:
                    left_ts = parse_ts(items[left].fill.timestamp)
                    delta_min = (right_ts - left_ts).total_seconds() / 60.0
                    if delta_min <= window:
                        break
                    left += 1
                cluster = items[left : right + 1]
                wallets = tuple(dict.fromkeys(t.wallet_id for t in cluster))
                if len(wallets) < self.min_wallets:
                    continue
                key = frozenset(wallets)
                if key in emitted:
                    continue
                emitted.add(key)
                raw.append(
                    BurstAlert(
                        token=token,
                        timestamp=current.fill.timestamp,
                        wallets=wallets,
                        scores={
                            wid: score_map[wid].score
                            for wid in wallets
                            if wid in score_map
                        },
                        window_minutes=window,
                        min_score=self.min_score,
                    )
                )
        return self._merge(raw)
