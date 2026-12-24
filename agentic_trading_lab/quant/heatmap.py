"""#8 Correlation heatmap of daily returns (real data)."""
import numpy as np

from .common import plt, prices, savefig

ASSETS = ["SPY", "QQQ", "IWM", "TLT", "GLD", "DBC", "UUP", "BTC-USD"]


def demo(args=()) -> str:
    px = prices(list(args) or ASSETS, "2y")
    c = px.pct_change().dropna().corr()
    fig, ax = plt().subplots(figsize=(7, 6))
    im = ax.imshow(c, vmin=-1, vmax=1, cmap="RdBu_r")
    ax.set_xticks(range(len(c)), c.columns, rotation=90), ax.set_yticks(range(len(c)), c.columns)
    for i in range(len(c)):
        for j in range(len(c)):
            ax.text(j, i, f"{c.iat[i, j]:.2f}", ha="center", va="center", fontsize=8)
    fig.colorbar(im)
    savefig(fig, "heatmap")
    off = c.where(~np.eye(len(c), dtype=bool)).stack()
    hi, lo = off.idxmax(), off.idxmin()
    return f"2y daily: most correlated {hi[0]}/{hi[1]} {off.max():.2f}; least {lo[0]}/{lo[1]} {off.min():.2f}"
