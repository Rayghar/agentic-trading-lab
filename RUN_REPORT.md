# Agentic Trading Lab — run report

Local MVP built under `/workspace/agentic-trading-lab`. Offline core; no
Open-Finance-Lab/AgenticTrading clone, no broker/LLM keys, no live chain RPC.
v0.2.0 added wallet **Radar**. v0.3.0 adds **paper-live**: real Yahoo OHLCV
into a simulated book only — **PAPER ONLY — NO REAL ORDERS**.

## Layout

```
/workspace/agentic-trading-lab/
├── LICENSE                          MIT
├── README.md
├── RUN_REPORT.md                    this file
├── pyproject.toml                   package + extras dev/live; scripts lab + radar + live
├── LIVE_PAPER_RUN.txt               captured paper-live stdout (Yahoo AAPL/MSFT)
├── agentic_trading_lab/
│   ├── __init__.py                  v0.3.0
│   ├── __main__.py                  python -m agentic_trading_lab
│   ├── types.py                     Bar, Decision, Snapshot, Trade, MarketData, Side
│   ├── demo.py                      CLI MA-crossover demo (offline)
│   ├── radar_demo.py                CLI Radar demo (offline)
│   ├── live_paper.py                CLI paper-live (Yahoo OHLCV, simulated book)
│   ├── agents/
│   │   ├── base.py                  TradingAgent ABC (decide → Decision)
│   │   ├── ma_crossover.py          MovingAverageCrossoverAgent
│   │   ├── mock_llm.py              MockLLMAgent (structured fake reasoning)
│   │   └── copy_flow.py             CopyFlowAgent (Burst/Exit → Decision)
│   ├── data/
│   │   ├── loader.py                CSV + bundled sample
│   │   ├── synthetic.py             geometric Brownian motion OHLCV
│   │   ├── yahoo.py                 optional yfinance OHLCV (data only; graceful errors)
│   │   └── sample_ohlcv.csv         80 daily bars, AAPL + MSFT (2024-01-02 → 2024-04-22)
│   ├── engine/
│   │   ├── portfolio.py             cash/positions, commission, slippage, no-short
│   │   ├── backtest.py              walk-forward + buy-and-hold baseline
│   │   ├── metrics.py               total return, max DD, Sharpe-like, trade count
│   │   ├── paper.py                 PaperBroker: snapshot → submit → advance
│   │   └── live_paper.py            PaperLiveSession + RiskGuard caps
│   └── radar/
│       ├── types.py                 Fill, TaggedFill, WalletScore, BurstAlert, ExitAlert
│       ├── resolver.py              display/alias → canonical wallet id
│       ├── tape.py                  memory/sqlite ledger + FakeChain poll
│       ├── provenance.py            clean | dust | fake | seeded
│       ├── judge.py                 MockJudge + ReasoningJudge (no LLM API)
│       ├── burst.py                 ≥N high-score wallets, same token, window
│       ├── exits.py                 trusted buyer sells a watched token
│       ├── pipeline.py              Resolver→Tape→Provenance→Judge→Burst/Exits
│       ├── loader.py                bundled wallets.csv / fills.csv
│       └── data/
│           ├── wallets.csv          12 synthetic profiles (leads, retail, sybils)
│           └── fills.csv            50 synthetic fills
└── tests/                           original suite + radar + paper-live/yahoo (mocked)
```

## Commands

System Python 3.13.5 is PEP 668 externally managed, so a venv is required.
Bare `pip install -e ".[dev]"` is refused by the OS.

```bash
cd /workspace/agentic-trading-lab
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,live]"
pytest -q
python -m agentic_trading_lab.demo
python -m agentic_trading_lab.radar_demo
python -m agentic_trading_lab.live_paper --symbols AAPL,MSFT --period 3mo
```

Used interpreter: `/workspace/agentic-trading-lab/.venv/bin/python`.

## pytest

101 tests, all green. Offline; paper-live/yahoo tests use a mock fetcher
(no network, no yfinance download).

```
$ .venv/bin/pytest -q
........................................................................ [ 71%]
.............................                                            [100%]
```

Collected by file:

| file | tests |
|---|---|
| tests/test_agents.py | 11 |
| tests/test_data.py | 4 |
| tests/test_demo.py | 2 |
| tests/test_engine.py | 6 |
| tests/test_metrics.py | 4 |
| tests/test_paper.py | 5 |
| tests/test_radar_resolver.py | 8 |
| tests/test_radar_tape.py | 6 |
| tests/test_radar_provenance.py | 5 |
| tests/test_radar_judge.py | 6 |
| tests/test_radar_alerts.py | 8 |
| tests/test_radar_copy_flow.py | 6 |
| tests/test_radar_integration.py | 4 |
| tests/test_radar_demo.py | 1 |
| tests/test_live_paper.py | 17 |
| tests/test_yahoo.py | 8 |
| **total** | **101** |

Exit code: 0

## Demo (MA-crossover)

`$ .venv/bin/python -m agentic_trading_lab.demo` succeeded (exit 0).

```
=== Agentic Trading Lab — demo backtest ===
agent          : ma-crossover (AAPL  fast=5 slow=20)
bars           : 80  symbols=AAPL, MSFT
window         : 2024-01-02 → 2024-04-22
initial cash   : $100,000.00

MA-crossover agent
  total return : 6.27%
  max drawdown : 6.00%
  sharpe       : 1.209
  trade count  : 6
  final equity : $106,272.05

Buy-and-hold baseline
  total return : 10.03%
  max drawdown : 9.68%
  sharpe       : 1.477
  trade count  : 1
  final equity : $110,031.36
```

## Demo (wallet Radar)

`$ .venv/bin/python -m agentic_trading_lab.radar_demo` succeeded (exit 0).

Paper/research simulation on bundled synthetic fills. No live chain.

```
=== Agentic Trading Lab — wallet Radar ===
paper/research simulation — synthetic fills, no live chain, no execution advice

registry       : 12 wallet profiles
tape fills     : 50
fakechain poll : 3 event(s) (interval_ms=0)
provenance     : clean=40  dust=3  fake=3  seeded=4

Judge scores (MockJudge):
  0xAAA1    whale_alpha     98.0  hit=100.0%  pnl=  15535.00  cons=0.66
  0xCCC3    whale_gamma     97.3  hit=100.0%  pnl=  14287.50  cons=0.63
  0xBBB2    whale_beta      97.0  hit=100.0%  pnl=  11680.00  cons=0.64
  0xDDD4    whale_delta     96.6  hit=100.0%  pnl=  10447.50  cons=0.64
  0xEEE5    whale_echo      96.0  hit=100.0%  pnl=   9351.00  cons=0.64
  0x1111    retail_sam      29.5  hit= 0.0%  pnl=  -2500.00  cons=0.87
  0x0000    bot_spam         0.0  hit= 0.0%  pnl=      0.00  cons=0.00
  0xS001    sybil_1          0.0  hit= 0.0%  pnl=      0.00  cons=0.00
  0xS002    sybil_2          0.0  hit= 0.0%  pnl=      0.00  cons=0.00
  0xS003    sybil_3          0.0  hit= 0.0%  pnl=      0.00  cons=0.00
  0xS004    sybil_4          0.0  hit= 0.0%  pnl=      0.00  cons=0.00
  (5 wallet(s) at or above copy threshold 80)

ReasoningJudge (top wallet, no LLM API):
  REASONING-JUDGE: Wallet 0xAAA1 shows hit_rate=100.0%, PnL=15535.00,
  consistency=0.66 over 8 clean fill(s) (4 closed). Composite score 98.0/100.
  High-conviction copy candidate on the synthetic tape.

Burst alerts: 1
  2024-02-01T14:19:00  PEPE  wallets=5  window=30m
  [0xAAA1, 0xBBB2, 0xCCC3, 0xDDD4, 0xEEE5]

Exit alerts: 1
  2024-02-15T10:00:00  PEPE  0xAAA1 sold 5e+06 @ 1.5e-05  score=98.0

CopyFlowAgent on sample OHLCV (token PEPE → symbol AAPL):
  total return : -2.02%
  trade count  : 2
  final equity : $97,978.17
  2024-02-01  buy   BurstAlert PEPE → AAPL (5 wallets)
  2024-02-15  sell  ExitAlert 0xAAA1 flattened AAPL
```


## Paper-live (Yahoo AAPL/MSFT, simulated book)

`$ .venv/bin/python -m agentic_trading_lab.live_paper --symbols AAPL,MSFT --cash 100000 --fast 5 --slow 20 --period 3mo` succeeded (exit 0).

**PAPER ONLY — NO REAL ORDERS.** Real Yahoo daily bars; fills applied only to
the in-memory `PaperBroker`. No Alpaca/Robinhood. Full stdout:
`LIVE_PAPER_RUN.txt`.

```
PAPER ONLY — NO REAL ORDERS
bars           : 63  window=2026-06-12 → 2026-09-11
risk caps      : max_position=25%  max_daily_loss=3%  max_trades/day=10

Paper-live (risk-capped, simulated)
  total return : 4.29%
  max drawdown : 1.99%
  sharpe       : 2.721
  trade count  : 2
  final equity : $104,289.17

Buy-and-hold baseline (AAPL)
  total return : 14.06%
  max drawdown : 11.05%
  sharpe       : 1.855
  trade count  : 1
  final equity : $114,058.42

Paper fills:
  2026-07-30  buy  55.5244 MSFT @ 450.4775  (clipped to 25% cap)
  2026-08-25  buy  82.4979 AAPL @ 310.0549  (clipped to 25% cap)
```

Yahoo printed a non-fatal `Crumb fetch rate-limited (HTTP 429), continuing
without crumb` and still returned 63 aligned daily bars.

## Key demo metrics

| | MA-crossover | Buy-and-hold |
|---|---|---|
| total return | 6.27% | 10.03% |
| max drawdown | 6.00% | 9.68% |
| Sharpe-like | 1.209 | 1.477 |
| trade count | 6 | 1 |
| final equity | $106,272.05 | $110,031.36 |

On this rising synthetic path, buy-and-hold beat the crossover agent on return
and Sharpe; the agent took a smaller drawdown (6.00% vs 9.68%).

### Radar sample tape (synthetic)

| | value |
|---|---|
| profiles | 12 |
| fills | 50 |
| provenance | clean=40 dust=3 fake=3 seeded=4 |
| wallets ≥ 80 | 5 (whales 96.0–98.0) |
| BurstAlert | 1 (PEPE, 5 wallets, 2024-02-01T14:19:00) |
| ExitAlert | 1 (0xAAA1 PEPE sell 2024-02-15) |
| CopyFlow trades | 1 buy + 1 sell on AAPL (PEPE mapped) |

CopyFlow lost 2.02% on this path because the mapped AAPL bar after the 15 Feb
exit was below the 1 Feb entry — expected for a signal-replay, not a claim
about PEPE.

## Blockers

- **PEP 668:** system `pip install -e ".[dev]"` fails with
  `externally-managed-environment`. Workaround: project `.venv` (documented in
  README).
- **Paper-live:** needs `[live]` extra + Yahoo network. Tests stay offline via
  a mock fetcher. No broker clients, no real-money path, no chain RPC, no LLM
  keys. Did not clone the upstream repo.
