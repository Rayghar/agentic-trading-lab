"""Binance BTCUSDT 1-minute klines (public archive data.binance.vision), cached locally."""

from __future__ import annotations

import io
import os
import zipfile
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd

BASE = "https://data.binance.vision/data/spot"
CACHE = Path(os.environ.get("SIGNALS10_CACHE", Path(__file__).resolve().parents[2] / "data" / "signals10_cache"))


def _read_zip(raw: bytes) -> pd.DataFrame:
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        df = pd.read_csv(zf.open(zf.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 5])
    if not str(df.iloc[0, 0]).replace(".", "").isdigit():
        df = df.iloc[1:]
    df = df.astype(float)
    t = df[0].to_numpy()
    df[0] = np.where(t > 1e14, t / 1000.0, t).astype(np.int64)  # 2025+ archives use microseconds
    return df


def _months(start: str, end: str):
    return [p.strftime("%Y-%m") for p in pd.period_range(start, end, freq="M")]


def load_1m(symbol: str = "BTCUSDT", start: str = "2020-01", end: str = "2026-12", refresh: bool = False) -> pd.DataFrame:
    """1-minute OHLCV indexed by UTC open time. Monthly archives, then daily ones for the last month."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{symbol}_1m_{start}_{end}.parquet"
    if path.exists() and not refresh:
        df = pd.read_parquet(path)
        if "t" in df.columns:
            df = df.set_index("t")
        df.index.name = "t"
        return df
    frames = []
    for m in _months(start, end):
        try:
            frames.append(_read_zip(urlopen(f"{BASE}/monthly/klines/{symbol}/1m/{symbol}-1m-{m}.zip", timeout=60).read()))
        except Exception:
            for d in pd.period_range(f"{m}-01", pd.Period(m, "M").end_time.normalize(), freq="D"):
                try:
                    frames.append(_read_zip(urlopen(f"{BASE}/daily/klines/{symbol}/1m/{symbol}-1m-{d:%Y-%m-%d}.zip", timeout=60).read()))
                except Exception:
                    pass
    df = pd.concat(frames, ignore_index=True)
    df.columns = ["t", "o", "h", "l", "c", "v"]
    df = df.drop_duplicates("t").sort_values("t")
    df.index = pd.to_datetime(df.pop("t"), unit="ms", utc=True)
    df.to_parquet(path)
    return df


def resample(df1m: pd.DataFrame, minutes: int) -> pd.DataFrame:
    """Clock-aligned candles (UTC). Buckets with no trades are dropped."""
    if minutes == 1:
        return df1m[["o", "h", "l", "c"]].copy()
    r = df1m.resample(f"{minutes}min", label="left", closed="left")
    out = pd.DataFrame({"o": r["o"].first(), "h": r["h"].max(), "l": r["l"].min(), "c": r["c"].last()}).dropna()
    return out
