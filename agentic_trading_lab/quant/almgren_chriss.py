"""#29 Almgren-Chriss optimal execution. Price, volatility and volume are real;
the market-impact coefficients are textbook ASSUMPTIONS, so costs are model estimates."""
import numpy as np

from .common import plt, savefig


def trajectory(shares, days, sigma, eta, lam, gamma=0.0):
    """Holdings over time. sigma: price units per sqrt(day); eta, gamma: impact coefficients."""
    n = int(days)
    eta_adj = max(eta - 0.5 * gamma, 1e-18)
    kappa = np.arccosh(1 + lam * sigma**2 / eta_adj / 2)
    j = np.arange(n + 1)
    if kappa < 1e-8:
        return shares * (1 - j / n)
    return shares * np.sinh(kappa * (n - j)) / np.sinh(kappa * n)


def cost(holdings, sigma, eta, gamma, half_spread):
    """(expected cost, standard deviation) of a schedule."""
    trade = -np.diff(holdings)
    total = holdings[0]
    expected = 0.5 * gamma * total**2 + half_spread * total + (eta - 0.5 * gamma) * np.sum(trade**2)
    return float(expected), float(sigma * np.sqrt(np.sum(holdings[1:] ** 2)))


def demo(args=()) -> str:
    import yfinance as yf

    sym = args[0] if args else "AAPL"
    h = yf.Ticker(sym).history(period="6mo")
    s, adv = float(h.Close.iloc[-1]), float(h.Volume.tail(60).mean())
    sigma = float(h.Close.diff().tail(60).std())
    half_spread = s * 0.5e-4
    eta, gamma = s * 0.001 / (0.01 * adv), s * 0.001 / (0.1 * adv)
    shares, days = 0.05 * adv, 10
    fig, ax = plt().subplots(figsize=(8, 4))
    out = []
    for lam, label in ((0.0, "TWAP"), (5e-8, "medium risk aversion"), (2e-7, "high risk aversion")):
        x = trajectory(shares, days, sigma, eta, lam, gamma)
        e, sd = cost(x, sigma, eta, gamma, half_spread)
        ax.plot(x, label=label)
        out.append(f"{label}: cost {e / (shares * s) * 1e4:.1f}bp, risk {sd / (shares * s) * 1e4:.0f}bp")
    ax.legend(), ax.set_title(f"Selling {shares:,.0f} {sym} over {days} days (assumed impact)")
    savefig(fig, "almgren_chriss")
    return f"Sell 5% of {sym} ADV over 10 days (assumed impact): " + "; ".join(out)
