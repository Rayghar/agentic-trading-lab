# Agentic Trading Lab

Offline playground for LLM-style trading agents. Prototype a `TradingAgent`,
walk it over OHLCV bars, compare against buy-and-hold, and step a paper broker
— no broker keys and no model API required.

A **paper-live** mode can pull real Yahoo Finance OHLCV and walk the same
simulated portfolio. It is **PAPER ONLY — NO REAL ORDERS**: there is no
Alpaca/Robinhood path and no way to send a live broker order from this repo.

This is a focused local MVP inspired by the open-source Agentic Trading Lab
idea (prototype agents, backtests, paper simulations). It is **not** a clone of
the upstream project.

A **wallet Radar** pipeline sits beside the backtest engine: synthetic
copy-trading *signal simulation* (resolver → tape → provenance → judge →
burst/exits). It is research/paper framing only — no live chain RPC, no
memecoin sniping, no execution advice.

## Features

- **Agents** — `TradingAgent` ABC, deterministic `MovingAverageCrossoverAgent`,
  an offline `MockLLMAgent`, and `CopyFlowAgent` (consumes Radar alerts)
- **Market data** — CSV loader, geometric Brownian motion generator, and an
  optional Yahoo Finance fetcher (`[live]` extra); sample daily bars for
  AAPL / MSFT are bundled
- **Backtest engine** — walk-forward fills with commission and slippage,
  equity curve, trade / decision logs, and a buy-and-hold baseline
- **Paper broker** — snapshot → submit → advance API over the same bars
- **Paper-live** — real Yahoo OHLCV → MA agent (or any `TradingAgent`) through
  a simulated `PaperBroker` walk with risk caps. **No real orders.**
- **Persistent paper account** — `data/paper_account.json` (gitignored) stores
  cash / positions / equity / trades / best strategy; schema under `state/`
- **Strategy search** — `optimize_paper` grid-searches MA fast/slow (+ B&H),
  ranks by `return - 0.5*max_dd`, persists the winner for the trading agent
- **Trade step** — `trade_paper` reloads saved params, runs a risk-capped
  paper session, and updates the demo P&amp;L mark
- **Forex paper book** — parallel FX account (`paper_account_fx.json`) on
  Yahoo pairs (`EURUSD=X`, `GBPUSD=X`, `USDJPY=X`); same RiskLimits; simulated
  fills on FX rate bars (not a real FX broker)
- **Wallet Radar** — synthetic registry, fill tape (memory or sqlite),
  provenance tags, wallet scores, burst/exit alerts
- **CLI demos** — MA agent on sample OHLCV, Radar on sample fills, paper-live /
  optimize / trade on Yahoo

## Install

```bash
cd /workspace/agentic-trading-lab
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
# optional: Yahoo Finance fetcher for paper-live (still no broker)
pip install -e ".[dev,live]"
```

Python 3.11+ is required. The core runtime depends only on the standard
library; `pytest` is the dev extra and `yfinance` is the optional `[live]`
extra. Offline demos and tests never import yfinance. On PEP 668
(externally managed) systems a virtualenv is required — bare `pip install`
will be refused by the OS.

## Demo

```bash
python -m agentic_trading_lab.demo
python -m agentic_trading_lab.radar_demo
python -m agentic_trading_lab.live_paper --symbols AAPL,MSFT --period 3mo
python -m agentic_trading_lab.optimize_paper --symbols AAPL,MSFT --period 6mo
python -m agentic_trading_lab.trade_paper --period 3mo
python -m agentic_trading_lab.optimize_paper_fx --period 6mo
python -m agentic_trading_lab.trade_paper_fx --period 3mo
python -m agentic_trading_lab.trade_paper_orb
```

`live_paper` / `optimize_paper` / `trade_paper` / `optimize_paper_fx` /
`trade_paper_fx` need the `[live]` extra and a network path to Yahoo. They
still only write to simulated paper books (gitignored
`data/paper_account.json` and `data/paper_account_fx.json`).

## Tests

```bash
pytest -q
```

All tests are offline and do not touch the network. Paper-live tests inject
a mock fetcher; yfinance is never called from pytest.


## Paper live (real data, simulated book)

**PAPER ONLY — NO REAL ORDERS.**

`PaperLiveSession` downloads real OHLCV via `yfinance` and walks it through
the existing `PaperBroker` / `Portfolio` path. Fills are simulated (commission
+ slippage on an in-memory book). There is no Alpaca, Robinhood, or any other
broker client in this repository. Offline demos (`demo`, `radar_demo`, CSV /
GBM loaders) are unchanged and do not import yfinance.

Hard risk caps (defaults in parentheses) reject or clip agent decisions
before they reach the paper book:

| cap | default | effect |
|---|---|---|
| `max_position_pct` | 25% | per-symbol notional vs equity; oversized BUYs are clipped |
| `max_daily_loss_pct` | 3% | new BUYs rejected after this loss vs prior session-day equity |
| `max_trades_per_day` | 10 | further BUY/SELL intents that day become HOLD |

```bash
python -m agentic_trading_lab.live_paper \
  --symbols AAPL,MSFT --cash 100000 --fast 5 --slow 20 --period 3mo
# --period also accepts a day count: --period 90   or   --days 90
```

```python
from agentic_trading_lab.engine import PaperLiveSession, RiskLimits

session = PaperLiveSession(
    symbols=["AAPL", "MSFT"],
    initial_cash=100_000.0,
    fast=5,
    slow=20,
    period="3mo",
    limits=RiskLimits(max_position_pct=0.25, max_daily_loss_pct=0.03),
)
result = session.run()  # fetches Yahoo bars; inject fetcher=... in tests
print(result.banner, result.metrics, result.final_equity)
```

Every CLI printout repeats `PAPER ONLY — NO REAL ORDERS`. If yfinance is
missing or the download fails, the process exits with a clear error and
still places no orders.

### Persistent paper mandate (optimize → trade)

```bash
# Grid-search MA pairs + buy-and-hold; save best into data/paper_account.json
python -m agentic_trading_lab.optimize_paper --symbols AAPL,MSFT --period 6mo

# One paper-live step with saved best MA params (fallback 5/20); update equity mark
python -m agentic_trading_lab.trade_paper
```

Schema / example: `agentic_trading_lab/state/paper_account.schema.json` and
`paper_account.example.json`. Live state under repo `data/` is gitignored.

### Forex paper book (parallel FX account)

**PAPER ONLY — NO REAL ORDERS.** Separate from the equity (AAPL/MSFT) book.

Yahoo FX tickers (`EURUSD=X`, `GBPUSD=X`, `USDJPY=X`) feed the same MA grid
search and risk-capped paper session. State lives in
`data/paper_account_fx.json` (gitignored) with `book: fx` /
`asset_class: forex`. Initial cash defaults to **$100,000** USD notional.

Risk caps reuse equity `RiskLimits` (`max_position_pct=25%`,
`max_daily_loss_pct=3%`, `max_trades_per_day=10`). Position sizing stays
**share-like**: Yahoo FX close ≈ exchange rate, so “shares” are rate units
rather than true pip/lot sizing. **Fills are simulated on Yahoo FX bars —
not a real FX broker.**

```bash
# Grid-search MA on FX pairs; save best into data/paper_account_fx.json
python -m agentic_trading_lab.optimize_paper_fx --period 6mo

# Risk-capped FX paper step with saved params; update FX equity mark
python -m agentic_trading_lab.trade_paper_fx --period 3mo
```

Equity `optimize_paper` / `trade_paper` and `data/paper_account.json` are
unchanged. FX example: `agentic_trading_lab/state/paper_account_fx.example.json`.

### Nasdaq ORB paper book (opening-range breakout)

**PAPER ONLY — NO REAL ORDERS.** Third, separate book: Nasdaq futures 30-minute
opening-range breakout on Yahoo `NQ=F` intraday bars (5m, ~60 days rolling).
State: `data/paper_account_orb.json` (gitignored), report: `PAPER_ORB_RUN.txt`.

Rules: opening range = high/low of 09:30-10:00 America/New_York; first breakout
of the day enters long above the high or short below the low; one trade per day;
flat at the 14:30 ET open at the latest; if stop and target fall in the same 5m
bar the stop is assumed; no filter. Default variant `primary`: stop = 2x range,
target = 2.5x stop. Also simulated: `alt_target` (stop 2x range, target 2.5x
range) and `example` (stop at the opposite side of the range, target 2x range).

Sizing: $100k start, risk <= 1% of equity per trade including exit slippage and
commission, integer contracts; NQ ($20/pt) first, MNQ ($2/pt) if NQ rounds to 0;
skip the day if even 1 MNQ exceeds the risk cap. Costs: $2.50 round-trip
commission per contract, 1 tick (0.25) slippage per side. Each run re-simulates
the rolling window from $100k, like the other books. Intended for a weekday
routine around 9:00 PM WAT (after the 14:30 ET exit).

```bash
python -m agentic_trading_lab.trade_paper_orb
```

### Strategy lab (video strategies, robustness checks, promoted paper books)

**Paper only.** Coded Motion King / AtifHussainOG models, backtested on Yahoo bars.

```bash
python -m agentic_trading_lab.lab.research --refresh   # leaderboard -> reports/ (rewrites the promoted list)
python -m agentic_trading_lab.lab.books                # daily run of promoted books -> data/paper_books/
python -m agentic_trading_lab.optimize_paper --robustness
```

See `reports/strategy_leaderboard.md` for results, rules and approximations.

## Wallet Radar (research / paper)

Copy-flow *intelligence* over a **synthetic** tape. Not a live scanner.

1. **Resolver** — display names and aliases → canonical wallet ids
2. **Tape** — ingest fills (batch or `FakeChain` poll every N ms) into memory
   or sqlite
3. **Provenance** — tag each fill `clean` | `dust` | `fake` | `seeded`
   (zero/reject buys, size below threshold, same funder → many wallets on a
   new token)
4. **Judge** — score 0–100 from the clean book + cost bases.
   `MockJudge` is a deterministic hit-rate / PnL / consistency heuristic.
   `ReasoningJudge` attaches a narrative string without an LLM API
5. **Burst** — ≥N wallets with score ≥threshold buy the same token inside a
   window (defaults: 4 wallets, score ≥ 80, 30 minutes)
6. **Exits** — a previously trusted buyer of a watched (burst) token sells

`CopyFlowAgent` maps a radar token onto a backtest symbol (sample demo:
`PEPE → AAPL`) and turns Burst/Exit alerts into `Decision`s for
`run_backtest` / `PaperBroker`.

Bundled fixtures: `agentic_trading_lab/radar/data/wallets.csv` and
`fills.csv`.

```python
from agentic_trading_lab.radar import RadarPipeline, ReasoningJudge
from agentic_trading_lab.agents import CopyFlowAgent
from agentic_trading_lab.data import load_sample_ohlcv
from agentic_trading_lab.engine import run_backtest

result = RadarPipeline.from_sample_data().run()
print([(s.wallet_id, s.score) for s in result.scores[:5]])
print(result.bursts, result.exits)

agent = CopyFlowAgent.from_radar(
    result, symbol="AAPL", token_map={"PEPE": "AAPL"}
)
print(run_backtest(agent, load_sample_ohlcv()).metrics)
```

## Quick start (library)

```python
from agentic_trading_lab import MovingAverageCrossoverAgent
from agentic_trading_lab.data import load_sample_ohlcv
from agentic_trading_lab.engine import run_backtest, PaperBroker

data = load_sample_ohlcv()
agent = MovingAverageCrossoverAgent(symbol="AAPL", fast=5, slow=20)
result = run_backtest(agent, data)
print(result.metrics)

broker = PaperBroker(data)
snap = broker.snapshot()
fill = broker.submit(agent.decide(snap))
broker.advance()
```

## Layout

```
agentic_trading_lab/
  agents/          # TradingAgent, MA crossover, mock LLM, CopyFlow
  data/            # CSV loader, GBM generator, Yahoo fetcher, sample_ohlcv.csv
  engine/          # backtest, metrics, paper broker, paper-live, account
  state/           # paper_account schema + example JSON
  radar/           # resolver, tape, provenance, judge, burst, exits
  radar/data/      # synthetic wallets.csv + fills.csv
  demo.py          # CLI demo (MA backtest, offline)
  radar_demo.py    # CLI demo (Radar pipeline, offline)
  live_paper.py    # CLI paper-live (Yahoo OHLCV, simulated book only)
  optimize_paper.py# strategy search → persist best params (equity)
  trade_paper.py   # risk-capped step with saved params → update equity account
  optimize_paper_fx.py  # FX strategy search → paper_account_fx.json
  trade_paper_fx.py     # FX risk-capped step → update FX account
  trade_paper_orb.py    # Nasdaq ORB paper book → paper_account_orb.json + PAPER_ORB_RUN.txt
  engine/orb.py    # ORB simulation engine (variants, futures costs, sizing)
data/              # gitignored paper_account.json + paper_account_fx.json + paper_account_orb.json
tests/
```

## Quant project library

30 learning projects (pricing, risk, portfolio, strategies, execution) with one demo command each. PAPER ONLY.
See [agentic_trading_lab/quant/README.md](agentic_trading_lab/quant/README.md).

```bash
python -m agentic_trading_lab.quant.run list
```

## License

MIT
