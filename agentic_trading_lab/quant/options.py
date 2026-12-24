"""Shared option maths (Black-Scholes) and Yahoo option-chain loading."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm


def bs_price(s, k, t, r, sigma, call=True, q=0.0):
    d1 = (np.log(s / k) + (r - q + 0.5 * sigma**2) * t) / (sigma * np.sqrt(t))
    d2 = d1 - sigma * np.sqrt(t)
    if call:
        return s * np.exp(-q * t) * norm.cdf(d1) - k * np.exp(-r * t) * norm.cdf(d2)
    return k * np.exp(-r * t) * norm.cdf(-d2) - s * np.exp(-q * t) * norm.cdf(-d1)


def greeks(s, k, t, r, sigma, call=True):
    d1 = (np.log(s / k) + (r + 0.5 * sigma**2) * t) / (sigma * np.sqrt(t))
    d2 = d1 - sigma * np.sqrt(t)
    sign = 1 if call else -1
    return {
        "delta": float(norm.cdf(d1) if call else norm.cdf(d1) - 1),
        "gamma": float(norm.pdf(d1) / (s * sigma * np.sqrt(t))),
        "vega_per_1pct": float(s * norm.pdf(d1) * np.sqrt(t) / 100),
        "theta_per_day": float((-s * norm.pdf(d1) * sigma / (2 * np.sqrt(t)) - sign * r * k * np.exp(-r * t) * norm.cdf(sign * d2)) / 365),
    }


def implied_vol(price, s, k, t, r, call=True):
    try:
        return float(brentq(lambda v: bs_price(s, k, t, r, v, call) - price, 1e-3, 5.0))
    except ValueError:
        return float("nan")


def option_chain(symbol="SPY", min_days=14, max_days=400, max_expiries=8) -> tuple[float, pd.DataFrame]:
    """Out-of-the-money quotes near the money from Yahoo (delayed). Returns (spot, quotes)."""
    import yfinance as yf

    tk = yf.Ticker(symbol)
    spot = float(tk.history(period="5d")["Close"].iloc[-1])
    today = pd.Timestamp.now(tz="America/New_York").normalize().tz_localize(None)
    wanted = [(e, (pd.Timestamp(e) - today).days) for e in tk.options]
    wanted = [w for w in wanted if min_days <= w[1] <= max_days]
    if not wanted:
        raise RuntimeError("Yahoo returned no option expiries")
    picks = [wanted[i] for i in sorted(set(np.linspace(0, len(wanted) - 1, max_expiries).astype(int)))]
    rows = []
    for expiry, days in picks:
        chain = tk.option_chain(expiry)
        for frame, call in ((chain.calls, True), (chain.puts, False)):
            f = frame[(frame.strike >= spot * 0.8) & (frame.strike <= spot * 1.2)]
            f = f[(f.strike >= spot) == call]
            for row in f.itertuples():
                two_sided = row.bid > 0 and row.ask > row.bid
                price = (row.bid + row.ask) / 2 if two_sided else row.lastPrice
                if price > 0.05:
                    rows.append((expiry, days / 365, row.strike, call, price, "mid" if two_sided else "last"))
    q = pd.DataFrame(rows, columns=["expiry", "t", "strike", "call", "price", "source"])
    if (q.source == "mid").sum() > len(q) / 2:
        q = q[q.source == "mid"]
    return spot, q.reset_index(drop=True)
