"""Quant project library runner. PAPER ONLY - nothing here can place an order.

    python -m agentic_trading_lab.quant.run list
    python -m agentic_trading_lab.quant.run <name> [args]
    python -m agentic_trading_lab.quant.run all          # every demo
    python -m agentic_trading_lab.quant.run strategies   # backtests + robustness, writes reports/
    python -m agentic_trading_lab.quant.run paper        # update promoted paper books
"""
from __future__ import annotations

import importlib
import json
import os
import sys
import traceback

# one BLAS thread per process: the robustness checks already use every core
for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_var, "1")

from .common import ROOT, out_dir  # noqa: E402

PROJECTS = [
    "montecarlo", "dashboard", "ma_backtest", "black_scholes", "frontier", "var", "kelly", "heatmap", "capm", "terminal",
    "pairs", "momentum", "garch", "iv_surface", "binomial", "delta_hedge", "fama_french", "yield_pca", "hmm_regime",
    "risk_parity", "engine", "purged_cv", "deflated_sharpe", "pca_statarb", "kalman", "heston", "merton",
    "market_maker", "almgren_chriss", "deep_hedging",
]
STRATEGIES = ["ma_backtest", "pairs", "momentum", "hmm_regime", "risk_parity", "pca_statarb", "kalman", "market_maker"]
REPORT = ROOT / "reports" / "quant_strategy_results.md"
PROMOTED = ROOT / "reports" / "quant_promoted.json"


def module(name: str):
    return importlib.import_module(f"{__package__}.{name}")


def evaluate_strategies(n_perm: int = 200) -> str:
    from . import robustness

    head = ("| # | Strategy | Window | Return | Final ($100k) | Sharpe | Max DD | Trades | Buy&hold return / Sharpe / DD | "
            "PBO (<=5%) | Luck (>=95) | DSR (>=95%) | OOS (last 30%) | Passed | Promoted |")
    rows, promoted, rules = [head, "|" + "---|" * 15], [], []
    for name in STRATEGIES:
        s = module(name).STRATEGY
        data = s.load()
        res, bench = s.backtest(data), s.benchmark(data)
        a, b = res.stats(), bench.stats()
        v = robustness.evaluate(s.run, s.permute, data, s.default, s.grid, n_perm)
        mark = lambda ok: "pass" if ok else "fail"
        pbo = "n/a" if v["pbo"] is None else f"{v['pbo']:.1%}"
        rows.append(
            f"| {s.project} | {name} | {res.returns.index[0].date()} to {res.returns.index[-1].date()} | "
            f"{a['total_return']:+.2%} | ${a['final_equity']:,.0f} | {a['sharpe']:.2f} | {a['max_drawdown']:.1%} | {a['trades']} | "
            f"{b['total_return']:+.2%} / {b['sharpe']:.2f} / {b['max_drawdown']:.1%} | "
            f"{pbo} {mark(v['checks']['pbo'])} | {v['luck']:.1f} {mark(v['checks']['luck'])} | "
            f"{v['dsr']:.1%} {mark(v['checks']['dsr'])} | {v['oos_return']:+.2%} | {v['passed']}/3 | "
            f"{'YES' if v['promote'] else 'no'} |"
        )
        rules.append(f"- **{name}** ({len(s.grid)} variants): {s.rules}")
        if v["promote"]:
            promoted.append(name)
        print(rows[-1], flush=True)
    text = "\n".join([
        "# Quant library strategy results", "",
        "PAPER ONLY. Default rules are standard textbook defaults; none came from the TikTok video.", "",
        "Costs: 5 bp per side (market maker 1 bp per fill, 3 bp on the close flatten), 0.5%/yr borrow on shorts, "
        "next-close fills, $100k start. Risk cap: 2-sigma one-day move <= 1% of equity, so returns are far below "
        "fully invested buy-and-hold partly because exposure is smaller; compare Sharpe and drawdown too.", "",
        "Trades = round-trip positions per symbol. OOS = last 30% of days with the untuned defaults. "
        "Promotion needs 2 of 3 checks, positive OOS and 20+ trades.", "",
        *rows, "", "## Rules tested", "", *rules, "",
    ])
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(text, encoding="utf-8")
    PROMOTED.write_text(json.dumps(promoted) + "\n", encoding="utf-8")
    return f"promoted: {', '.join(promoted) or 'none'}; table in {REPORT.relative_to(ROOT)}"


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in {"list", "-h", "--help"}:
        for i, name in enumerate(PROJECTS, 1):
            print(f"{i:>2}  {name:<16} {(module(name).__doc__ or '').strip().splitlines()[0]}")
        print(__doc__)
        return 0
    name, args = argv[0], argv[1:]
    if name == "strategies":
        print(evaluate_strategies(int(args[0]) if args else 200))
        return 0
    if name == "paper":
        from . import paper

        return paper.main(args)
    if name != "all" and name not in PROJECTS:
        print(f"unknown project '{name}' (try: list)", file=sys.stderr)
        return 2
    failed = []
    for n in PROJECTS if name == "all" else [name]:
        try:
            print(f"[{n}] {module(n).demo(args)}", flush=True)
        except Exception:
            failed.append(n)
            traceback.print_exc()
    print(f"Charts: {out_dir()}  |  PAPER ONLY - no real orders")
    if failed:
        print("failed: " + ", ".join(failed), file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
