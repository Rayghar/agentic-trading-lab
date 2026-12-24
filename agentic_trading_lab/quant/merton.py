"""#27 Merton structural credit model from real market cap, debt (Yahoo balance sheet) and equity volatility."""
import numpy as np
from scipy.optimize import least_squares
from scipy.stats import norm

from .common import prices, risk_free_rate


def solve(equity, sigma_e, debt, r, t=1.0):
    """Back out asset value and asset volatility; return them with distance-to-default and PD."""
    def eq(x):
        v, sv = x
        d1 = (np.log(v / debt) + (r + 0.5 * sv**2) * t) / (sv * np.sqrt(t))
        d2 = d1 - sv * np.sqrt(t)
        e = v * norm.cdf(d1) - debt * np.exp(-r * t) * norm.cdf(d2)
        return [e / equity - 1, norm.cdf(d1) * sv * v / equity / sigma_e - 1]

    v0 = equity + debt
    sol = least_squares(eq, [v0, sigma_e * equity / v0], bounds=([equity, 1e-4], [np.inf, 5]), x_scale=[v0, 0.2])
    v, sv = sol.x
    dd = (np.log(v / debt) + (r - 0.5 * sv**2) * t) / (sv * np.sqrt(t))
    return v, sv, float(dd), float(norm.cdf(-dd))


def company(symbol):
    import yfinance as yf

    tk = yf.Ticker(symbol)
    cap = float(tk.fast_info["marketCap"])
    sheet = tk.quarterly_balance_sheet
    debt = float(sheet.loc["Total Debt"].dropna().iloc[0])
    return cap, debt


def demo(args=()) -> str:
    out = []
    r = risk_free_rate()
    for sym in [a.upper() for a in args] or ["AAPL", "F"]:
        cap, debt = company(sym)
        vol = float(np.log(prices([sym], "1y")[sym]).diff().std() * np.sqrt(252))
        _, sv, dd, pd_ = solve(cap, vol, debt, r)
        out.append(f"{sym}: equity ${cap / 1e9:,.0f}bn, debt ${debt / 1e9:,.0f}bn, asset vol {sv:.1%}, "
                   f"distance to default {dd:.1f}, 1y PD {pd_:.2%}")
    return "; ".join(out)
