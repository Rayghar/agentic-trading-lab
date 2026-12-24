"""#4 Black-Scholes pricer and greeks, compared with a live Yahoo SPY quote."""
import numpy as np

from .common import prices, risk_free_rate
from .options import bs_price, greeks, implied_vol, option_chain


def demo(args=()) -> str:
    sym = args[0] if args else "SPY"
    spot, q = option_chain(sym, 25, 60, 1)
    row = q[q.call].iloc[(q[q.call].strike - spot).abs().argmin()]
    vol = float(np.log(prices([sym], "1y")[sym]).diff().tail(60).std() * np.sqrt(252))
    r = risk_free_rate()
    model = bs_price(spot, row.strike, row.t, r, vol)
    iv = implied_vol(row.price, spot, row.strike, row.t, r)
    print(greeks(spot, row.strike, row.t, r, vol))
    return (f"{sym} {spot:.2f} {row.expiry} {row.strike:.0f} call: Black-Scholes {model:.2f} at 60d realised vol {vol:.1%}; "
            f"market {row.price:.2f} ({row.source}), implied vol {iv:.1%}")
