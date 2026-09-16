"""Persistent paper-trading account state (demo / simulated only).

PAPER ONLY — NO REAL ORDERS

State lives on disk as JSON under the repo ``data/`` directory by default
(gitignored). This module never talks to a broker.
"""

from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_INITIAL_CASH = 100_000.0

# Repo-root ``data/paper_account.json`` (sibling of the package directory).
_PACKAGE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ACCOUNT_PATH = _PACKAGE_ROOT / "data" / "paper_account.json"
DEFAULT_FX_ACCOUNT_PATH = _PACKAGE_ROOT / "data" / "paper_account_fx.json"

DEFAULT_EQUITY_SYMBOLS = ["AAPL", "MSFT"]
DEFAULT_FX_SYMBOLS = ["EURUSD=X", "GBPUSD=X", "USDJPY=X"]

SCHEMA_VERSION = 1


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


@dataclass
class StrategyParams:
    """Chosen MA crossover (or buy-and-hold) parameters."""

    kind: str = "ma-crossover"  # "ma-crossover" | "buy_and_hold"
    fast: int = 5
    slow: int = 20
    symbol: str | None = None  # set for buy_and_hold baseline wins
    score: float | None = None
    total_return: float | None = None
    max_drawdown: float | None = None
    sharpe: float | None = None
    trade_count: float | None = None
    final_equity: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in asdict(self).items()}

    @classmethod
    def from_dict(cls, raw: dict[str, Any] | None) -> StrategyParams:
        if not raw:
            return cls()
        return cls(
            kind=str(raw.get("kind") or "ma-crossover"),
            fast=int(raw.get("fast", 5)),
            slow=int(raw.get("slow", 20)),
            symbol=raw.get("symbol"),
            score=_opt_float(raw.get("score")),
            total_return=_opt_float(raw.get("total_return")),
            max_drawdown=_opt_float(raw.get("max_drawdown")),
            sharpe=_opt_float(raw.get("sharpe")),
            trade_count=_opt_float(raw.get("trade_count")),
            final_equity=_opt_float(raw.get("final_equity")),
        )


def _opt_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


@dataclass
class PaperAccount:
    """In-memory + on-disk paper account ledger (v1 mark-to-market)."""

    cash: float = DEFAULT_INITIAL_CASH
    positions: dict[str, float] = field(default_factory=dict)
    equity: float = DEFAULT_INITIAL_CASH
    trades: list[dict[str, Any]] = field(default_factory=list)
    last_run: dict[str, Any] = field(default_factory=dict)
    symbols: list[str] = field(default_factory=lambda: list(DEFAULT_EQUITY_SYMBOLS))
    strategy: StrategyParams = field(default_factory=StrategyParams)
    created_at: str = ""
    updated_at: str = ""
    schema_version: int = SCHEMA_VERSION
    initial_cash: float = DEFAULT_INITIAL_CASH
    leaderboard: list[dict[str, Any]] = field(default_factory=list)
    banner: str = "PAPER ONLY — NO REAL ORDERS"
    book: str = "equity"  # "equity" | "fx"
    asset_class: str = "equity"  # "equity" | "forex"

    def __post_init__(self) -> None:
        if not self.created_at:
            self.created_at = _utc_now()
        if not self.updated_at:
            self.updated_at = self.created_at
        if isinstance(self.strategy, dict):
            self.strategy = StrategyParams.from_dict(self.strategy)

    def touch(self) -> None:
        self.updated_at = _utc_now()

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "banner": self.banner,
            "cash": float(self.cash),
            "positions": {k: float(v) for k, v in self.positions.items()},
            "equity": float(self.equity),
            "initial_cash": float(self.initial_cash),
            "trades": list(self.trades),
            "last_run": dict(self.last_run),
            "symbols": list(self.symbols),
            "strategy": self.strategy.to_dict(),
            "leaderboard": list(self.leaderboard),
            "book": self.book,
            "asset_class": self.asset_class,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> PaperAccount:
        return cls(
            cash=float(raw.get("cash", DEFAULT_INITIAL_CASH)),
            positions={str(k): float(v) for k, v in dict(raw.get("positions") or {}).items()},
            equity=float(raw.get("equity", raw.get("cash", DEFAULT_INITIAL_CASH))),
            trades=list(raw.get("trades") or []),
            last_run=dict(raw.get("last_run") or {}),
            symbols=[str(s) for s in (raw.get("symbols") or list(DEFAULT_EQUITY_SYMBOLS))],
            strategy=StrategyParams.from_dict(raw.get("strategy")),
            created_at=str(raw.get("created_at") or ""),
            updated_at=str(raw.get("updated_at") or ""),
            schema_version=int(raw.get("schema_version") or SCHEMA_VERSION),
            initial_cash=float(raw.get("initial_cash", DEFAULT_INITIAL_CASH)),
            leaderboard=list(raw.get("leaderboard") or []),
            banner=str(raw.get("banner") or "PAPER ONLY — NO REAL ORDERS"),
            book=str(raw.get("book") or "equity"),
            asset_class=str(raw.get("asset_class") or "equity"),
        )


def default_account_path() -> Path:
    return DEFAULT_ACCOUNT_PATH


def default_fx_account_path() -> Path:
    return DEFAULT_FX_ACCOUNT_PATH


def new_account(
    cash: float = DEFAULT_INITIAL_CASH,
    symbols: list[str] | None = None,
    *,
    book: str = "equity",
    asset_class: str = "equity",
) -> PaperAccount:
    now = _utc_now()
    if symbols is None:
        symbols = list(DEFAULT_FX_SYMBOLS if book == "fx" or asset_class == "forex" else DEFAULT_EQUITY_SYMBOLS)
    return PaperAccount(
        cash=cash,
        equity=cash,
        initial_cash=cash,
        positions={},
        trades=[],
        symbols=list(symbols),
        strategy=StrategyParams(),
        created_at=now,
        updated_at=now,
        book=book,
        asset_class=asset_class,
    )


def load_account(
    path: Path | str | None = None,
    *,
    default_symbols: list[str] | None = None,
    book: str = "equity",
    asset_class: str = "equity",
    cash: float = DEFAULT_INITIAL_CASH,
) -> PaperAccount:
    """Load paper account JSON, or return a fresh $100k account if missing."""

    target = Path(path) if path is not None else DEFAULT_ACCOUNT_PATH
    if not target.exists():
        return new_account(
            cash=cash,
            symbols=default_symbols,
            book=book,
            asset_class=asset_class,
        )
    with target.open("r", encoding="utf-8") as fh:
        raw = json.load(fh)
    if not isinstance(raw, dict):
        raise ValueError(f"Paper account at {target} is not a JSON object")
    return PaperAccount.from_dict(raw)


def save_account(account: PaperAccount, path: Path | str | None = None) -> Path:
    """Persist account state (creates parent dirs). Returns the path written."""

    target = Path(path) if path is not None else DEFAULT_ACCOUNT_PATH
    account.touch()
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = account.to_dict()
    tmp = target.with_suffix(target.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, sort_keys=False)
        fh.write("\n")
    tmp.replace(target)
    return target


def trade_record_from_fill(trade: Any) -> dict[str, Any]:
    """Serialize a :class:`~agentic_trading_lab.types.Trade` (or duck-typed fill)."""

    side = getattr(trade, "side", None)
    side_val = side.value if hasattr(side, "value") else str(side)
    return {
        "timestamp": str(getattr(trade, "timestamp", "")),
        "symbol": str(getattr(trade, "symbol", "")),
        "side": side_val,
        "quantity": float(getattr(trade, "quantity", 0.0)),
        "price": float(getattr(trade, "price", 0.0)),
        "commission": float(getattr(trade, "commission", 0.0)),
        "slippage": float(getattr(trade, "slippage", 0.0)),
    }


def apply_session_result(
    account: PaperAccount,
    *,
    final_equity: float,
    cash: float | None = None,
    positions: dict[str, float] | None = None,
    trades: list[Any] | None = None,
    metrics: dict[str, float] | None = None,
    symbols: list[str] | None = None,
    strategy: StrategyParams | None = None,
    source: str = "trade_paper",
    period: str | int | None = None,
    extra: dict[str, Any] | None = None,
) -> PaperAccount:
    """Update account from a paper-live / optimize session (mark-to-market v1)."""

    account = deepcopy(account)
    account.equity = float(final_equity)
    if cash is not None:
        account.cash = float(cash)
    else:
        # Best-effort: if we hold no positions, cash ≈ equity.
        if not positions:
            account.cash = float(final_equity)
    if positions is not None:
        account.positions = {str(k): float(v) for k, v in positions.items()}
    if trades is not None:
        serialized = [
            t if isinstance(t, dict) else trade_record_from_fill(t) for t in trades
        ]
        account.trades = serialized
    if symbols is not None:
        account.symbols = list(symbols)
    if strategy is not None:
        account.strategy = strategy
    account.last_run = {
        "at": _utc_now(),
        "source": source,
        "period": period,
        "metrics": dict(metrics or {}),
        "final_equity": float(final_equity),
        "strategy": account.strategy.to_dict(),
    }
    if extra:
        account.last_run.update(extra)
    account.touch()
    return account
