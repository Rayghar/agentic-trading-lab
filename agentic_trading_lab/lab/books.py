"""Daily paper books for promoted strategies (frozen parameters).

PAPER ONLY — NO REAL ORDERS. Simulated fills on Yahoo bars; no broker code.

    python -m agentic_trading_lab.lab.books

Each run re-simulates every book's rolling window from $100k (like the other
paper books) and writes data/paper_books/<id>.json. The window is a re-simulated
backtest; only ``forward`` (entries after the promotion date) is new evidence.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from agentic_trading_lab.lab import primitives as P
from agentic_trading_lab.lab.data import load
from agentic_trading_lab.lab.sim import CASH, INSTRUMENTS, account, simulate
from agentic_trading_lab.lab.strategies import BY_KEY, Ctx

ROOT = Path(__file__).resolve().parents[2]
PROMOTED = ROOT / "reports" / "promoted_strategies.json"
BOOKS = ROOT / "data" / "paper_books"
SWING_WINDOW_DAYS = 92  # 1h books: rolling ~3 months; 5m/15m books: Yahoo's 60 days
BANNER = "PAPER ONLY — NO REAL ORDERS"


def _still_open(s: P.Series, t) -> bool:
    """Trade ran out of data before its planned exit."""
    if t.exit != len(s) - 1 or t.reason in ("stop", "target"):
        return False
    last_done = s.tm[-1] + s.minutes >= P.SESSION_CLOSE
    if s.minutes < 60:
        return not last_done
    return not (t.exit - t.fill >= 119 or (s.day[-1].weekday() == 4 and last_done))


def build_book(spec: dict, s: P.Series, htf: P.Series, *, today: date | None = None) -> dict:
    st, inst = BY_KEY[spec["strategy"]], INSTRUMENTS[spec["instrument"]]
    ctx = Ctx(s, htf, spec["instrument"])
    trades = simulate(s, st.fn(ctx, spec["params"]), inst)
    for t in trades:
        if _still_open(s, t):
            t.reason = "open"
    first = None
    if st.interval == "1h":
        first = (today or s.day[-1]) - timedelta(days=SWING_WINDOW_DAYS)
        trades = [t for t in trades if s.day[t.fill] >= first]
    a = account(s, trades, inst, first_day=first)
    since = spec.get("promoted_on", "")
    forward = [x for x in a["trade_rows"] if x["entry_time"][:10] > since]
    return {
        "banner": BANNER,
        "id": spec["id"], "strategy": st.name, "instrument": inst.symbol, "interval": st.interval,
        "params": spec["params"], "promoted_on": since,
        "updated_at": datetime.now(P.ET).isoformat(timespec="seconds"),
        "window": [a["days"][0].isoformat(), a["days"][-1].isoformat()],
        "last_bar": s.ts[-1].isoformat(),
        "initial_cash": CASH, "equity": round(a["final_equity"], 2), "return": a["return"],
        "max_drawdown": a["max_drawdown"], "trade_count": a["trades"],
        "forward_trades": len(forward), "forward_pnl": round(sum(x["pnl"] for x in forward), 2),
        "open_trades": [x for x in a["trade_rows"] if x["reason"] == "open"],
        "trades": a["trade_rows"],
    }


def save(book: dict, directory: Path = BOOKS) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{book['id']}.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(book, indent=2) + "\n")
    tmp.replace(path)
    return path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=BANNER)
    ap.add_argument("--promoted", default=str(PROMOTED))
    ap.add_argument("--out", default=str(BOOKS))
    args = ap.parse_args(argv)
    print(BANNER)
    specs = json.loads(Path(args.promoted).read_text())
    if not specs:
        print("No promoted strategies.")
    cache: dict = {}
    failed = 0
    for spec in specs:
        try:
            st, symbol = BY_KEY[spec["strategy"]], INSTRUMENTS[spec["instrument"]].symbol
            for interval in ("1h", st.interval):
                if (symbol, interval) not in cache:
                    cache[symbol, interval] = load(symbol, interval, refresh=True)
            book = build_book(spec, cache[symbol, st.interval], cache[symbol, "1h"])
        except Exception as exc:  # keep other books running
            print(f"{spec['id']}: failed ({exc})", file=sys.stderr)
            failed += 1
            continue
        path = save(book, Path(args.out))
        print(
            f"{book['id']}: equity ${book['equity']:,.2f} ({book['return']*100:+.2f}%) "
            f"window {book['window'][0]}..{book['window'][1]} trades={book['trade_count']} "
            f"open={len(book['open_trades'])} forward={book['forward_trades']} "
            f"(${book['forward_pnl']:+,.2f}) last_bar={book['last_bar']} -> {path}"
        )
        for x in book["trades"][-3:]:
            print(f"   {x['entry_time']} {x['side']} {x['units']} @ {x['entry']} -> {x['exit']} {x['reason']} {x['pnl']:+,.2f}")
    print(BANNER)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
