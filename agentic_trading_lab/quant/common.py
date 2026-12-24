"""Shared data loading, caching, output and formatting helpers. PAPER ONLY."""
from __future__ import annotations

import io
import os
import time
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TRADING_DAYS = 252


def out_dir() -> Path:
    path = Path(os.environ.get("QUANT_OUTPUT", ROOT / "quant_output"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def _fresh(path: Path, hours: float) -> bool:
    return path.exists() and time.time() - path.stat().st_mtime < hours * 3600


def drop_unfinished_day(frame: pd.DataFrame) -> pd.DataFrame:
    """Drop today's daily bar while the US session may still be running."""
    now = datetime.now(ZoneInfo("America/New_York"))
    if len(frame) and frame.index[-1].date() == now.date() and now.hour < 17:
        return frame.iloc[:-1]
    return frame


def prices(symbols: list[str], period: str = "10y", max_age_hours: float = 12) -> pd.DataFrame:
    """Adjusted daily closes from Yahoo Finance (real data), cached on disk."""
    cache = out_dir() / "cache"
    cache.mkdir(exist_ok=True)
    path = cache / f"px_{'-'.join(symbols)}_{period}.csv"
    if _fresh(path, max_age_hours):
        return pd.read_csv(path, index_col=0, parse_dates=True)
    import yfinance as yf

    raw = yf.download(symbols, period=period, auto_adjust=True, progress=False)["Close"]
    if isinstance(raw, pd.Series):
        raw = raw.to_frame(symbols[0])
    frame = raw.reindex(columns=symbols).dropna()
    if frame.index.tz is not None:
        frame.index = frame.index.tz_localize(None)
    frame = drop_unfinished_day(frame)
    if len(frame) < 30:
        raise RuntimeError(f"Yahoo returned too little data for {symbols}")
    frame.to_csv(path)
    return frame


def http_get(url: str, name: str, max_age_hours: float = 24) -> bytes:
    cache = out_dir() / "cache"
    cache.mkdir(exist_ok=True)
    path = cache / name
    if _fresh(path, max_age_hours):
        return path.read_bytes()
    # FRED stalls on custom user agents, so keep urllib's default one
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = resp.read()
    path.write_bytes(data)
    return data


def fred(series: list[str], start: str = "2015-01-01") -> pd.DataFrame:
    """Daily series from FRED's public CSV endpoint (real data)."""
    frames = []
    for sid in series:
        raw = http_get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={start}", f"fred_{sid}_{start}.csv")
        f = pd.read_csv(io.BytesIO(raw), index_col=0, parse_dates=True, na_values=".")
        frames.append(f)
    return pd.concat(frames, axis=1)


def risk_free_rate(default: float = 0.04) -> float:
    """Latest 3-month Treasury yield (FRED DGS3MO) as a decimal; falls back to `default`."""
    try:
        return float(fred(["DGS3MO"]).dropna().iloc[-1, 0]) / 100
    except Exception as exc:
        print(f"warning: FRED unavailable ({exc}); using an assumed {default:.1%} risk-free rate")
        return default


def fama_french_daily() -> pd.DataFrame:
    """Ken French 5-factor daily file (real data), returns as decimals."""
    url = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_daily_CSV.zip"
    zf = zipfile.ZipFile(io.BytesIO(http_get(url, "ff5_daily.zip", 72)))
    lines = zf.read(zf.namelist()[0]).decode("latin1").splitlines()
    start = next(i for i, line in enumerate(lines) if line.replace(" ", "").startswith(",Mkt-RF"))
    rows = [lines[start]] + [ln for ln in lines[start + 1 :] if ln[:8].strip().isdigit()]
    f = pd.read_csv(io.StringIO("\n".join(rows)), index_col=0)
    f.index = pd.to_datetime(f.index.astype(str).str.strip(), format="%Y%m%d")
    f.columns = [c.strip() for c in f.columns]
    return f.astype(float) / 100


def savefig(fig, name: str) -> Path:
    path = out_dir() / f"{name}.png"
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    import matplotlib.pyplot as plt

    plt.close(fig)
    return path


def plt():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as pyplot

    return pyplot


def pct(x: float) -> str:
    return f"{x * 100:+.2f}%"


def ann_sharpe(r: np.ndarray) -> float:
    r = np.asarray(r, float)
    sd = r.std(ddof=1) if len(r) > 1 else 0.0
    return float(r.mean() / sd * np.sqrt(TRADING_DAYS)) if sd > 1e-12 else 0.0


def max_drawdown(r: np.ndarray) -> float:
    eq = np.concatenate([[1.0], np.cumprod(1 + np.asarray(r, float))])
    return float((1 - eq / np.maximum.accumulate(eq)).max())
