"""Load bundled synthetic wallet + fill CSVs."""

from __future__ import annotations

import csv
from pathlib import Path

from agentic_trading_lab.radar.resolver import Resolver
from agentic_trading_lab.radar.types import Fill

DATA_DIR = Path(__file__).resolve().parent / "data"
SAMPLE_WALLETS_CSV = DATA_DIR / "wallets.csv"
SAMPLE_FILLS_CSV = DATA_DIR / "fills.csv"


def load_fills_csv(path: str | Path) -> list[Fill]:
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"fills CSV not found: {path}")
    fills: list[Fill] = []
    with path.open(newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("fills CSV has no header")
        required = {"timestamp", "wallet", "token", "side", "size", "price", "tx_id"}
        missing = required - set(reader.fieldnames)
        if missing:
            raise ValueError(f"fills CSV missing columns: {sorted(missing)}")
        for row in reader:
            fills.append(
                Fill(
                    timestamp=row["timestamp"].strip(),
                    wallet=row["wallet"].strip(),
                    token=row["token"].strip(),
                    side=row["side"].strip(),
                    size=float(row["size"]),
                    price=float(row["price"]),
                    tx_id=row["tx_id"].strip(),
                )
            )
    return fills


def load_sample_wallets() -> Resolver:
    return Resolver.from_csv(SAMPLE_WALLETS_CSV)


def load_sample_fills() -> list[Fill]:
    return load_fills_csv(SAMPLE_FILLS_CSV)
