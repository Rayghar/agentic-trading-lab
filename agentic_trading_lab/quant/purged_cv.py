"""#22 Purged, embargoed k-fold cross-validation (Lopez de Prado), demonstrated on real SPY data."""
import numpy as np

from .common import prices

HORIZON = 10


def purged_kfold(n: int, k: int = 5, horizon: int = HORIZON, embargo: int = 10):
    """Yield (train, test) indices. Label i uses data up to i+horizon, so overlapping labels are purged."""
    for test in np.array_split(np.arange(n), k):
        lo, hi = test[0], test[-1]
        idx = np.arange(n)
        train = idx[(idx + horizon < lo) | (idx > hi + horizon + embargo)]
        yield train, test


def shuffled_kfold(n: int, k: int = 5, seed: int = 0):
    order = np.random.default_rng(seed).permutation(n)
    for test in np.array_split(order, k):
        yield np.setdiff1d(order, test), test


def knn_accuracy(x, y, splits, k: int = 15) -> float:
    """Nearest-neighbour classifier: flexible enough to exploit leaked neighbouring labels."""
    scores = []
    for train, test in splits:
        mu, sd = x[train].mean(0), x[train].std(0)
        a, b = (x[train] - mu) / sd, (x[test] - mu) / sd
        dist = (b**2).sum(1)[:, None] - 2 * b @ a.T + (a**2).sum(1)[None, :]
        near = np.argpartition(dist, k, axis=1)[:, :k]
        scores.append(((y[train][near].mean(axis=1) > 0.5) == y[test]).mean())
    return float(np.mean(scores))


def demo(args=()) -> str:
    s = prices(["SPY"], "10y")["SPY"]
    r = s.pct_change()
    feats = np.column_stack([s.pct_change(5), s.pct_change(20), s.pct_change(60), r.rolling(20).std()])[60:-HORIZON]
    y = (s.shift(-HORIZON) / s - 1 > 0).to_numpy()[60:-HORIZON].astype(float)
    leaky = knn_accuracy(feats, y, shuffled_kfold(len(y)))
    purged = knn_accuracy(feats, y, purged_kfold(len(y)))
    return (f"SPY {HORIZON}-day direction: shuffled k-fold accuracy {leaky:.1%} (leaks) vs purged+embargo {purged:.1%}; "
            f"always-up base rate {y.mean():.1%}")
