"""Paper runner for quant-library strategies that passed promotion. PAPER ONLY - NO REAL ORDERS.

Each run re-simulates the last 252 sessions (60d of 5m bars for the market maker) from $100k
and writes data/paper_account_quant_<name>.json. A changed past value is reported as a restatement.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

from .common import ROOT
from .engine import INITIAL_CASH, backtest
from .run import PROMOTED, STRATEGIES, module

WINDOW = 252


def step(name: str, data=None) -> dict:
    s = module(name).STRATEGY
    data = s.load() if data is None else data
    if name == "market_maker":
        res, target = s.backtest(data), {}
    else:
        raw = s.signals(data, s.default)
        res = backtest(data, raw, max_gross=s.max_gross, start=max(len(data) - WINDOW, s.warmup))
        target = {k: round(float(v), 4) for k, v in raw.iloc[-1].items() if abs(v) > 1e-9}
    st = res.stats()
    return {
        "book": f"quant_{name}", "mode": "PAPER ONLY", "strategy": name, "rules": s.rules,
        "window": [str(res.returns.index[0].date()), str(res.returns.index[-1].date())],
        "initial_cash": INITIAL_CASH, "equity": round(st["final_equity"], 2),
        "total_return": st["total_return"], "max_drawdown": st["max_drawdown"], "sharpe": st["sharpe"],
        "trade_count": st["trades"],
        "positions_weight": {k: round(float(v), 4) for k, v in res.weights.iloc[-1].items() if abs(v) > 1e-9}
        if len(res.weights) else {},
        "latest_signal_unsized": target,
        "trades": [{"symbol": t[0], "entry": str(t[1]), "exit": None if t[4] else str(t[2]), "pnl_pct": round(t[3] * 100, 3)}
                   for t in res.trades[-200:]],
        "updated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }


def change_note(old: dict, new: dict) -> str:
    if not old:
        return "first run"
    notes = []
    if old.get("window", [None, None])[1] == new["window"][1] and abs(old["equity"] - new["equity"]) > 0.5:
        notes.append("RESTATEMENT (same data date, different value - not realised P&L)")
    if set(old.get("positions_weight", {})) != set(new["positions_weight"]):
        notes.append("positions changed")
    notes.append(f"equity change ${new['equity'] - old['equity']:+,.2f} (rolling window)")
    return "; ".join(notes)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("names", nargs="*", help="strategies (default: the promoted list)")
    args = p.parse_args(argv)
    names = args.names or (json.loads(PROMOTED.read_text()) if PROMOTED.exists() else [])
    if not names:
        print("No promoted quant strategies; nothing to run. PAPER ONLY.")
        return 0
    for name in names:
        if name not in STRATEGIES:
            print(f"unknown strategy {name}")
            return 2
        path = ROOT / "data" / f"paper_account_quant_{name}.json"
        old = json.loads(path.read_text()) if path.exists() else {}
        new = step(name)
        path.parent.mkdir(exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(new, indent=2) + "\n")
        tmp.replace(path)
        print(f"{name}: ${new['equity']:,.2f} ({new['total_return']:+.2%}), data to {new['window'][1]}, "
              f"positions {new['positions_weight'] or 'flat'}; {change_note(old, new)}")
    print("PAPER ONLY - NO REAL ORDERS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
