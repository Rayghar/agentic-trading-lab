# Ten famous trading signals on Bitcoin — TikTok test

**PAPER ONLY — simulated on Binance BTCUSDT bars. No real orders.**

Generated 2026-12-24 22:16 WAT. Source post: TikTok photo slideshow by @williamgiskegjerde0, "I tested 10 famous trading signals. 3.6 million minutes of Bitcoin." (https://www.tiktok.com/@williamgiskegjerde0/photo/7721951068522958102).

Data: Binance BTCUSDT 1-minute klines, 3,668,235 minutes, 2020-01-01 to 2026-12-23 (UTC), resampled to 5m, 15m, 1h and 4h candles.

## 1. Replication of the post's hit rates (15m candles, 2 hours later)

Hit = price moved in the signal's direction from the signal candle's close to the close 8 candles (2 h) later. The post does not publish code, so pattern signals use mechanical readings (section 6).

| Rank in post | Signal | Post signals | Our signals | Post hit rate | Our hit rate | Avg win | Avg loss | Avg move | After 0.1% fee |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|
| 10 | Head and shoulders | 1223 | 1,274 | 41.9% | 43.6% | 0.69% | 0.59% | -0.033% | -0.133% |
| 9 | Golden cross | 1542 | 1,565 | 44.8% | 44.7% | 0.57% | 0.51% | -0.029% | -0.129% |
| 8 | Double top and bottom | 3950 | 3,903 | 47.0% | 44.9% | 0.97% | 0.84% | -0.026% | -0.126% |
| 7 | MACD | 18924 | 19,312 | 49.2% | 49.1% | 0.58% | 0.55% | 0.005% | -0.095% |
| 6 | Fibonacci | 10302 | 10,493 | 50.9% | 52.4% | 0.64% | 0.72% | -0.009% | -0.109% |
| 5 | Fair value gap | 42642 | 41,333 | 51.9% | 50.4% | 0.55% | 0.53% | 0.012% | -0.088% |
| 4 | Liquidity sweep | 4972 | 4,984 | 53.2% | 52.0% | 0.58% | 0.72% | -0.044% | -0.144% |
| 3 | Support and resistance | 2258 | 2,305 | 54.7% | 55.0% | 0.71% | 0.82% | 0.020% | -0.080% |
| 2 | RSI | 5980 | 6,003 | 55.3% | 55.3% | 0.71% | 0.85% | 0.009% | -0.091% |
| 1 | Bollinger Bands | 14697 | 14,934 | 56.2% | 56.4% | 0.59% | 0.71% | 0.020% | -0.080% |
| - | Head and shoulders, opposite | - | 1,274 | - | 56.4% | 0.59% | 0.69% | 0.033% | -0.067% |

Post's Bollinger detail: right 56%, wins 0.58%; wrong 44%, loses 0.71%; average left 0.015%; fee 0.1%.

## 2. The 240 versions (4 candle sizes x 6 holding times x 10 signals)

Assumed grid: candle sizes 5m, 15m, 1h, 4h; holding times 30m, 1h, 2h, 4h, 8h, 24h (the post does not list them). A hold shorter than one candle means one candle.

Best of 240 versions: **RSI, 5m candles, 30m hold, 57.6%** right. Versions at or above 58%: 0. Median 51.1%; range 38.3% to 57.6%. Post: best 57.8%, "Not one reached 58%".

Opposite head and shoulders, best version: 1h / 2h, 61.3% right (253 signals).

| Signal | 5m 30m | 5m 1h | 5m 2h | 5m 4h | 5m 8h | 5m 24h | 15m 30m | 15m 1h | 15m 2h | 15m 4h | 15m 8h | 15m 24h | 1h 30m | 1h 1h | 1h 2h | 1h 4h | 1h 8h | 1h 24h | 4h 30m | 4h 1h | 4h 2h | 4h 4h | 4h 8h | 4h 24h |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Head and shoulders | 43.5% | 43.3% | 43.0% | 43.0% | 44.4% | 46.5% | 46.3% | 45.1% | 43.6% | 42.7% | 45.1% | 45.8% | 39.9% | 39.9% | 38.3% | 49.8% | 48.2% | 49.8% | 43.8% | 43.8% | 43.8% | 43.8% | 43.8% | 43.8% |
| Golden cross | 47.4% | 47.5% | 47.0% | 48.1% | 48.6% | 48.7% | 45.2% | 45.5% | 44.7% | 45.9% | 49.2% | 48.7% | 46.8% | 46.8% | 45.9% | 48.0% | 50.2% | 48.2% | 42.4% | 42.4% | 42.4% | 42.4% | 43.5% | 45.9% |
| Double top and bottom | 42.6% | 44.4% | 44.5% | 44.4% | 45.1% | 47.7% | 45.2% | 44.3% | 44.9% | 45.1% | 45.7% | 47.0% | 46.9% | 46.9% | 45.8% | 46.3% | 44.8% | 44.6% | 49.7% | 49.7% | 49.7% | 49.7% | 48.5% | 49.7% |
| MACD | 48.7% | 49.2% | 48.9% | 49.4% | 49.5% | 50.0% | 47.7% | 48.2% | 49.1% | 49.9% | 49.0% | 49.5% | 46.6% | 46.6% | 46.7% | 48.1% | 48.1% | 49.4% | 47.2% | 47.2% | 47.2% | 47.2% | 45.7% | 48.0% |
| Fibonacci | 53.9% | 52.9% | 52.7% | 51.4% | 51.5% | 50.4% | 53.4% | 53.1% | 52.4% | 51.9% | 51.8% | 51.0% | 52.0% | 52.0% | 51.9% | 53.0% | 52.0% | 51.0% | 53.4% | 53.4% | 53.4% | 53.4% | 51.4% | 51.8% |
| Fair value gap | 50.2% | 49.9% | 49.7% | 49.7% | 49.8% | 49.6% | 51.5% | 50.7% | 50.4% | 49.7% | 50.0% | 49.8% | 52.1% | 52.1% | 51.2% | 50.8% | 50.4% | 50.6% | 53.1% | 53.1% | 53.1% | 53.1% | 51.1% | 50.9% |
| Liquidity sweep | 51.3% | 52.0% | 51.8% | 52.5% | 52.7% | 53.9% | 51.0% | 52.2% | 52.0% | 52.7% | 52.6% | 53.7% | 51.4% | 51.4% | 52.3% | 52.7% | 53.0% | 52.7% | 49.7% | 49.7% | 49.7% | 49.7% | 52.1% | 52.0% |
| Support and resistance | 55.9% | 55.4% | 56.2% | 55.9% | 55.3% | 54.4% | 53.3% | 54.7% | 55.0% | 55.4% | 54.3% | 54.4% | 54.9% | 54.9% | 54.8% | 55.6% | 55.4% | 54.4% | 54.6% | 54.6% | 54.6% | 54.6% | 53.9% | 53.3% |
| RSI | 57.6% | 56.7% | 56.3% | 55.1% | 53.8% | 52.7% | 54.1% | 55.9% | 55.3% | 54.6% | 53.6% | 53.1% | 56.9% | 56.9% | 54.5% | 53.8% | 53.9% | 51.5% | 56.1% | 56.1% | 56.1% | 56.1% | 55.3% | 53.1% |
| Bollinger Bands | 56.8% | 56.2% | 55.6% | 54.6% | 53.6% | 52.1% | 55.9% | 56.3% | 56.4% | 56.2% | 54.4% | 53.4% | 54.8% | 54.8% | 54.8% | 53.2% | 54.2% | 54.0% | 53.2% | 53.2% | 53.2% | 53.2% | 51.4% | 50.1% |
| Head and shoulders, opposite | 56.5% | 56.7% | 57.0% | 57.0% | 55.6% | 53.5% | 53.7% | 54.9% | 56.4% | 57.3% | 54.8% | 54.2% | 60.1% | 60.1% | 61.3% | 50.2% | 51.8% | 50.2% | 56.2% | 56.2% | 56.2% | 56.2% | 56.2% | 56.2% |

## 3. Paper accounts on the post's own setup (15m candles, 2-hour hold)

$100k start, 1% risk per trade, costs included, one position at a time, entry at the next candle's open. Protective stop 2 x ATR(14); notional capped at 1x. PBO uses the six holding-time variants of that signal on 15m.

| Signal | Trades | Win | Return | Max DD | PF | Sharpe | IS | OOS | PBO | Luck | DSR | No-stop return | Buy & hold | Result |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|---|
| Head and shoulders | 1273 | 33% | -85.15% | 86.3% | 0.57 | -2.70 | -78.33% | -31.44% | 0% | 15 | 0.00 | -87.78% | 553.64% | fail |
| Golden cross | 1525 | 33% | -86.82% | 87.1% | 0.58 | -3.26 | -73.60% | -50.08% | 0% | 32 | 0.00 | -89.65% | 553.64% | fail |
| Double top and bottom | 3311 | 38% | -97.60% | 97.7% | 0.71 | -2.78 | -95.21% | -49.97% | 0% | 3 | 0.00 | -97.78% | 553.64% | fail |
| MACD | 13316 | 35% | -100.00% | 100.0% | 0.62 | -8.76 | -100.00% | -99.32% | 0% | 76 | 0.00 | -100.00% | 553.64% | fail |
| Fibonacci | 8076 | 40% | -100.00% | 100.0% | 0.57 | -7.31 | -99.98% | -94.63% | 0% | 3 | 0.00 | -100.00% | 553.64% | fail |
| Fair value gap | 19268 | 36% | -100.00% | 100.0% | 0.70 | -9.51 | -100.00% | -99.96% | 0% | 100 | 0.00 | -100.00% | 553.64% | fail |
| Liquidity sweep | 2922 | 39% | -98.54% | 98.5% | 0.54 | -4.56 | -94.81% | -71.95% | 0% | 1 | 0.00 | -98.70% | 553.64% | fail |
| Support and resistance | 2268 | 41% | -95.24% | 95.3% | 0.63 | -3.32 | -87.57% | -61.70% | 0% | 68 | 0.00 | -95.29% | 553.64% | fail |
| RSI | 4673 | 41% | -99.80% | 99.8% | 0.63 | -4.36 | -98.80% | -83.50% | 0% | 34 | 0.00 | -99.81% | 553.64% | fail |
| Bollinger Bands | 10781 | 40% | -100.00% | 100.0% | 0.55 | -7.87 | -99.99% | -98.39% | 0% | 79 | 0.00 | -100.00% | 553.64% | fail |
| Head and shoulders, opposite | 1272 | 42% | -75.50% | 75.8% | 0.67 | -2.14 | -57.31% | -42.60% | 0% | 84 | 0.00 | -71.81% | 553.64% | fail |

## 4. Paper accounts with the holding time picked in-sample (each signal x candle size)

Each signal x candle size is one book. Holding time is picked on the first 70% of days by daily Sharpe; OOS = last 30%. Entry at the next candle's open after the signal, exit after the holding time, one position at a time. Protective stop 2 x ATR(14) (assumption, so 1% risk has a distance); size = 1% of equity / stop distance, notional capped at 1x equity (spot). Costs 0.05% fee + 0.02% slippage per side. No-stop column = same trades held to the time exit with no stop.

| Signal | TF | Hold | Trades | Win | Return | Max DD | PF | Sharpe | IS | OOS | PBO | Luck | DSR | No-stop return | Buy & hold | Result |
|---|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|---|
| Head and shoulders, opposite | 4h | 24h | 48 | 56% | 5.47% | 4.4% | 1.35 | 0.33 | 1.40% | 4.02% | 18% | 92 | 0.00 | -2.34% | 553.64% | fail |
| Head and shoulders | 4h | 8h | 48 | 35% | -4.72% | 6.4% | 0.57 | -0.55 | 1.04% | -5.70% | 42% | 21 | 0.00 | -3.72% | 553.64% | fail |
| Golden cross | 4h | 24h | 83 | 37% | -7.45% | 9.9% | 0.73 | -0.39 | -0.82% | -6.69% | 97% | 41 | 0.00 | -7.76% | 553.64% | fail |
| Head and shoulders | 1h | 24h | 253 | 36% | -1.01% | 19.7% | 0.99 | 0.03 | 6.52% | -7.08% | 0% | 79 | 0.00 | -12.67% | 553.64% | fail |
| Bollinger Bands | 4h | 24h | 703 | 43% | -59.70% | 62.1% | 0.65 | -1.60 | -56.37% | -7.65% | 3% | 2 | 0.00 | -66.99% | 553.64% | fail |
| RSI | 4h | 24h | 391 | 45% | -33.78% | 35.1% | 0.73 | -0.95 | -27.36% | -8.84% | 84% | 25 | 0.00 | -48.92% | 553.64% | fail |
| Double top and bottom | 4h | 24h | 467 | 47% | 21.40% | 18.4% | 1.12 | 0.40 | 35.62% | -10.48% | 9% | 99 | 0.00 | 7.33% | 553.64% | fail |
| Liquidity sweep | 4h | 24h | 1016 | 48% | -33.99% | 44.6% | 0.86 | -0.63 | -26.20% | -10.55% | 29% | 75 | 0.00 | -53.65% | 553.64% | fail |
| Fair value gap | 4h | 24h | 1281 | 46% | -28.64% | 35.5% | 0.91 | -0.40 | -19.53% | -11.31% | 1% | 43 | 0.00 | -22.50% | 553.64% | fail |
| Golden cross | 1h | 8h | 393 | 42% | -13.31% | 23.4% | 0.90 | -0.28 | 0.35% | -13.62% | 12% | 97 | 0.00 | -30.96% | 553.64% | fail |
| Fibonacci | 4h | 24h | 816 | 48% | -25.72% | 26.8% | 0.88 | -0.48 | -8.65% | -18.68% | 0% | 70 | 0.00 | -29.33% | 553.64% | fail |
| Head and shoulders | 15m | 24h | 1216 | 22% | -38.93% | 60.4% | 0.94 | -0.19 | -24.41% | -19.21% | 0% | 92 | 0.00 | -67.98% | 553.64% | fail |
| Head and shoulders, opposite | 1h | 24h | 252 | 35% | -19.46% | 28.4% | 0.86 | -0.35 | 6.79% | -24.58% | 79% | 51 | 0.00 | -34.62% | 553.64% | fail |
| MACD | 4h | 8h | 1028 | 40% | -36.63% | 40.5% | 0.78 | -1.14 | -15.97% | -24.58% | 27% | 81 | 0.00 | -38.81% | 553.64% | fail |
| Liquidity sweep | 1h | 24h | 1295 | 40% | -54.01% | 58.4% | 0.89 | -0.58 | -35.56% | -28.63% | 0% | 69 | 0.00 | -73.25% | 553.64% | fail |
| Support and resistance | 4h | 24h | 1418 | 49% | -43.93% | 50.4% | 0.89 | -0.71 | -18.21% | -31.45% | 17% | 91 | 0.00 | -70.44% | 553.64% | fail |
| Double top and bottom | 15m | 24h | 1955 | 24% | -87.82% | 92.2% | 0.89 | -0.81 | -79.73% | -39.92% | 0% | 36 | 0.00 | -42.00% | 553.64% | fail |
| Fibonacci | 1h | 24h | 1910 | 37% | -87.68% | 87.8% | 0.78 | -1.34 | -79.23% | -40.70% | 0% | 11 | 0.00 | -95.43% | 553.64% | fail |
| RSI | 1h | 24h | 1169 | 36% | -77.80% | 80.5% | 0.76 | -1.21 | -62.24% | -41.19% | 0% | 12 | 0.00 | -91.98% | 553.64% | fail |
| Fair value gap | 1h | 24h | 2655 | 38% | -59.72% | 71.4% | 0.94 | -0.37 | -31.35% | -41.32% | 0% | 74 | 0.00 | -82.25% | 553.64% | fail |
| Double top and bottom | 1h | 24h | 1483 | 35% | -52.15% | 61.1% | 0.93 | -0.38 | -12.37% | -45.40% | 1% | 78 | 0.00 | -68.50% | 553.64% | fail |
| Fibonacci | 15m | 24h | 3491 | 24% | -98.86% | 99.1% | 0.82 | -1.66 | -97.75% | -49.27% | 0% | 39 | 0.00 | -95.68% | 553.64% | fail |
| Bollinger Bands | 1h | 24h | 2000 | 40% | -82.09% | 82.6% | 0.87 | -1.13 | -60.22% | -54.98% | 0% | 85 | 0.00 | -90.81% | 553.64% | fail |
| Golden cross | 15m | 24h | 1473 | 22% | -85.39% | 88.2% | 0.83 | -1.17 | -66.86% | -55.93% | 0% | 26 | 0.00 | -83.13% | 553.64% | fail |
| Support and resistance | 5m | 24h | 1985 | 17% | -86.38% | 87.6% | 0.82 | -1.07 | -68.62% | -56.58% | 0% | 68 | 0.00 | -93.97% | 553.64% | fail |
| Head and shoulders, opposite | 15m | 24h | 1094 | 25% | -44.16% | 75.8% | 0.95 | -0.36 | 30.39% | -57.18% | 0% | 98 | 0.00 | -87.26% | 553.64% | fail |
| Double top and bottom | 5m | 24h | 1694 | 16% | -95.51% | 97.4% | 0.86 | -1.14 | -89.49% | -57.23% | 0% | 6 | 0.00 | -33.11% | 553.64% | fail |
| Liquidity sweep | 15m | 24h | 1853 | 26% | -82.58% | 87.1% | 0.87 | -0.88 | -58.82% | -57.71% | 0% | 43 | 0.00 | -88.04% | 553.64% | fail |
| Support and resistance | 1h | 24h | 1640 | 39% | -68.61% | 77.5% | 0.91 | -0.79 | -24.41% | -58.47% | 0% | 94 | 0.00 | -89.01% | 553.64% | fail |
| Liquidity sweep | 5m | 24h | 2579 | 18% | -96.75% | 97.0% | 0.72 | -1.66 | -92.16% | -58.52% | 0% | 30 | 0.00 | -90.18% | 553.64% | fail |
| Support and resistance | 15m | 24h | 1868 | 25% | -86.03% | 88.2% | 0.86 | -1.06 | -65.63% | -59.36% | 0% | 85 | 0.00 | -96.47% | 553.64% | fail |
| RSI | 15m | 24h | 3032 | 24% | -98.46% | 98.8% | 0.72 | -1.73 | -96.10% | -60.40% | 0% | 16 | 0.00 | -96.84% | 553.64% | fail |
| MACD | 1h | 24h | 2223 | 37% | -63.32% | 81.7% | 0.95 | -0.48 | 5.12% | -65.10% | 0% | 86 | 0.00 | -74.62% | 553.64% | fail |
| Head and shoulders, opposite | 5m | 24h | 2967 | 15% | -90.88% | 92.4% | 0.85 | -0.93 | -73.76% | -65.25% | 0% | 92 | 0.00 | -75.58% | 553.64% | fail |
| Fibonacci | 5m | 24h | 4517 | 17% | -99.05% | 99.4% | 0.89 | -1.30 | -97.18% | -66.32% | 0% | 74 | 0.00 | -96.12% | 553.64% | fail |
| MACD | 15m | 24h | 4484 | 25% | -96.66% | 98.0% | 0.89 | -0.95 | -87.64% | -72.98% | 0% | 93 | 0.00 | -97.51% | 553.64% | fail |
| Fair value gap | 15m | 24h | 5071 | 23% | -99.32% | 99.5% | 0.88 | -1.41 | -96.92% | -78.01% | 0% | 42 | 0.00 | -96.02% | 553.64% | fail |
| Golden cross | 5m | 24h | 3948 | 13% | -97.18% | 98.0% | 0.87 | -1.20 | -87.01% | -78.29% | 0% | 89 | 0.00 | -60.07% | 553.64% | fail |
| Head and shoulders | 5m | 24h | 3460 | 11% | -99.29% | 99.6% | 0.84 | -1.84 | -95.96% | -82.47% | 0% | 22 | 0.00 | -99.20% | 553.64% | fail |
| Bollinger Bands | 15m | 24h | 4266 | 24% | -98.61% | 98.9% | 0.91 | -1.50 | -90.21% | -85.82% | 0% | 73 | 0.00 | -97.83% | 553.64% | fail |
| Bollinger Bands | 5m | 24h | 7601 | 14% | -99.99% | 100.0% | 0.75 | -2.46 | -99.75% | -96.15% | 0% | 43 | 0.00 | -94.61% | 553.64% | fail |
| RSI | 5m | 24h | 6121 | 15% | -99.99% | 100.0% | 0.82 | -2.95 | -99.77% | -96.63% | 0% | 8 | 0.00 | -96.43% | 553.64% | fail |
| Fair value gap | 5m | 24h | 8906 | 14% | -100.00% | 100.0% | 0.84 | -2.56 | -99.92% | -97.40% | 0% | 43 | 0.00 | -97.92% | 553.64% | fail |
| MACD | 5m | 24h | 8007 | 15% | -99.99% | 100.0% | 0.89 | -2.44 | -99.70% | -98.00% | 0% | 58 | 0.00 | -68.59% | 553.64% | fail |

Checks: PBO < 5%, luck percentile >= 95, deflated Sharpe >= 0.95. PASS = 2 of 3, OOS > 0 and >= 20 trades. DSR trials = 264 (every book x holding time). **Books passing: 0 of 44.**

Buy and hold BTC over the same window: 553.64% (max DD 76.6%, Sharpe 0.75).

## 5. Not testable

Last slide: "So I stopped looking for signals. My AI writes 10,240 futures instead." No model, inputs, rules or results are given, so there is nothing to implement or test.

## 6. Rules and assumptions

- **Head and shoulders** — slide: "Breaks the neckline: go with it." Implemented: Swing pivots (9 candles each side, known 9 candles later). Bearish: pivot highs L,H,R with H above both shoulders and shoulders within 3% of each other; neckline = horizontal line at the lower of the two lows between L-H and H-R; signal = first close below the neckline within 40 candles of R. Bullish = inverse, mirrored. (Pivot width and horizontal neckline chosen to reproduce the post's 1,223 signals.)
- **Golden cross** — slide: "50 average crosses the 200: go with it." Implemented: SMA50 crosses above SMA200 -> up; crosses below (death cross) -> down. Close of the crossing candle.
- **Double top and bottom** — slide: "Breaks the line between: go with it." Implemented: Two consecutive pivot highs (3 each side) 5-60 candles apart, within 1% of each other, with a dip of >= 1% between; line = lowest low between them; signal = first close below that line within 40 candles of the second top. Double bottom mirrored.
- **MACD** — slide: "The lines cross: go with it. 12, 26, 9." Implemented: MACD line (EMA12-EMA26) crosses above its EMA9 signal line -> up; below -> down.
- **Fibonacci** — slide: "Back to 61.8% of the leg: the leg goes on." Implemented: Leg = consecutive opposite swing pivots (5 each side) at least 1% tall. After the leg's end pivot is confirmed, the first candle whose range reaches the 61.8% retracement -> trade in the leg's direction. Void if price closes beyond the leg start first; expires 60 candles after the end pivot.
- **Fair value gap** — slide: "Price comes back to the gap: go with the gap." Implemented: Bullish gap: low of candle 3 > high of candle 1; zone [high1, low3]. First later candle that trades back into the zone -> up. Bearish mirrored. A touch counts even if that candle closes through the gap; untouched gaps expire after 50 candles.
- **Liquidity sweep** — slide: "Yesterday's low or high taken, closed back: turn." Implemented: Yesterday = previous UTC day. Candle trades below yesterday's low but closes back above it -> up; above yesterday's high and closes back below -> down. One signal per excursion beyond the level.
- **Support and resistance** — slide: "First touch of yesterday's low or high: bounce." Implemented: First candle of the UTC day whose low reaches yesterday's low -> up (bounce); first whose high reaches yesterday's high -> down.
- **RSI** — slide: "Under 30: up. Over 70: down. 14 candles." Implemented: Wilder RSI(14) crosses below 30 -> up; crosses above 70 -> down.
- **Bollinger Bands** — slide: "Closes outside the band: back in. 20, 2." Implemented: Close below the lower band (SMA20 - 2 population std) -> up; close above the upper band -> down. Only the first candle of each run outside the band.
- **Head and shoulders, opposite** — slide: "Do the opposite and you beat all ten." Implemented: The head-and-shoulders signal with its direction flipped.

Other assumptions: UTC days for "yesterday"; signal known at candle close; hit measured close-to-close; slippage 0.02% per side on top of the post's 0.05% fee per side; overlapping signals skipped while in a trade.
