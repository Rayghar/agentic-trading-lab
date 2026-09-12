# Agentic Trading Lab

Offline playground for LLM-style trading agents. Prototype a `TradingAgent`,
walk it over OHLCV bars, compare against buy-and-hold, and step a paper broker
— no broker keys and no model API required.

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
- **Market data** — CSV loader and geometric Brownian motion generator; sample
  daily bars for AAPL / MSFT are bundled
- **Backtest engine** — walk-forward fills with commission and slippage,
  equity curve, trade / decision logs, and a buy-and-hold baseline
- **Paper broker** — snapshot → submit → advance API over the same bars
- **Wallet Radar** — synthetic registry, fill tape (memory or sqlite),
  provenance tags, wallet scores, burst/exit alerts
- **CLI demos** — MA agent on sample OHLCV, and Radar on sample fills

## Install

```bash
cd /workspace/agentic-trading-lab
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Python 3.11+ is required. Runtime depends only on the standard library;
`pytest` is the sole dev extra. On PEP 668 (externally managed) systems a
virtualenv is required — bare `pip install` will be refused by the OS.

## Demo

```bash
python -m agentic_trading_lab.demo
python -m agentic_trading_lab.radar_demo
```

## Tests

```bash
pytest -q
```

All tests are offline and do not touch the network.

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
  data/            # CSV loader, GBM generator, sample_ohlcv.csv
  engine/          # backtest, metrics, paper broker
  radar/           # resolver, tape, provenance, judge, burst, exits
  radar/data/      # synthetic wallets.csv + fills.csv
  demo.py          # CLI demo (MA backtest)
  radar_demo.py    # CLI demo (Radar pipeline)
tests/
```

## License

MIT
