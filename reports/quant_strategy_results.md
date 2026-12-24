# Quant library strategy results

PAPER ONLY. Default rules are standard textbook defaults; none came from the TikTok video.

Costs: 5 bp per side (market maker 1 bp per fill, 3 bp on the close flatten), 0.5%/yr borrow on shorts, next-close fills, $100k start. Risk cap: 2-sigma one-day move <= 1% of equity, so returns are far below fully invested buy-and-hold partly because exposure is smaller; compare Sharpe and drawdown too.

Trades = round-trip positions per symbol. OOS = last 30% of days with the untuned defaults. Promotion needs 2 of 3 checks, positive OOS and 20+ trades.

| # | Strategy | Window | Return | Final ($100k) | Sharpe | Max DD | Trades | Buy&hold return / Sharpe / DD | PBO (<=5%) | Luck (>=95) | DSR (>=95%) | OOS (last 30%) | Passed | Promoted |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | ma_backtest | 2017-12-27 to 2026-12-23 | +34.17% | $134,170 | 0.61 | 11.8% | 19 | +214.59% / 0.77 / 33.7% | 81.3% fail | 55.5 fail | 89.9% fail | +6.51% | 0/3 | no |
| 11 | pairs | 2017-12-27 to 2026-12-23 | +10.43% | $110,434 | 0.29 | 10.2% | 86 | +111.79% / 0.54 / 32.5% | 43.7% fail | 94.0 fail | 16.2% fail | +1.64% | 0/3 | no |
| 12 | momentum | 2018-01-29 to 2026-12-23 | +44.23% | $144,226 | 0.54 | 13.4% | 65 | +155.47% / 0.68 / 35.5% | 67.1% fail | 27.5 fail | 84.2% fail | +23.85% | 0/3 | no |
| 19 | hmm_regime | 2018-12-28 to 2026-12-23 | +22.47% | $122,474 | 0.51 | 6.9% | 93 | +233.12% / 0.88 / 33.7% | 72.6% fail | 25.5 fail | 79.5% fail | +4.37% | 0/3 | no |
| 20 | risk_parity | 2017-12-27 to 2026-12-23 | +64.55% | $164,546 | 0.76 | 14.7% | 4 | +117.97% / 0.86 / 17.8% | 25.8% fail | 22.0 fail | 97.6% pass | +17.73% | 1/3 | no |
| 24 | pca_statarb | 2017-12-27 to 2026-12-23 | -16.34% | $83,659 | -0.63 | 18.5% | 785 | +170.02% / 0.71 / 35.5% | 28.6% fail | 12.5 fail | 0.1% fail | -0.61% | 0/3 | no |
| 25 | kalman | 2017-12-27 to 2026-12-23 | -9.91% | $90,092 | -0.73 | 10.8% | 110 | +101.60% / 0.48 / 43.9% | 9.9% fail | 18.0 fail | 0.0% fail | +0.23% | 0/3 | no |
| 28 | market_maker | 2026-10-05 to 2026-12-23 | -3.37% | $96,634 | -11.05 | 3.4% | 1659 | -4.62% / -0.80 / 11.6% | 0.0% pass | 0.0 fail | 0.0% fail | -0.77% | 1/3 | no |

## Rules tested

- **ma_backtest** (11 variants): Long SPY while SMA20 > SMA50, else cash.
- **pairs** (18 variants): KO vs PEP log-price spread z-score: enter beyond 2, exit inside 0.5, stop beyond 4.
- **momentum** (18 variants): Each month hold the 3 sector ETFs with the best 12-month return, skipping the latest month.
- **hmm_regime** (15 variants): Hold SPY when the walk-forward HMM puts P(calm regime) above 0.5, else cash.
- **risk_parity** (8 variants): Monthly, weight SPY, TLT, GLD and DBC so each contributes equal risk (60-day covariance).
- **pca_statarb** (12 variants): Remove 3 PCA factors; buy residual s-score below -1.25, short above +1.25, exit near zero.
- **kalman** (9 variants): EWA vs EWC: trade the Kalman forecast error when it passes 1 standard deviation, exit at zero.
- **market_maker** (9 variants): Quote both sides 1 bar-volatility from a mid skewed against inventory; 5 clips max; flat at close.
