"""PBO and deflated Sharpe for the existing MA-crossover grid (optimizer --robustness)."""

from __future__ import annotations

import numpy as np

from agentic_trading_lab.engine.live_paper import PaperLiveSession
from agentic_trading_lab.lab import robustness as rb


def ma_robustness(data, symbols, grid, *, initial_cash, limits) -> str:
    cols = []
    for fast, slow in grid:
        session = PaperLiveSession(
            symbols=symbols, initial_cash=initial_cash, fast=fast, slow=slow, limits=limits,
            commission_rate=0.001, slippage_bps=5.0, fetcher=lambda *_a, **_k: data,
        )
        equity = np.array([e for _, e in session.run(data=data).equity_curve], float)
        cols.append(np.diff(equity) / equity[:-1])
    m = np.column_stack(cols)
    sd = m.std(axis=0, ddof=1)
    sr = np.divide(m.mean(axis=0), sd, out=np.zeros(len(sd)), where=sd > 0)
    best = int(np.argmax(sr))
    pbo = rb.pbo_cscv(m)
    dsr = rb.deflated_sharpe(m[:, best], len(grid), float(sr.var(ddof=1)) if len(sr) > 1 else 0.0)
    pbo_text = "n/a" if pbo is None else f"{pbo*100:.1f}% ({'pass' if pbo < rb.PBO_LIMIT else 'fail'}, limit 5%)"
    return (
        f"Robustness (best-Sharpe ma({grid[best][0]}/{grid[best][1]})): PBO {pbo_text}; "
        f"deflated Sharpe {dsr:.2f} ({'pass' if dsr >= rb.DSR_LIMIT else 'fail'}, need 0.95)"
    )
