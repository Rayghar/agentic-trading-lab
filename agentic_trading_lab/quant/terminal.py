"""#10 Mini market terminal: one-screen quote table (delayed Yahoo daily data).
Usage: run terminal [SYMBOL ...]"""
import numpy as np
import pandas as pd

from .common import prices

WATCH = ["SPY", "QQQ", "AAPL", "MSFT", "NVDA", "GLD", "TLT", "BTC-USD", "EURUSD=X"]


def rsi(s: pd.Series, n=14) -> float:
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    down = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return float(100 - 100 / (1 + up.iloc[-1] / down.iloc[-1]))


def demo(args=()) -> str:
    syms = [a.upper() for a in args] or WATCH
    print(f"{'SYMBOL':<10}{'LAST':>12}{'1D':>9}{'1M':>9}{'VOL30':>8}{'RSI14':>7}  TREND  AS OF")
    movers = {}
    for sym in syms:
        s = prices([sym], "1y", max_age_hours=0.25)[sym]
        d1, m1 = s.iloc[-1] / s.iloc[-2] - 1, s.iloc[-1] / s.iloc[-22] - 1
        vol = s.pct_change().tail(30).std() * np.sqrt(252)
        trend = "up" if s.iloc[-1] > s.tail(50).mean() else "down"
        movers[sym] = d1
        print(f"{sym:<10}{s.iloc[-1]:>12,.4f}{d1:>9.2%}{m1:>9.2%}{vol:>8.1%}{rsi(s):>7.0f}  {trend:<5}  {s.index[-1].date()}")
    top = max(movers, key=lambda k: abs(movers[k]))
    return f"{len(syms)} quotes; biggest last-session mover {top} {movers[top]:+.2%}"
