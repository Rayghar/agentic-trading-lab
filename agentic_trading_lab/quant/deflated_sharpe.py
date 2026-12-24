"""#23 Deflated Sharpe ratio (uses the shared lab robustness maths), demonstrated on a moving-average sweep."""
import numpy as np

from agentic_trading_lab.lab import robustness as shared

from .common import ann_sharpe
from .ma_backtest import STRATEGY
from .robustness import deflated


def demo(args=()) -> str:
    data = STRATEGY.load()
    matrix = np.column_stack([STRATEGY.run(data, p)[0] for p in STRATEGY.grid])
    sharpes = [ann_sharpe(matrix[:, i]) for i in range(matrix.shape[1])]
    best = int(np.argmax(sharpes))
    naive = shared.deflated_sharpe(matrix[:, best], 1, 0.0)
    dsr = deflated(matrix[:, best], matrix)
    return (f"SPY moving-average sweep, {len(sharpes)} variants: best {STRATEGY.grid[best]} Sharpe {sharpes[best]:.2f}; "
            f"probability of real edge {naive:.1%} ignoring the search, {dsr:.1%} after deflating (needs {shared.DSR_LIMIT:.0%})")
