"""Robustness checks for the quant library, built on the shared `agentic_trading_lab.lab.robustness`.

PBO (CSCV), deflated Sharpe and the limits come from the shared module. The luck test here
differs: it re-runs the default rules on 200 copies of the data with the days shuffled
(the lab's own luck test uses random entries, which does not fit portfolio-weight strategies).
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from agentic_trading_lab.lab import robustness as shared

from .common import ann_sharpe

OOS_FRACTION = 0.30
MIN_TRADES = 20


def _one_permutation(job) -> float:
    run, permute, data, params, seed = job
    return ann_sharpe(run(permute(data, np.random.default_rng(seed)), params)[0])


def luck_test(run, permute, data, params, n_perm: int = 200, workers: int = 8) -> tuple[float, float]:
    """(percentile of the real Sharpe among shuffled-data Sharpes, best shuffled Sharpe)."""
    real = ann_sharpe(run(data, params)[0])
    jobs = [(run, permute, data, params, seed) for seed in range(n_perm)]
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            sims = list(pool.map(_one_permutation, jobs, chunksize=4))
    else:
        sims = [_one_permutation(j) for j in jobs]
    return shared.luck_percentile(real, sims), float(max(sims))


def deflated(returns, matrix: np.ndarray) -> float:
    """Deflated Sharpe probability, using every column of `matrix` as one trial."""
    sd = matrix.std(axis=0, ddof=1)
    per_day = np.divide(matrix.mean(axis=0), sd, out=np.zeros(matrix.shape[1]), where=sd > 0)
    return float(shared.deflated_sharpe(returns, matrix.shape[1], float(per_day.var(ddof=1))))


def evaluate(run, permute, data, default: dict, grid: list[dict], n_perm: int = 200, workers: int = 8) -> dict:
    """Run all checks. `run(data, params) -> (daily_returns, n_trades)`. Default params are never tuned."""
    base, n_trades = run(data, default)
    base = np.asarray(base, float)
    matrix = np.column_stack([np.asarray(run(data, p)[0], float) for p in grid])
    pbo = shared.pbo_cscv(matrix)
    luck, luck_best = luck_test(run, permute, data, default, n_perm, workers)
    dsr = deflated(base, matrix)
    cut = int(len(base) * (1 - OOS_FRACTION))
    oos = float(np.prod(1 + base[cut:]) - 1)
    checks = {
        "pbo": pbo is not None and pbo <= shared.PBO_LIMIT,
        "luck": luck >= shared.LUCK_LIMIT,
        "dsr": dsr >= shared.DSR_LIMIT,
    }
    passed = sum(checks.values())
    return {
        "pbo": pbo, "luck": luck, "luck_best_sharpe": luck_best, "dsr": dsr,
        "oos_return": oos, "oos_sharpe": ann_sharpe(base[cut:]), "trades": n_trades,
        "variants": len(grid), "checks": checks, "passed": passed,
        "promote": bool(passed >= 2 and oos > 0 and n_trades >= MIN_TRADES),
    }
