"""#18 Principal components of US Treasury yield changes (FRED constant-maturity series)."""
import numpy as np

from .common import fred, plt, savefig

SERIES = ["DGS3MO", "DGS6MO", "DGS1", "DGS2", "DGS3", "DGS5", "DGS7", "DGS10", "DGS20", "DGS30"]


def pca(changes: np.ndarray):
    vals, vecs = np.linalg.eigh(np.cov(changes, rowvar=False))
    order = vals.argsort()[::-1]
    vals, vecs = vals[order], vecs[:, order]
    vecs *= np.where(vecs.sum(axis=0) < 0, -1, 1)
    return vals / vals.sum(), vecs


def demo(args=()) -> str:
    y = fred(SERIES).dropna()
    share, vecs = pca(y.diff().dropna().to_numpy())
    fig, ax = plt().subplots(figsize=(8, 4))
    for i, name in enumerate(["level", "slope", "curvature"]):
        ax.plot([s[3:] for s in SERIES], vecs[:, i], marker="o", label=f"PC{i + 1} {name} {share[i]:.1%}")
    ax.legend(), ax.set_title("Treasury curve principal components")
    savefig(fig, "yield_pca")
    last = y.iloc[-1]
    return (f"{y.index[0].date()} to {y.index[-1].date()}: PC1 {share[0]:.1%}, PC2 {share[1]:.1%}, PC3 {share[2]:.1%} of variance; "
            f"latest 2y {last['DGS2']:.2f}%, 10y {last['DGS10']:.2f}%")
