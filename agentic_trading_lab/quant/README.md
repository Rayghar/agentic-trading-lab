# Quant project library (30 projects)

**PAPER ONLY. No broker connections, no real orders.** The project list came from a TikTok by @tradionquant;
it gave names only, so every rule, parameter and model choice here is a standard textbook default.

```bash
pip install -e ".[quant]"
python -m agentic_trading_lab.quant.run list          # index
python -m agentic_trading_lab.quant.run <name>        # one demo
python -m agentic_trading_lab.quant.run all           # all 30 demos
python -m agentic_trading_lab.quant.run strategies    # backtests + robustness -> reports/quant_strategy_results.md
python -m agentic_trading_lab.quant.run paper         # update promoted paper books (none promoted at present)
```

Charts and cached downloads go to `quant_output/` (gitignored).

| # | Project | Demo name | Data |
|---|---|---|---|
| 1 | Monte Carlo stock simulator | `montecarlo` | Yahoo; paths synthetic |
| 2 | Returns and volatility dashboard | `dashboard` | Yahoo |
| 3 | Moving-average backtest | `ma_backtest` | Yahoo |
| 4 | Black-Scholes pricer | `black_scholes` | Yahoo option chain, FRED |
| 5 | Efficient frontier | `frontier` | Yahoo |
| 6 | VaR calculator | `var` | Yahoo |
| 7 | Kelly simulator | `kelly` | Yahoo; paths synthetic |
| 8 | Correlation heatmap | `heatmap` | Yahoo |
| 9 | Beta and CAPM regression | `capm` | Yahoo, FRED |
| 10 | Mini market terminal | `terminal` | Yahoo |
| 11 | Pairs trading | `pairs` | Yahoo |
| 12 | Momentum with costs | `momentum` | Yahoo |
| 13 | GARCH volatility | `garch` | Yahoo |
| 14 | Implied vol surface | `iv_surface` | Yahoo option chain |
| 15 | Binomial tree | `binomial` | Yahoo, FRED |
| 16 | Delta hedging sim | `delta_hedge` | Synthetic paths + real SPY path |
| 17 | Fama-French factors | `fama_french` | Ken French library, Yahoo |
| 18 | Yield curve PCA | `yield_pca` | FRED |
| 19 | Regime detection (HMM) | `hmm_regime` | Yahoo |
| 20 | Risk parity | `risk_parity` | Yahoo |
| 21 | Backtest engine | `engine` | Yahoo |
| 22 | Purged cross-validation | `purged_cv` | Yahoo |
| 23 | Deflated Sharpe | `deflated_sharpe` | Yahoo |
| 24 | PCA stat arb | `pca_statarb` | Yahoo |
| 25 | Kalman hedge ratio | `kalman` | Yahoo |
| 26 | Heston calibration | `heston` | Yahoo option chain, FRED |
| 27 | Merton credit model | `merton` | Yahoo market cap and balance sheet |
| 28 | Market-making bot (simulation) | `market_maker` | Yahoo 5m bars; fills simulated |
| 29 | Optimal execution (Almgren-Chriss) | `almgren_chriss` | Yahoo; impact coefficients assumed |
| 30 | Deep hedging | `deep_hedging` | Synthetic paths, real SPY volatility |

## How the strategy projects are judged

- $100k start, next-close fills, 5 bp per side, 0.5%/yr short borrow, no leverage beyond 2x gross on long/short books.
- Risk cap: a new position is sized so a 2-sigma one-day move (20-day covariance) loses at most 1% of equity.
- PBO and deflated Sharpe come from the shared `agentic_trading_lab/lab/robustness.py`. The luck test shuffles the
  order of days and re-runs the default rules (in `quant/robustness.py`), because the lab's random-entry test does
  not fit portfolio-weight strategies.
- Promotion to a paper book: 2 of 3 checks, positive last-30% return and at least 20 round-trip trades.

## Limits

- Yahoo data is delayed and adjusted history can be restated. Option quotes are delayed snapshots.
- Market-maker fills are a bar-based simulation and are optimistic.
- Efficient frontier and CAPM are in-sample descriptions, not forecasts.
- The universes were picked by hand today, so some selection bias remains.
