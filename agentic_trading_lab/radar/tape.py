"""Fill tape: in-memory or sqlite ledger plus a FakeChain demo feed."""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import Iterable, Protocol

from agentic_trading_lab.radar.types import Fill


class FillFeed(Protocol):
    """Anything the tape can poll — FakeChain is the bundled implementation."""

    def emit(self) -> Fill | None: ...


class FakeChain:
    """Deterministic synthetic chain that emits pre-seeded fills every N ms.

    Research/demo fixture only — no RPC, no mempool, no live keys.
    """

    def __init__(self, fills: Iterable[Fill], interval_ms: int = 0) -> None:
        if interval_ms < 0:
            raise ValueError("interval_ms must be non-negative")
        self._fills = list(fills)
        self._interval_ms = interval_ms
        self._idx = 0

    @property
    def remaining(self) -> int:
        return max(0, len(self._fills) - self._idx)

    def reset(self) -> None:
        self._idx = 0

    def emit(self) -> Fill | None:
        if self._idx >= len(self._fills):
            return None
        if self._idx > 0 and self._interval_ms > 0:
            time.sleep(self._interval_ms / 1000.0)
        fill = self._fills[self._idx]
        self._idx += 1
        return fill


class Tape:
    """Append-only fill ledger. ``sqlite_path=None`` keeps it in memory."""

    def __init__(self, sqlite_path: str | Path | None = None) -> None:
        self._sqlite_path = Path(sqlite_path) if sqlite_path not in (None, "") else None
        self._memory: list[Fill] = []
        self._seen: set[str] = set()
        self._conn: sqlite3.Connection | None = None
        if self._sqlite_path is not None:
            self._init_sqlite()

    def _init_sqlite(self) -> None:
        path = self._sqlite_path
        assert path is not None
        if str(path) != ":memory:":
            path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path))
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS fills (
                tx_id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                wallet TEXT NOT NULL,
                token TEXT NOT NULL,
                side TEXT NOT NULL,
                size REAL NOT NULL,
                price REAL NOT NULL
            )
            """
        )
        self._conn.commit()
        rows = self._conn.execute(
            "SELECT timestamp, wallet, token, side, size, price, tx_id FROM fills"
        ).fetchall()
        for row in rows:
            fill = Fill(*row)
            self._memory.append(fill)
            self._seen.add(fill.tx_id)

    def ingest(self, fill: Fill) -> bool:
        """Insert ``fill``. Returns False if ``tx_id`` was already on the tape."""

        if fill.tx_id in self._seen:
            return False
        self._memory.append(fill)
        self._seen.add(fill.tx_id)
        if self._conn is not None:
            self._conn.execute(
                "INSERT OR IGNORE INTO fills "
                "(tx_id, timestamp, wallet, token, side, size, price) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    fill.tx_id,
                    fill.timestamp,
                    fill.wallet,
                    fill.token,
                    fill.side,
                    fill.size,
                    fill.price,
                ),
            )
            self._conn.commit()
        return True

    def ingest_batch(self, fills: Iterable[Fill]) -> int:
        return sum(1 for fill in fills if self.ingest(fill))

    def poll(self, feed: FillFeed, max_events: int = 1) -> list[Fill]:
        """Pull up to ``max_events`` fills from a FakeChain (or any FillFeed)."""

        if max_events < 1:
            raise ValueError("max_events must be at least 1")
        got: list[Fill] = []
        for _ in range(max_events):
            fill = feed.emit()
            if fill is None:
                break
            self.ingest(fill)
            got.append(fill)
        return got

    def all_fills(self) -> list[Fill]:
        return list(self._memory)

    def fills_for(
        self,
        wallet: str | None = None,
        token: str | None = None,
        side: str | None = None,
    ) -> list[Fill]:
        out: list[Fill] = []
        for fill in self._memory:
            if wallet is not None and fill.wallet != wallet:
                continue
            if token is not None and fill.token != token:
                continue
            if side is not None and fill.side != side.lower():
                continue
            out.append(fill)
        return out

    def __len__(self) -> int:
        return len(self._memory)

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None
