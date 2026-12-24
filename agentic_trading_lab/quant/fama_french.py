"""#17 Fama-French 5-factor regression (factor data from Ken French's library)."""
from .capm import ols
from .common import fama_french_daily, prices


def regress(symbol: str, years: int = 5):
    r = prices([symbol], "10y")[symbol].pct_change().dropna()
    f = fama_french_daily()
    j = f.join(r, how="inner").dropna().tail(252 * years)
    cols = ["Mkt-RF", "SMB", "HML", "RMW", "CMA"]
    coef, t, r2 = ols((j[symbol] - j["RF"]).to_numpy(), j[cols].to_numpy())
    return j.index[-1].date(), dict(zip(["alpha"] + cols, coef)), dict(zip(["alpha"] + cols, t)), r2


def demo(args=()) -> str:
    sym = args[0] if args else "AAPL"
    end, c, t, r2 = regress(sym)
    loads = ", ".join(f"{k} {v:+.2f} (t={t[k]:.1f})" for k, v in c.items() if k != "alpha")
    return f"{sym} 5y to {end}: {loads}; alpha {c['alpha'] * 252:+.1%}/yr (t={t['alpha']:.2f}), R2 {r2:.2f}"
