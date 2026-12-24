"""#2 Returns and volatility dashboard (real Yahoo data)."""
import numpy as np
import pandas as pd

from .common import plt, prices, savefig

WATCH = ["SPY", "QQQ", "IWM", "TLT", "GLD", "BTC-USD"]


def table(px: pd.DataFrame) -> pd.DataFrame:
    r = px.pct_change()
    ytd_base = px[px.index.year < px.index[-1].year].iloc[-1]
    return pd.DataFrame({
        "last": px.iloc[-1],
        "1d": r.iloc[-1],
        "1m": px.iloc[-1] / px.iloc[-22] - 1,
        "ytd": px.iloc[-1] / ytd_base - 1,
        "vol_30d": r.tail(30).std() * np.sqrt(252),
        "maxdd_1y": (px.tail(252) / px.tail(252).cummax() - 1).min(),
    })


def demo(args=()) -> str:
    syms = list(args) or WATCH
    px = prices(syms, "2y")
    t = table(px)
    print(t.to_string(float_format=lambda v: f"{v:,.4f}"))
    fig, axes = plt().subplots(2, 1, figsize=(9, 7), sharex=True)
    (px / px.iloc[0] * 100).plot(ax=axes[0], title="Growth of 100")
    (px.pct_change().rolling(30).std() * np.sqrt(252)).plot(ax=axes[1], title="30-day annualised volatility", legend=False)
    savefig(fig, "dashboard")
    best = t["ytd"].idxmax()
    return f"{px.index[-1].date()}: best YTD {best} {t.loc[best, 'ytd']:+.1%}; {syms[0]} 30d vol {t['vol_30d'].iloc[0]:.1%}"
