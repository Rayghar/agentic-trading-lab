"""#14 Implied volatility surface from the Yahoo SPY option chain (delayed quotes)."""
import numpy as np

from .common import plt, risk_free_rate, savefig
from .options import implied_vol, option_chain


def surface(symbol="SPY"):
    spot, q = option_chain(symbol)
    r = risk_free_rate()
    q["iv"] = [implied_vol(x.price, spot, x.strike, x.t, r, x.call) for x in q.itertuples()]
    q = q[(q.iv > 0.03) & (q.iv < 1.5)].copy()
    q["moneyness"] = q.strike / spot
    return spot, q


def demo(args=()) -> str:
    sym = args[0] if args else "SPY"
    spot, q = surface(sym)
    fig = plt().figure(figsize=(9, 6))
    ax = fig.add_subplot(projection="3d")
    ax.plot_trisurf(q.moneyness, q.t, q.iv, cmap="viridis")
    ax.set_xlabel("strike / spot"), ax.set_ylabel("years"), ax.set_zlabel("implied vol")
    savefig(fig, "iv_surface")
    front = q[q.expiry == q.expiry.min()]
    at = lambda m: front.iv.iloc[(front.moneyness - m).abs().argmin()]
    return (f"{sym} {spot:.2f}: {len(q)} options, {q.expiry.nunique()} expiries ({q.source.mode()[0]} prices); "
            f"front-month IV 90% strike {at(0.9):.1%}, ATM {at(1.0):.1%}, 110% {at(1.1):.1%}")
