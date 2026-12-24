"""Backtest every strategy x instrument, run robustness checks, write the leaderboard.

PAPER ONLY — NO REAL ORDERS

    python -m agentic_trading_lab.lab.research [--refresh] [--runs 1000]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from datetime import datetime
from pathlib import Path

import numpy as np

from agentic_trading_lab.lab import robustness as rb
from agentic_trading_lab.lab.data import load
from agentic_trading_lab.lab.primitives import ET
from agentic_trading_lab.lab.sim import INSTRUMENTS, account, net_r, simulate, walk_exit
from agentic_trading_lab.lab.strategies import STRATEGIES, Ctx

REPORTS = Path(__file__).resolve().parents[2] / "reports"
IS_FRACTION = 0.7
MIN_TRADES = 20


def context(strategy, inst_key: str, refresh: bool = False, cache: dict | None = None) -> Ctx:
    cache = {} if cache is None else cache
    symbol = INSTRUMENTS[inst_key].symbol
    for interval in ("1h", strategy.interval):
        if (symbol, interval) not in cache:
            cache[symbol, interval] = load(symbol, interval, refresh=refresh)
    return Ctx(cache[symbol, strategy.interval], cache[symbol, "1h"], inst_key)


def random_totals(s, trades, inst, runs: int, seed: int = 7) -> np.ndarray:
    """Null model: same trade count, side, stop/target distance, time of day and
    holding length, but entered at the open of a random day's matching bar."""
    rng = np.random.default_rng(seed)
    slots: dict = {}
    for i, t in enumerate(s.tm):
        slots.setdefault(int(t), []).append(i)
    totals = np.zeros(runs)
    for t in trades:
        pool = np.array(slots[int(s.tm[t.fill])])
        risk, reward = (t.entry - t.stop) * t.side, (t.target - t.entry) * t.side
        hold = max(1, t.exit_by - t.fill)
        memo: dict[int, float] = {}
        for n, i in enumerate(rng.choice(pool, size=runs)):
            i = int(i)
            if i not in memo:
                e = float(s.o[i])
                stop, target = e - t.side * risk, e + t.side * reward
                _, px, _ = walk_exit(s, t.side, i, stop, target, i + hold)
                memo[i] = net_r(t.side, e, px, stop, inst.cost)
            totals[n] += memo[i]
    return totals


def evaluate(strategy, inst_key: str, ctx: Ctx) -> dict:
    """Run every variant; select on the first 70% of days only."""
    inst = INSTRUMENTS[inst_key]
    variants = strategy.variants()
    runs = []
    for p in variants:
        trades = simulate(ctx.s, strategy.fn(ctx, p), inst)
        acct = account(ctx.s, trades, inst)
        runs.append((p, trades, acct))
    days = runs[0][2]["days"]
    cut = int(len(days) * IS_FRACTION)

    def is_score(k):
        r = runs[k][2]["returns"][:cut]
        n = sum(x["exit_time"][:10] < days[cut].isoformat() for x in runs[k][2]["trade_rows"])
        sd = r.std(ddof=1)
        return (r.mean() / sd if sd > 0 else -math.inf) if n >= 5 else -math.inf

    scores = [is_score(k) for k in range(len(runs))]
    best = int(np.argmax(scores)) if max(scores) > -math.inf else 0
    p, trades, acct = runs[best]
    oos = acct["returns"][cut:]
    is_ = acct["returns"][:cut]
    return {
        "strategy": strategy, "instrument": inst_key, "params": p, "trades_obj": trades, "acct": acct,
        "matrix": np.column_stack([a["returns"] for _, _, a in runs]),
        "is_return": float(np.prod(1 + is_) - 1), "oos_return": float(np.prod(1 + oos) - 1),
        "oos_trades": sum(x["exit_time"][:10] >= days[cut].isoformat() for x in acct["trade_rows"]),
        "default_pnl": runs[0][2]["net_pnl"], "default_trades": runs[0][2]["trades"],
        "variants_tried": len(variants),
    }


def finish(results: list[dict], ctxs: dict, runs: int) -> list[dict]:
    """Robustness checks. DSR trials = every variant tried across the whole lab."""
    n_trials = sum(r["variants_tried"] for r in results)
    sr: dict = {}
    for r in results:
        m = r["matrix"]
        for col in range(m.shape[1]):
            sd = m[:, col].std(ddof=1)
            if sd > 0:
                sr.setdefault(r["strategy"].interval == "1h", []).append(m[:, col].mean() / sd)
    var = {k: float(np.var(v, ddof=1)) for k, v in sr.items()}
    rows = []
    for r in results:
        st, a = r["strategy"], r["acct"]
        ctx = ctxs[st.key, r["instrument"]]
        inst = INSTRUMENTS[r["instrument"]]
        pbo = rb.pbo_cscv(r["matrix"])
        luck = None
        if r["trades_obj"]:
            actual = sum(t.r for t in r["trades_obj"])
            luck = rb.luck_percentile(actual, random_totals(ctx.s, r["trades_obj"], inst, runs))
        dsr = rb.deflated_sharpe(a["returns"], n_trials, var.get(st.interval == "1h", 0.0))
        checks = [pbo is not None and pbo < rb.PBO_LIMIT, luck is not None and luck >= rb.LUCK_LIMIT, dsr >= rb.DSR_LIMIT]
        promoted = sum(checks) >= 2 and r["oos_return"] > 0 and a["trades"] >= MIN_TRADES
        rows.append({
            "id": f"{st.key}-{r['instrument']}", "strategy": st.name, "sources": st.sources,
            "instrument": r["instrument"], "interval": st.interval,
            "window": f"{a['days'][0]}..{a['days'][-1]}", "trades": a["trades"],
            "win_rate": a["win_rate"], "net_pnl": a["net_pnl"], "return": a["return"],
            "max_dd": a["max_drawdown"], "profit_factor": a["profit_factor"], "sharpe": a["sharpe"],
            "oos_return": r["oos_return"], "oos_trades": r["oos_trades"], "is_return": r["is_return"],
            "pbo": pbo, "luck_pct": luck, "dsr": dsr, "checks_passed": sum(checks),
            "result": "PASS" if promoted else "fail", "default_variant_pnl": r["default_pnl"],
            "params": json.dumps(r["params"]),
        })
    rows.sort(key=lambda x: (x["result"] != "PASS", -x["checks_passed"], -x["oos_return"]))
    return rows


def _pct(v, d=1):
    return "n/a" if v is None else f"{v*100:.{d}f}%"


def markdown(rows: list[dict], n_trials: int) -> str:
    out = [
        "# Strategy leaderboard",
        "",
        "**PAPER ONLY — simulated on Yahoo bars. No real orders.**",
        "",
        f"Generated {datetime.now(ET):%Y-%m-%d %H:%M ET}. $100k start, 1% risk, costs included. "
        f"Settings picked on the first {int(IS_FRACTION*100)}% of each window; OOS = last {100-int(IS_FRACTION*100)}%. "
        f"Full-window columns include the in-sample part. {n_trials} variants tried in total (used by DSR).",
        "",
        "Checks: PBO < 5%, luck percentile >= 95, deflated Sharpe >= 0.95. PASS = 2 of 3, OOS > 0 and >= 20 trades.",
        "",
        f"**Read with care:** {len(rows)} books were tried. {sum(r['dsr'] >= rb.DSR_LIMIT for r in rows)} pass the "
        f"deflated Sharpe check (best {max(r['dsr'] for r in rows):.2f}), so no result here is clearly better than the "
        "best of that many noise trials. Treat any PASS as a candidate to watch, not a proven edge.",
        "",
        "| Strategy | Inst | TF | Window | Trades | Win | Net P&L | Return | Max DD | PF | Sharpe | OOS | PBO | Luck | DSR | Result |",
        "|---|---|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|---|",
    ]
    for r in rows:
        pf = "inf" if math.isinf(r["profit_factor"]) else f"{r['profit_factor']:.2f}"
        luck = "n/a" if r["luck_pct"] is None else f"{r['luck_pct']:.0f}"
        out.append(
            f"| {r['id'].split('-')[0]} {r['strategy']} | {r['instrument']} | {r['interval']} | {r['window']} | "
            f"{r['trades']} | {_pct(r['win_rate'],0)} | {r['net_pnl']:+,.0f} | {_pct(r['return'],2)} | {_pct(r['max_dd'])} | "
            f"{pf} | {r['sharpe']:.2f} | {_pct(r['oos_return'],2)} | {_pct(r['pbo'],0)} | {luck} | {r['dsr']:.2f} | {r['result']} |"
        )
    out += ["", "## Strategies, merges and approximations", ""]
    for st in STRATEGIES:
        out.append(f"- **{st.key} {st.name}** (from {st.sources}; {st.interval}; {', '.join(st.instruments)}): {st.rule}")
    out += [
        "",
        "MK = Motion King model number; A = AtifHussainOG compendium number. S08 does not exist: MK3 (4H double order block) is merged into S07.",
        "Not coded as separate strategies: the compendium's daily-bias, dollar-index/SMT and risk notes are filters, not entry models.",
        "",
        "Fill rules: limit entries; stop assumed first when stop and target share a bar; no target on the fill bar; "
        "one position and max 2 trades a day per book; session trades flat by 16:00 ET; 1h trades capped at 120 bars or the week's close.",
    ]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="PAPER ONLY strategy research")
    ap.add_argument("--refresh", action="store_true", help="re-download bars")
    ap.add_argument("--runs", type=int, default=1000, help="random-entry runs for the luck test")
    args = ap.parse_args(argv)
    cache: dict = {}
    if args.refresh:
        for inst in INSTRUMENTS.values():
            for interval in ("5m", "15m", "1h"):
                cache[inst.symbol, interval] = load(inst.symbol, interval, refresh=True)
    results, ctxs = [], {}
    for st in STRATEGIES:
        for key in st.instruments:
            ctx = context(st, key, cache=cache)
            ctxs[st.key, key] = ctx
            results.append(evaluate(st, key, ctx))
            a = results[-1]["acct"]
            print(f"{st.key} {key:7s} trades={a['trades']:4d} pnl={a['net_pnl']:+10.0f}", flush=True)
    rows = finish(results, ctxs, args.runs)
    REPORTS.mkdir(exist_ok=True)
    n_trials = sum(r["variants_tried"] for r in results)
    (REPORTS / "strategy_leaderboard.md").write_text(markdown(rows, n_trials))
    with (REPORTS / "strategy_leaderboard.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    path = REPORTS / "promoted_strategies.json"
    since = {p["id"]: p["promoted_on"] for p in json.loads(path.read_text())} if path.exists() else {}
    promoted = [
        {"id": r["id"], "strategy": r["id"].split("-")[0], "instrument": r["instrument"],
         "params": json.loads(r["params"]), "promoted_on": since.get(r["id"], datetime.now(ET).date().isoformat())}
        for r in rows if r["result"] == "PASS"
    ]
    path.write_text(json.dumps(promoted, indent=2) + "\n")
    print(f"{len(rows)} rows, {len(promoted)} promoted. PAPER ONLY — NO REAL ORDERS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
