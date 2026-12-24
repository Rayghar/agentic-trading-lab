"""#9 Beta and CAPM regression against SPY (real data, FRED 3-month rate)."""
import numpy as np

from .common import plt, prices, risk_free_rate, savefig


def ols(y: np.ndarray, x: np.ndarray):
    """OLS with intercept: coefficients, t-stats, R^2. x may be 1-D or 2-D."""
    design = np.column_stack([np.ones(len(y)), x])
    coef, *_ = np.linalg.lstsq(design, y, rcond=None)
    resid = y - design @ coef
    s2 = resid @ resid / (len(y) - design.shape[1])
    se = np.sqrt(np.diag(s2 * np.linalg.inv(design.T @ design)))
    return coef, coef / se, 1 - resid.var() / y.var()


def demo(args=()) -> str:
    sym = args[0] if args else "AAPL"
    r = prices([sym, "SPY"], "5y").pct_change().dropna()
    rf = risk_free_rate()
    (alpha, beta), (ta, _), r2 = ols(r[sym].to_numpy() - rf / 252, r["SPY"].to_numpy() - rf / 252)
    expected = rf + beta * (r["SPY"].mean() * 252 - rf)
    fig, ax = plt().subplots(figsize=(6, 5))
    ax.scatter(r["SPY"], r[sym], s=4)
    xs = np.linspace(r["SPY"].min(), r["SPY"].max(), 2)
    ax.plot(xs, alpha + beta * xs, color="red"), ax.set_title(f"{sym} vs SPY")
    savefig(fig, "capm")
    return (f"{sym} 5y: beta {beta:.2f}, alpha {alpha * 252:+.1%}/yr (t={ta:.2f}), R2 {r2:.2f}, "
            f"CAPM expected return {expected:.1%} (rf {rf:.2%})")
