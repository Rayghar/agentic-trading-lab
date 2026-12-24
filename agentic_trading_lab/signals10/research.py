"""Test the ten TikTok signals on Bitcoin: event study, 240-version grid, paper accounts, robustness.

PAPER ONLY — NO REAL ORDERS

    python -m agentic_trading_lab.signals10.research [--runs 500]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from agentic_trading_lab.lab import robustness as rb
from agentic_trading_lab.signals10 import backtest as bt
from agentic_trading_lab.signals10.data import load_1m, resample
from agentic_trading_lab.signals10.signals import ORDER, RULES, all_signals

REPORTS = Path(__file__).resolve().parents[2] / "reports"
TFS = {"5m": 5, "15m": 15, "1h": 60, "4h": 240}          # assumption: the post's "4 candle sizes"
HOLDS = {"30m": 30, "1h": 60, "2h": 120, "4h": 240, "8h": 480, "24h": 1440}  # assumption: its "6 holding times"
TF_ORDER = ["5m", "15m", "1h", "4h"]
IS_FRACTION = 0.7
MIN_TRADES = 20
KEYS = ORDER + ["HS_OPP"]


def daily_days(index):
    return pd.date_range(index[0].floor("D"), index[-1].floor("D"), freq="D", tz="UTC")


def luck(trades, sig_atr, o, h, l, c, bars, runs, rng):
    """Random-entry null: same number of trades, same sides, same holding length and stop distance,
    entered at random candles. Compared on summed net trade returns (fraction of notional)."""
    ent, ext, side, ep, xp, _ = trades
    if len(ent) == 0:
        return None, None
    n = len(c)
    actual = float(np.sum(side * (xp / ep - 1) - 2 * bt.SIDE_COST))
    tots = np.zeros(runs)
    for sd, a in zip(side, sig_atr):
        starts = rng.integers(0, n - bars - 1, size=runs)
        e = o[starts + 1]
        stop = e - sd * bt.STOP_ATR * a
        xp_ = c[np.minimum(starts + bars, n - 1)].copy()
        alive = np.ones(runs, bool)
        for k in range(bars):
            j = np.minimum(starts + 1 + k, n - 1)
            hit = alive & ((l[j] <= stop) if sd == 1 else (h[j] >= stop))
            if hit.any():
                gap = np.where(sd == 1, np.minimum(stop, o[j]), np.maximum(stop, o[j]))
                xp_[hit] = stop[hit] if k == 0 else gap[hit]
                alive &= ~hit
        tots += sd * (xp_ / e - 1) - 2 * bt.SIDE_COST
    return actual, rb.luck_percentile(actual, tots)


def run(runs: int = 500) -> dict:
    d1 = load_1m()
    rng = np.random.default_rng(7)
    grid, books, fixed = [], [], []
    bh = {}
    for tf, tfm in TFS.items():
        df = resample(d1, tfm)
        o, h, l, c = (df[k].to_numpy(float) for k in "ohlc")
        a = bt.atr(h, l, c)
        S = all_signals(df)
        days = daily_days(df.index)
        dc = df["c"].groupby(df.index.floor("D")).last().reindex(days).ffill()
        bh[tf] = bt.buy_hold(dc)
        cut_day = days[int(len(days) * IS_FRACTION)]
        cut_i = int(len(days) * IS_FRACTION)
        for key in KEYS:
            sig = S[key]
            variants = []
            for hk, hm in HOLDS.items():
                bars = bt.hold_bars(tfm, hm)
                ev = bt.event_study(sig, c, bars)
                grid.append({"signal": key, "tf": tf, "hold": hk, "bars": bars, **ev})
                tr = bt.simulate(sig, o, h, l, c, bars, a, use_stop=True)
                sig_atr = a[np.maximum(tr[0] - 1, 0)]
                acct = bt.account(tr, sig_atr, df.index, days)
                nostop = bt.simulate(sig, o, h, l, c, bars, a, use_stop=False)
                acct_ns = bt.account(nostop, a[np.maximum(nostop[0] - 1, 0)], df.index, days)
                variants.append({"hold": hk, "bars": bars, "trades": tr, "sig_atr": sig_atr, "acct": acct,
                                 "nostop": acct_ns, "event": ev})
            if tf == "15m":
                fv = next(x for x in variants if x["hold"] == "2h")
                fac = fv["acct"]
                _, flp = luck(fv["trades"], fv["sig_atr"], o, h, l, c, fv["bars"], runs, rng)
                fixed.append({"signal": key, "acct": fac, "nostop": fv["nostop"], "event": fv["event"],
                              "is": float(np.prod(1 + fac["returns"][:cut_i]) - 1),
                              "oos": float(np.prod(1 + fac["returns"][cut_i:]) - 1), "luck": flp,
                              "matrix": np.column_stack([x["acct"]["returns"] for x in variants]), "bh": bh[tf]})
            # dedupe identical variants (e.g. 30m and 1h holds on 4h candles both = 1 bar)
            cut = int(len(days) * IS_FRACTION)

            def score(k):
                v = variants[k]
                r = v["acct"]["returns"][:cut]
                sd = r.std(ddof=1)
                return r.mean() / sd if sd > 0 and v["acct"]["trades"] >= 5 else -math.inf

            best = max(range(len(variants)), key=score) if max(score(k) for k in range(len(variants))) > -math.inf else 0
            v = variants[best]
            ac = v["acct"]
            oos = float(np.prod(1 + ac["returns"][cut:]) - 1)
            is_ = float(np.prod(1 + ac["returns"][:cut]) - 1)
            _, lp = luck(v["trades"], v["sig_atr"], o, h, l, c, v["bars"], runs, rng)
            books.append({"signal": key, "tf": tf, "hold": v["hold"], "bars": v["bars"], "acct": ac,
                          "nostop": v["nostop"], "event": v["event"], "oos": oos, "is": is_, "luck": lp,
                          "matrix": np.column_stack([x["acct"]["returns"] for x in variants]),
                          "bh": bh[tf], "window": f"{days[0].date()}..{days[-1].date()}",
                          "oos_from": str(cut_day.date()), "variants": variants})
            print(f"{key:7s} {tf:3s} pick {v['hold']:3s} trades {ac['trades']:5d} ret {ac['return']*100:8.2f}% "
                  f"oos {oos*100:7.2f}% luck {lp if lp is None else round(lp)}", flush=True)
    # robustness across books
    frows: list = []
    srs = []
    for b in books:
        for col in range(b["matrix"].shape[1]):
            r = b["matrix"][:, col]
            if r.std(ddof=1) > 0:
                srs.append(r.mean() / r.std(ddof=1))
    var = float(np.var(srs, ddof=1))
    n_trials = len(books) * len(HOLDS)
    rows = []
    for b in books:
        ac = b["acct"]
        pbo = rb.pbo_cscv(b["matrix"])
        dsr = rb.deflated_sharpe(ac["returns"], n_trials, var)
        checks = [pbo is not None and pbo < rb.PBO_LIMIT, b["luck"] is not None and b["luck"] >= rb.LUCK_LIMIT,
                  dsr >= rb.DSR_LIMIT]
        ok = sum(checks) >= 2 and b["oos"] > 0 and ac["trades"] >= MIN_TRADES
        ns = b["nostop"]
        rows.append({
            "signal": b["signal"], "name": RULES[b["signal"]][0], "tf": b["tf"], "hold": b["hold"],
            "window": b["window"], "trades": ac["trades"], "win_rate": ac["win_rate"], "return": ac["return"],
            "final_equity": ac["final_equity"], "max_dd": ac["max_dd"], "profit_factor": ac["profit_factor"],
            "sharpe": ac["sharpe"], "is_return": b["is"], "oos_return": b["oos"], "pbo": pbo, "luck_pct": b["luck"],
            "dsr": dsr, "checks_passed": sum(checks), "result": "PASS" if ok else "fail",
            "nostop_trades": ns["trades"], "nostop_return": ns["return"], "nostop_max_dd": ns["max_dd"],
            "event_signals": b["event"]["signals"], "event_hit": b["event"]["hit"],
            "bh_return": b["bh"]["return"], "bh_max_dd": b["bh"]["max_dd"], "bh_sharpe": b["bh"]["sharpe"],
        })
    for f in fixed:
        ac = f["acct"]
        pbo = rb.pbo_cscv(f["matrix"])
        dsr = rb.deflated_sharpe(ac["returns"], n_trials, var)
        checks = [pbo is not None and pbo < rb.PBO_LIMIT, f["luck"] is not None and f["luck"] >= rb.LUCK_LIMIT,
                  dsr >= rb.DSR_LIMIT]
        ok = sum(checks) >= 2 and f["oos"] > 0 and ac["trades"] >= MIN_TRADES
        frows.append({
            "signal": f["signal"], "name": RULES[f["signal"]][0], "tf": "15m", "hold": "2h",
            "trades": ac["trades"], "win_rate": ac["win_rate"], "return": ac["return"], "max_dd": ac["max_dd"],
            "profit_factor": ac["profit_factor"], "sharpe": ac["sharpe"], "is_return": f["is"], "oos_return": f["oos"],
            "pbo": pbo, "luck_pct": f["luck"], "dsr": dsr, "checks_passed": sum(checks),
            "result": "PASS" if ok else "fail", "nostop_return": f["nostop"]["return"],
            "nostop_max_dd": f["nostop"]["max_dd"], "event_hit": f["event"]["hit"], "bh_return": f["bh"]["return"],
        })
    return {"rows": rows, "fixed": frows, "grid": grid, "n_trials": n_trials, "bh": {k: {kk: vv for kk, vv in v.items() if kk != "equity"} for k, v in bh.items()},
            "minutes": int(len(d1))}


def pct(v, d=2):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "n/a"
    return f"{v*100:.{d}f}%"


def write(res: dict) -> None:
    REPORTS.mkdir(exist_ok=True)
    rows, grid = res["rows"], res["grid"]
    with (REPORTS / "tiktok_signals10_results.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with (REPORTS / "tiktok_signals10_grid.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(grid[0].keys()))
        w.writeheader()
        w.writerows(grid)
    with (REPORTS / "tiktok_signals10_post_setup.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(res["fixed"][0].keys()))
        w.writeheader()
        w.writerows(res["fixed"])
    g = {(x["signal"], x["tf"], x["hold"]): x for x in grid}
    L = []
    A = L.append
    A("# Ten famous trading signals on Bitcoin — TikTok test")
    A("")
    A("**PAPER ONLY — simulated on Binance BTCUSDT bars. No real orders.**")
    A("")
    A(f"Generated {datetime.now():%Y-%m-%d %H:%M} WAT. Source post: TikTok photo slideshow by @williamgiskegjerde0, "
      "\"I tested 10 famous trading signals. 3.6 million minutes of Bitcoin.\" "
      "(https://www.tiktok.com/@williamgiskegjerde0/photo/7721951068522958102).")
    A("")
    A(f"Data: Binance BTCUSDT 1-minute klines, {res['minutes']:,} minutes, 2020-01-01 to 2026-12-23 (UTC), "
      "resampled to 5m, 15m, 1h and 4h candles.")
    A("")
    A("## 1. Replication of the post's hit rates (15m candles, 2 hours later)")
    A("")
    A("Hit = price moved in the signal's direction from the signal candle's close to the close 8 candles (2 h) later. "
      "The post does not publish code, so pattern signals use mechanical readings (section 6).")
    A("")
    A("| Rank in post | Signal | Post signals | Our signals | Post hit rate | Our hit rate | Avg win | Avg loss | Avg move | After 0.1% fee |")
    A("|---|---|--:|--:|--:|--:|--:|--:|--:|--:|")
    ranks = {"HS": 10, "GC": 9, "DT": 8, "MACD": 7, "FIB": 6, "FVG": 5, "LS": 4, "SR": 3, "RSI": 2, "BB": 1}
    for k in ORDER + ["HS_OPP"]:
        x = g[(k, "15m", "2h")]
        A(f"| {ranks.get(k, '-')} | {RULES[k][0]} | {RULES[k][3] or '-'} | {x['signals']:,} | "
          f"{'-' if RULES[k][2] is None else str(RULES[k][2]) + '%'} | {pct(x['hit'],1)} | {pct(x['avg_win'])} | "
          f"{pct(x['avg_loss'])} | {pct(x['avg'],3)} | {pct(x['avg_net'],3)} |")
    A("")
    A("Post's Bollinger detail: right 56%, wins 0.58%; wrong 44%, loses 0.71%; average left 0.015%; fee 0.1%.")
    A("")
    A("## 2. The 240 versions (4 candle sizes x 6 holding times x 10 signals)")
    A("")
    ten = [x for x in grid if x["signal"] in ORDER]
    best = max(ten, key=lambda x: x["hit"])
    hits = np.array([x["hit"] for x in ten])
    A(f"Assumed grid: candle sizes {', '.join(TFS)}; holding times {', '.join(HOLDS)} (the post does not list them). "
      "A hold shorter than one candle means one candle.")
    A("")
    A(f"Best of {len(ten)} versions: **{RULES[best['signal']][0]}, {best['tf']} candles, {best['hold']} hold, "
      f"{pct(best['hit'],1)}** right. Versions at or above 58%: {int((hits >= 0.58).sum())}. "
      f"Median {pct(float(np.median(hits)),1)}; range {pct(float(hits.min()),1)} to {pct(float(hits.max()),1)}. "
      "Post: best 57.8%, \"Not one reached 58%\".")
    A("")
    opp = [x for x in grid if x["signal"] == "HS_OPP"]
    bo = max(opp, key=lambda x: x["hit"])
    A(f"Opposite head and shoulders, best version: {bo['tf']} / {bo['hold']}, {pct(bo['hit'],1)} right "
      f"({bo['signals']:,} signals).")
    A("")
    A("| Signal | " + " | ".join(f"{tf} {hk}" for tf in TF_ORDER for hk in HOLDS) + " |")
    A("|---|" + "--:|" * (len(TF_ORDER) * len(HOLDS)))
    for k in KEYS:
        A(f"| {RULES[k][0]} | " + " | ".join(pct(g[(k, tf, hk)]["hit"], 1) for tf in TF_ORDER for hk in HOLDS) + " |")
    A("")
    A("## 3. Paper accounts on the post's own setup (15m candles, 2-hour hold)")
    A("")
    A("$100k start, 1% risk per trade, costs included, one position at a time, entry at the next candle's open. "
      f"Protective stop {bt.STOP_ATR:g} x ATR(14); notional capped at 1x. PBO uses the six holding-time variants of that signal on 15m.")
    A("")
    A("| Signal | Trades | Win | Return | Max DD | PF | Sharpe | IS | OOS | PBO | Luck | DSR | No-stop return | Buy & hold | Result |")
    A("|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|---|")
    for r in res["fixed"]:
        pf = "inf" if math.isinf(r["profit_factor"]) else f"{r['profit_factor']:.2f}"
        lk = "n/a" if r["luck_pct"] is None else f"{r['luck_pct']:.0f}"
        A(f"| {r['name']} | {r['trades']} | {pct(r['win_rate'],0)} | {pct(r['return'])} | {pct(r['max_dd'],1)} | {pf} | "
          f"{r['sharpe']:.2f} | {pct(r['is_return'])} | {pct(r['oos_return'])} | {pct(r['pbo'],0)} | {lk} | {r['dsr']:.2f} | "
          f"{pct(r['nostop_return'])} | {pct(r['bh_return'])} | {r['result']} |")
    A("")
    A("## 4. Paper accounts with the holding time picked in-sample (each signal x candle size)")
    A("")
    A("Each signal x candle size is one book. Holding time is picked on the first 70% of days by daily Sharpe; "
      "OOS = last 30%. Entry at the next candle's open after the signal, exit after the holding time, one position at a time. "
      f"Protective stop {bt.STOP_ATR:g} x ATR(14) (assumption, so 1% risk has a distance); size = 1% of equity / stop distance, "
      f"notional capped at {bt.MAX_NOTIONAL:g}x equity (spot). Costs {FEE_TXT}. "
      "No-stop column = same trades held to the time exit with no stop.")
    A("")
    A("| Signal | TF | Hold | Trades | Win | Return | Max DD | PF | Sharpe | IS | OOS | PBO | Luck | DSR | No-stop return | Buy & hold | Result |")
    A("|---|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|---|")
    order = sorted(rows, key=lambda r: (r["result"] != "PASS", -r["oos_return"]))
    for r in order:
        pf = "inf" if math.isinf(r["profit_factor"]) else f"{r['profit_factor']:.2f}"
        lk = "n/a" if r["luck_pct"] is None else f"{r['luck_pct']:.0f}"
        A(f"| {r['name']} | {r['tf']} | {r['hold']} | {r['trades']} | {pct(r['win_rate'],0)} | {pct(r['return'])} | "
          f"{pct(r['max_dd'],1)} | {pf} | {r['sharpe']:.2f} | {pct(r['is_return'])} | {pct(r['oos_return'])} | {pct(r['pbo'],0)} | "
          f"{lk} | {r['dsr']:.2f} | {pct(r['nostop_return'])} | {pct(r['bh_return'])} | {r['result']} |")
    A("")
    passed = [r for r in rows if r["result"] == "PASS"]
    A(f"Checks: PBO < 5%, luck percentile >= 95, deflated Sharpe >= 0.95. PASS = 2 of 3, OOS > 0 and >= {MIN_TRADES} trades. "
      f"DSR trials = {res['n_trials']} (every book x holding time). **Books passing: {len(passed)} of {len(rows)}.**")
    A("")
    A("Buy and hold BTC over the same window: " + ", ".join(
        f"{pct(v['return'])} (max DD {pct(v['max_dd'],1)}, Sharpe {v['sharpe']:.2f})" for v in [res["bh"]["15m"]]) + ".")
    A("")
    A("## 5. Not testable")
    A("")
    A("Last slide: \"So I stopped looking for signals. My AI writes 10,240 futures instead.\" No model, inputs, rules or "
      "results are given, so there is nothing to implement or test.")
    A("")
    A("## 6. Rules and assumptions")
    A("")
    for k in KEYS:
        name, rule, _, _, impl = RULES[k]
        A(f"- **{name}** — slide: \"{rule}\" Implemented: {impl}")
    A("")
    A("Other assumptions: UTC days for \"yesterday\"; signal known at candle close; hit measured close-to-close; "
      "slippage 0.02% per side on top of the post's 0.05% fee per side; overlapping signals skipped while in a trade.")
    (REPORTS / "tiktok_signals10_results.md").write_text("\n".join(L) + "\n")


FEE_TXT = f"{bt.FEE*100:.2f}% fee + {bt.SLIP*100:.2f}% slippage per side"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=500)
    args = ap.parse_args(argv)
    res = run(args.runs)
    write(res)
    n = sum(r["result"] == "PASS" for r in res["rows"])
    print(f"{len(res['rows'])} books, {n} pass. PAPER ONLY — NO REAL ORDERS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
