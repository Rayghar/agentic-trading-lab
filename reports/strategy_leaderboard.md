# Strategy leaderboard

**PAPER ONLY — simulated on Yahoo bars. No real orders.**

Generated 2026-12-24 10:06 ET. $100k start, 1% risk, costs included. Settings picked on the first 70% of each window; OOS = last 30%. Full-window columns include the in-sample part. 814 variants tried in total (used by DSR).

Checks: PBO < 5%, luck percentile >= 95, deflated Sharpe >= 0.95. PASS = 2 of 3, OOS > 0 and >= 20 trades.

**Read with care:** 82 books were tried. 0 pass the deflated Sharpe check (best 0.11), so no result here is clearly better than the best of that many noise trials. Treat any PASS as a candidate to watch, not a proven edge.

| Strategy | Inst | TF | Window | Trades | Win | Net P&L | Return | Max DD | PF | Sharpe | OOS | PBO | Luck | DSR | Result |
|---|---|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|---|
| S09 4H OTE swing | NQ | 1h | 2024-08-05..2026-12-24 | 289 | 43% | +63,120 | 63.12% | 8.6% | 1.33 | 1.56 | 17.15% | 4% | 100 | 0.11 | PASS |
| S05 4H FVG + Fibonacci entry | GOLD | 1h | 2024-08-05..2026-12-24 | 127 | 29% | +5,220 | 5.22% | 20.8% | 1.06 | 0.24 | 4.37% | 51% | 96 | 0.00 | fail |
| S17 NY 8:30 killzone | GOLD | 5m | 2026-10-15..2026-12-24 | 10 | 50% | +7,602 | 7.60% | 1.9% | 2.51 | 2.76 | 3.50% | 52% | 96 | 0.00 | fail |
| S07 4H order block + lower-TF order block | NQ | 1h | 2024-08-05..2026-12-24 | 153 | 36% | +20,451 | 20.45% | 12.0% | 1.21 | 0.73 | 2.35% | 79% | 96 | 0.00 | fail |
| S10 London sweep of Asia high/low | ES | 5m | 2026-10-15..2026-12-24 | 12 | 50% | +9,204 | 9.20% | 2.9% | 2.50 | 3.31 | 1.93% | 20% | 96 | 0.01 | fail |
| S16 NY sweep then FVG | GBPUSD | 5m | 2026-10-02..2026-12-24 | 11 | 45% | +6,829 | 6.83% | 3.0% | 2.12 | 2.21 | 1.29% | 4% | 95 | 0.00 | fail |
| S18 Asia session FVG | EURUSD | 5m | 2026-10-02..2026-12-24 | 24 | 50% | +6,114 | 6.11% | 2.0% | 1.49 | 1.97 | 1.28% | 19% | 95 | 0.00 | fail |
| S17 NY 8:30 killzone | ES | 5m | 2026-10-15..2026-12-24 | 10 | 60% | +10,022 | 10.02% | 1.9% | 3.34 | 3.64 | 0.63% | 21% | 98 | 0.01 | fail |
| S01 HTF bias + sweep + FVG (BSE) | EURUSD | 15m | 2026-10-02..2026-12-24 | 37 | 54% | +17,403 | 17.40% | 8.1% | 1.72 | 3.19 | -0.38% | 4% | 85 | 0.01 | fail |
| S15 Inversion FVG | NQ | 5m | 2026-10-15..2026-12-24 | 96 | 34% | +24,094 | 24.09% | 12.2% | 1.33 | 3.44 | -0.40% | 62% | 98 | 0.02 | fail |
| S09 4H OTE swing | EURUSD | 1h | 2024-03-08..2026-12-24 | 194 | 39% | +14,234 | 14.23% | 12.7% | 1.10 | 0.45 | -5.30% | 19% | 99 | 0.00 | fail |
| S15 Inversion FVG | ES | 5m | 2026-10-15..2026-12-24 | 98 | 40% | -2,185 | -2.19% | 16.5% | 0.96 | -0.30 | -7.37% | 88% | 96 | 0.00 | fail |
| S13 ICT Silver Bullet | ES | 5m | 2026-10-15..2026-12-24 | 58 | 41% | +18,344 | 18.34% | 5.7% | 1.55 | 3.19 | 11.59% | 12% | 94 | 0.01 | fail |
| S02 15M sweep then retracement | GOLD | 15m | 2026-10-15..2026-12-24 | 80 | 32% | +9,798 | 9.80% | 9.1% | 1.19 | 1.62 | 8.88% | 37% | 93 | 0.00 | fail |
| S07 4H order block + lower-TF order block | EURUSD | 1h | 2024-03-08..2026-12-24 | 176 | 36% | +1,615 | 1.61% | 13.5% | 1.02 | 0.10 | 5.97% | 10% | 86 | 0.00 | fail |
| S19 Indices 10-11am first FVG | ES | 5m | 2026-10-15..2026-12-24 | 24 | 50% | +4,204 | 4.20% | 3.3% | 1.37 | 1.69 | 4.58% | 52% | 83 | 0.00 | fail |
| S20 3-candle rule (4H FVG at key time) | GOLD | 5m | 2026-10-15..2026-12-24 | 11 | 45% | +6,494 | 6.49% | 2.9% | 2.05 | 2.38 | 3.27% | 53% | 93 | 0.00 | fail |
| S11 NY sweep of London high/low | EURUSD | 5m | 2026-10-02..2026-12-24 | 14 | 36% | +586 | 0.59% | 3.9% | 1.07 | 0.28 | 2.83% | 85% | 69 | 0.00 | fail |
| S12 NY gold: Asia range, London sweep | GOLD | 5m | 2026-10-15..2026-12-24 | 3 | 33% | +663 | 0.66% | 1.9% | 1.35 | 0.53 | 2.60% | 86% | 37 | 0.00 | fail |
| S13 ICT Silver Bullet | GBPUSD | 5m | 2026-10-02..2026-12-24 | 57 | 33% | -1,936 | -1.94% | 11.7% | 0.95 | -0.21 | 2.46% | 33% | 74 | 0.00 | fail |
| S02 15M sweep then retracement | ES | 15m | 2026-10-15..2026-12-24 | 71 | 30% | +3,268 | 3.27% | 7.7% | 1.07 | 0.72 | 2.36% | 72% | 81 | 0.00 | fail |
| S14 ICT 2022 model | GOLD | 5m | 2026-10-15..2026-12-24 | 6 | 17% | -3,130 | -3.13% | 4.9% | 0.36 | -2.19 | 1.81% | 77% | 40 | 0.00 | fail |
| S17 NY 8:30 killzone | GBPUSD | 5m | 2026-10-02..2026-12-24 | 6 | 17% | -2,391 | -2.39% | 3.9% | 0.51 | -1.39 | 1.61% | 78% | 33 | 0.00 | fail |
| S10 London sweep of Asia high/low | GOLD | 5m | 2026-10-15..2026-12-24 | 11 | 45% | +3,098 | 3.10% | 4.6% | 1.53 | 1.52 | 0.79% | 22% | 81 | 0.00 | fail |
| S19 Indices 10-11am first FVG | NQ | 5m | 2026-10-15..2026-12-24 | 27 | 41% | +2,558 | 2.56% | 4.2% | 1.20 | 1.02 | 0.74% | 52% | 56 | 0.00 | fail |
| S11 NY sweep of London high/low | GOLD | 5m | 2026-10-15..2026-12-24 | 16 | 44% | +8,498 | 8.50% | 4.7% | 1.93 | 2.74 | 0.53% | 51% | 90 | 0.00 | fail |
| S17 NY 8:30 killzone | EURUSD | 5m | 2026-10-02..2026-12-24 | 5 | 20% | -1,484 | -1.48% | 3.0% | 0.63 | -0.90 | 0.52% | 50% | 50 | 0.00 | fail |
| S18 Asia session FVG | GOLD | 5m | 2026-10-15..2026-12-24 | 34 | 35% | -507 | -0.51% | 6.0% | 0.98 | -0.06 | 0.47% | 90% | 80 | 0.00 | fail |
| S02 15M sweep then retracement | NQ | 15m | 2026-10-15..2026-12-24 | 73 | 40% | +15,828 | 15.83% | 5.6% | 1.36 | 2.45 | 0.26% | 7% | 91 | 0.00 | fail |
| S20 3-candle rule (4H FVG at key time) | GBPUSD | 5m | 2026-10-02..2026-12-24 | 9 | 22% | -2,550 | -2.55% | 3.9% | 0.64 | -1.41 | 0.24% | 49% | 54 | 0.00 | fail |
| S14 ICT 2022 model | EURUSD | 5m | 2026-10-02..2026-12-24 | 1 | 0% | -1,000 | -1.00% | 1.0% | 0.00 | -2.05 | 0.00% | 100% | 36 | 0.00 | fail |
| S14 ICT 2022 model | GBPUSD | 5m | 2026-10-02..2026-12-24 | 0 | 0% | +0 | 0.00% | 0.0% | 0.00 | 0.00 | 0.00% | 100% | n/a | 0.00 | fail |
| S14 ICT 2022 model | ES | 5m | 2026-10-15..2026-12-24 | 1 | 0% | -990 | -0.99% | 1.0% | 0.00 | -2.22 | 0.00% | 78% | 36 | 0.00 | fail |
| S16 NY sweep then FVG | NQ | 5m | 2026-10-15..2026-12-24 | 7 | 14% | -3,403 | -3.40% | 3.4% | 0.32 | -2.85 | 0.00% | 61% | 28 | 0.00 | fail |
| S01 HTF bias + sweep + FVG (BSE) | GOLD | 15m | 2026-10-15..2026-12-24 | 28 | 32% | +5,198 | 5.20% | 4.8% | 1.27 | 1.46 | -0.05% | 75% | 82 | 0.00 | fail |
| S04 4H FVG + lower-TF FVG | ES | 1h | 2024-08-05..2026-12-24 | 197 | 37% | -6,832 | -6.83% | 12.1% | 0.94 | -0.22 | -0.20% | 73% | 82 | 0.00 | fail |
| S01 HTF bias + sweep + FVG (BSE) | ES | 15m | 2026-10-15..2026-12-24 | 38 | 26% | -6 | -0.01% | 8.6% | 1.00 | 0.10 | -0.79% | 33% | 59 | 0.00 | fail |
| S15 Inversion FVG | GOLD | 5m | 2026-10-15..2026-12-24 | 96 | 40% | +12,101 | 12.10% | 8.6% | 1.20 | 2.10 | -0.96% | 10% | 93 | 0.00 | fail |
| S16 NY sweep then FVG | ES | 5m | 2026-10-15..2026-12-24 | 7 | 14% | -3,275 | -3.27% | 3.6% | 0.42 | -2.18 | -0.99% | 21% | 25 | 0.00 | fail |
| S10 London sweep of Asia high/low | GBPUSD | 5m | 2026-10-02..2026-12-24 | 7 | 57% | +2,313 | 2.31% | 1.0% | 1.75 | 1.49 | -1.00% | 57% | 90 | 0.00 | fail |
| S18 Asia session FVG | NQ | 5m | 2026-10-15..2026-12-24 | 43 | 42% | +6,768 | 6.77% | 6.0% | 1.28 | 1.77 | -1.14% | 23% | 80 | 0.00 | fail |
| S01 HTF bias + sweep + FVG (BSE) | GBPUSD | 15m | 2026-10-02..2026-12-24 | 35 | 46% | +2,883 | 2.88% | 9.0% | 1.14 | 0.91 | -1.17% | 33% | 84 | 0.00 | fail |
| S20 3-candle rule (4H FVG at key time) | NQ | 5m | 2026-10-15..2026-12-24 | 11 | 27% | -752 | -0.75% | 3.1% | 0.90 | -0.29 | -1.89% | 14% | 47 | 0.00 | fail |
| S14 ICT 2022 model | NQ | 5m | 2026-10-15..2026-12-24 | 5 | 40% | +705 | 0.71% | 1.9% | 1.24 | 0.54 | -1.90% | 66% | 64 | 0.00 | fail |
| S16 NY sweep then FVG | GOLD | 5m | 2026-10-15..2026-12-24 | 6 | 0% | -4,897 | -4.90% | 4.9% | 0.00 | -5.42 | -1.92% | 43% | 17 | 0.00 | fail |
| S10 London sweep of Asia high/low | NQ | 5m | 2026-10-15..2026-12-24 | 9 | 33% | -541 | -0.54% | 2.9% | 0.91 | -0.27 | -1.95% | 32% | 58 | 0.00 | fail |
| S16 NY sweep then FVG | EURUSD | 5m | 2026-10-02..2026-12-24 | 7 | 14% | -3,284 | -3.28% | 3.9% | 0.45 | -1.83 | -1.99% | 69% | 26 | 0.00 | fail |
| S20 3-candle rule (4H FVG at key time) | ES | 5m | 2026-10-15..2026-12-24 | 13 | 31% | -1,948 | -1.95% | 4.8% | 0.77 | -0.93 | -2.08% | 63% | 40 | 0.00 | fail |
| S11 NY sweep of London high/low | GBPUSD | 5m | 2026-10-02..2026-12-24 | 9 | 22% | -5,606 | -5.61% | 6.8% | 0.35 | -2.86 | -2.34% | 23% | 18 | 0.00 | fail |
| S06 4H FVG + lower-TF order block | GOLD | 1h | 2024-08-05..2026-12-24 | 141 | 33% | -10,031 | -10.03% | 19.4% | 0.87 | -0.42 | -2.73% | 23% | 65 | 0.00 | fail |
| S20 3-candle rule (4H FVG at key time) | EURUSD | 5m | 2026-10-02..2026-12-24 | 16 | 31% | -2,964 | -2.96% | 8.4% | 0.73 | -1.01 | -2.92% | 46% | 49 | 0.00 | fail |
| S18 Asia session FVG | GBPUSD | 5m | 2026-10-02..2026-12-24 | 27 | 33% | -3,933 | -3.93% | 11.1% | 0.78 | -1.21 | -2.95% | 54% | 57 | 0.00 | fail |
| S18 Asia session FVG | ES | 5m | 2026-10-15..2026-12-24 | 26 | 50% | +921 | 0.92% | 3.8% | 1.07 | 0.44 | -3.10% | 86% | 83 | 0.00 | fail |
| S07 4H order block + lower-TF order block | ES | 1h | 2024-08-05..2026-12-24 | 140 | 39% | +7,524 | 7.52% | 13.7% | 1.09 | 0.37 | -3.16% | 65% | 92 | 0.00 | fail |
| S10 London sweep of Asia high/low | EURUSD | 5m | 2026-10-02..2026-12-24 | 11 | 36% | +2,014 | 2.01% | 3.9% | 1.28 | 0.82 | -3.94% | 27% | 77 | 0.00 | fail |
| S03 Gold scalp Asia/London | GOLD | 5m | 2026-10-15..2026-12-24 | 71 | 34% | +1,996 | 2.00% | 10.0% | 1.04 | 0.47 | -4.23% | 68% | 79 | 0.00 | fail |
| S04 4H FVG + lower-TF FVG | GOLD | 1h | 2024-08-05..2026-12-24 | 156 | 35% | +6,840 | 6.84% | 12.2% | 1.07 | 0.30 | -4.38% | 6% | 72 | 0.00 | fail |
| S01 HTF bias + sweep + FVG (BSE) | NQ | 15m | 2026-10-15..2026-12-24 | 38 | 34% | +1,698 | 1.70% | 6.6% | 1.08 | 0.54 | -4.56% | 84% | 68 | 0.00 | fail |
| S17 NY 8:30 killzone | NQ | 5m | 2026-10-15..2026-12-24 | 14 | 14% | -4,296 | -4.30% | 6.1% | 0.56 | -1.94 | -5.25% | 58% | 23 | 0.00 | fail |
| S15 Inversion FVG | GBPUSD | 5m | 2026-10-02..2026-12-24 | 44 | 34% | -7,941 | -7.94% | 15.7% | 0.73 | -1.92 | -5.43% | 21% | 50 | 0.00 | fail |
| S09 4H OTE swing | GOLD | 1h | 2024-08-05..2026-12-24 | 186 | 37% | +5,946 | 5.95% | 14.9% | 1.05 | 0.27 | -5.69% | 25% | 91 | 0.00 | fail |
| S13 ICT Silver Bullet | GOLD | 5m | 2026-10-15..2026-12-24 | 67 | 31% | +3,924 | 3.92% | 9.7% | 1.08 | 0.76 | -6.18% | 78% | 74 | 0.00 | fail |
| S09 4H OTE swing | ES | 1h | 2024-08-05..2026-12-24 | 178 | 32% | -68 | -0.07% | 18.8% | 1.00 | 0.06 | -6.20% | 76% | 71 | 0.00 | fail |
| S02 15M sweep then retracement | GBPUSD | 15m | 2026-10-02..2026-12-24 | 103 | 31% | -21,464 | -21.46% | 26.2% | 0.65 | -3.91 | -6.34% | 21% | 22 | 0.00 | fail |
| S13 ICT Silver Bullet | NQ | 5m | 2026-10-15..2026-12-24 | 79 | 27% | -4,090 | -4.09% | 11.7% | 0.92 | -0.58 | -6.58% | 51% | 67 | 0.00 | fail |
| S02 15M sweep then retracement | EURUSD | 15m | 2026-10-02..2026-12-24 | 68 | 37% | +8,021 | 8.02% | 10.0% | 1.19 | 1.45 | -6.97% | 73% | 90 | 0.00 | fail |
| S04 4H FVG + lower-TF FVG | EURUSD | 1h | 2024-03-08..2026-12-24 | 246 | 32% | -26,517 | -26.52% | 32.4% | 0.81 | -0.85 | -8.80% | 45% | 40 | 0.00 | fail |
| S09 4H OTE swing | GBPUSD | 1h | 2024-03-08..2026-12-24 | 196 | 32% | -17,077 | -17.08% | 30.2% | 0.87 | -0.53 | -9.49% | 10% | 65 | 0.00 | fail |
| S07 4H order block + lower-TF order block | GOLD | 1h | 2024-08-05..2026-12-24 | 139 | 34% | -8,090 | -8.09% | 14.0% | 0.90 | -0.34 | -10.19% | 60% | 46 | 0.00 | fail |
| S15 Inversion FVG | EURUSD | 5m | 2026-10-02..2026-12-24 | 114 | 28% | -10,830 | -10.83% | 18.9% | 0.87 | -1.35 | -10.62% | 44% | 41 | 0.00 | fail |
| S13 ICT Silver Bullet | EURUSD | 5m | 2026-10-02..2026-12-24 | 102 | 36% | -7,909 | -7.91% | 14.5% | 0.88 | -0.98 | -10.64% | 37% | 58 | 0.00 | fail |
| S05 4H FVG + Fibonacci entry | EURUSD | 1h | 2024-03-08..2026-12-24 | 234 | 30% | -37,078 | -37.08% | 45.9% | 0.71 | -1.33 | -10.97% | 42% | 25 | 0.00 | fail |
| S06 4H FVG + lower-TF order block | ES | 1h | 2024-08-05..2026-12-24 | 159 | 27% | -12,434 | -12.43% | 23.1% | 0.89 | -0.41 | -12.07% | 35% | 81 | 0.00 | fail |
| S05 4H FVG + Fibonacci entry | GBPUSD | 1h | 2024-03-08..2026-12-24 | 199 | 26% | -23,029 | -23.03% | 35.9% | 0.82 | -0.65 | -13.20% | 13% | 60 | 0.00 | fail |
| S05 4H FVG + Fibonacci entry | ES | 1h | 2024-08-05..2026-12-24 | 170 | 25% | -23,878 | -23.88% | 33.7% | 0.80 | -0.87 | -14.01% | 73% | 58 | 0.00 | fail |
| S04 4H FVG + lower-TF FVG | GBPUSD | 1h | 2024-03-08..2026-12-24 | 228 | 36% | +6 | 0.01% | 26.2% | 1.00 | 0.06 | -15.19% | 15% | 88 | 0.00 | fail |
| S07 4H order block + lower-TF order block | GBPUSD | 1h | 2024-03-08..2026-12-24 | 166 | 31% | -20,831 | -20.83% | 32.0% | 0.81 | -0.72 | -15.27% | 68% | 35 | 0.00 | fail |
| S06 4H FVG + lower-TF order block | NQ | 1h | 2024-08-05..2026-12-24 | 195 | 22% | -38,916 | -38.92% | 43.7% | 0.66 | -1.63 | -16.06% | 95% | 29 | 0.00 | fail |
| S05 4H FVG + Fibonacci entry | NQ | 1h | 2024-08-05..2026-12-24 | 180 | 21% | -36,230 | -36.23% | 38.1% | 0.66 | -1.44 | -17.33% | 19% | 18 | 0.00 | fail |
| S06 4H FVG + lower-TF order block | GBPUSD | 1h | 2024-03-08..2026-12-24 | 207 | 23% | -33,189 | -33.19% | 44.3% | 0.75 | -0.98 | -17.55% | 59% | 36 | 0.00 | fail |
| S06 4H FVG + lower-TF order block | EURUSD | 1h | 2024-03-08..2026-12-24 | 223 | 22% | -39,124 | -39.12% | 42.6% | 0.71 | -1.18 | -20.19% | 84% | 21 | 0.00 | fail |
| S04 4H FVG + lower-TF FVG | NQ | 1h | 2024-08-05..2026-12-24 | 203 | 24% | -32,724 | -32.72% | 37.4% | 0.74 | -1.19 | -27.71% | 19% | 13 | 0.00 | fail |

## Strategies, merges and approximations

- **S01 HTF bias + sweep + FVG (BSE)** (from MK1, A2, A3, A12; 15m; EURUSD, GBPUSD, GOLD, NQ, ES): Bias = last daily close beyond a confirmed swing. Sweep = wick through latest swing/previous-day level and close back. First FVG within 12 bars. London+NY.
- **S02 15M sweep then retracement** (from A11; 15m; EURUSD, GBPUSD, GOLD, NQ, ES): No bias, any time. 'Major' level = swing with n bars each side, or previous-day level.
- **S03 Gold scalp Asia/London** (from A6; 5m; GOLD): 15M sweep/1M entry approximated on 5m. Stop unclear in source: sweep extreme. liq target capped 3R.
- **S04 4H FVG + lower-TF FVG** (from MK2, A1; 1h; EURUSD, GBPUSD, GOLD, NQ, ES): 15M confirmation approximated by a 1h FVG within 12 bars of first tap.
- **S05 4H FVG + Fibonacci entry** (from A8; 1h; EURUSD, GBPUSD, GOLD, NQ, ES): 5M entry approximated on 1h; spoken Fib level was unclear, 0.705 used.
- **S06 4H FVG + lower-TF order block** (from A9; 1h; EURUSD, GBPUSD, GOLD, NQ, ES): 15M order block approximated on 1h; displacement = FVG.
- **S07 4H order block + lower-TF order block** (from MK3, A10; 1h; EURUSD, GBPUSD, GOLD, NQ, ES): 4H order block = last opposite candle before a 4H FVG; 15M/5M block approximated on 1h.
- **S09 4H OTE swing** (from MK7, A7, A21; 1h; EURUSD, GBPUSD, GOLD, NQ, ES): Swing = 4H fractal; trend filter (A21) = 4H structure.
- **S10 London sweep of Asia high/low** (from MK4, A16; 5m; EURUSD, GBPUSD, GOLD, NQ, ES): Asia 20:00-00:00 ET; sweep 02:00 (or 03:00)-05:00; fill until 07:00.
- **S11 NY sweep of London high/low** (from MK5, A4; 5m; EURUSD, GBPUSD, GOLD): London 02:00-05:00; sweep 07:00-10:00; fill until 11:00.
- **S12 NY gold: Asia range, London sweep** (from A5; 5m; GOLD): Stop not stated in source: sweep extreme. Target opposite Asia side, capped 3R.
- **S13 ICT Silver Bullet** (from A13 (MK4 window); 5m; EURUSD, GBPUSD, GOLD, NQ, ES): London 03:00-05:00 (indices 03:00-04:00), 07:00-09:00, 10:00-11:00; first FVG per window.
- **S14 ICT 2022 model** (from A14; 5m; EURUSD, GBPUSD, GOLD, NQ, ES): Bias as S01; MSS = close beyond swing; discount/premium of the sweep leg.
- **S15 Inversion FVG** (from A15; 5m; EURUSD, GBPUSD, GOLD, NQ, ES): Target garbled in source: 2R/3R stand-in.
- **S16 NY sweep then FVG** (from A17; 5m; EURUSD, GBPUSD, GOLD, NQ, ES): 'Major level' = previous-day high/low.
- **S17 NY 8:30 killzone** (from A18; 5m; EURUSD, GBPUSD, GOLD, NQ, ES): News sweep = sweep of the 07:00-08:30 range in the daily-bias direction.
- **S18 Asia session FVG** (from A19; 5m; EURUSD, GBPUSD, GOLD, NQ, ES): Sweep = 5m swing taken within 3h before the FVG.
- **S19 Indices 10-11am first FVG** (from MK6, A20; 5m; NQ, ES): 1m approximated on 5m.
- **S20 3-candle rule (4H FVG at key time)** (from A22; 5m; EURUSD, GBPUSD, GOLD, NQ, ES): 1M/5M entry on 5m; stop = recent swing.

MK = Motion King model number; A = AtifHussainOG compendium number. S08 does not exist: MK3 (4H double order block) is merged into S07.
Not coded as separate strategies: the compendium's daily-bias, dollar-index/SMT and risk notes are filters, not entry models.

Fill rules: limit entries; stop assumed first when stop and target share a bar; no target on the fill bar; one position and max 2 trades a day per book; session trades flat by 16:00 ET; 1h trades capped at 120 bars or the week's close.
