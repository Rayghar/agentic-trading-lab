"""#15 Cox-Ross-Rubinstein binomial tree (European and American), checked against Black-Scholes."""
import numpy as np

from .common import prices, risk_free_rate
from .options import bs_price


def crr(s, k, t, r, sigma, steps=500, call=True, american=False):
    dt = t / steps
    u = np.exp(sigma * np.sqrt(dt))
    p = (np.exp(r * dt) - 1 / u) / (u - 1 / u)
    disc = np.exp(-r * dt)
    sign = 1 if call else -1
    stock = s * u ** (2 * np.arange(steps + 1) - steps)
    value = np.maximum(sign * (stock - k), 0)
    for i in range(steps - 1, -1, -1):
        value = disc * (p * value[1:] + (1 - p) * value[:-1])
        if american:
            node = s * u ** (2 * np.arange(i + 1) - i)
            value = np.maximum(value, sign * (node - k))
    return float(value[0])


def demo(args=()) -> str:
    sym = args[0] if args else "SPY"
    px = prices([sym], "1y")[sym]
    s, vol, r = float(px.iloc[-1]), float(np.log(px).diff().std() * np.sqrt(252)), risk_free_rate()
    eu, am = crr(s, s, 0.5, r, vol, call=False), crr(s, s, 0.5, r, vol, call=False, american=True)
    bs = bs_price(s, s, 0.5, r, vol, call=False)
    return (f"{sym} {s:.2f} 6-month ATM put (vol {vol:.1%}): tree European {eu:.3f} vs Black-Scholes {bs:.3f}; "
            f"American {am:.3f}, early-exercise premium {am - eu:.3f}")
