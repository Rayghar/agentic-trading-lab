"""#28 Avellaneda-Stoikov style market-making SIMULATION on real SPY 5-minute bars (last ~60 days).

Fills are simulated: a bid (ask) quoted at the previous close fills only if the next bar trades
strictly through it. Queue position and adverse selection inside a bar are not modelled, so
results are optimistic. Flat at every session end. Costs 1 bp per fill. PAPER ONLY.
"""
import numpy as np
import pandas as pd

from .common import _fresh, max_drawdown, out_dir
from .engine import INITIAL_CASH, RISK_CAP, Result, buy_and_hold
from .strategy import Strategy

FEE = 1e-4


class MarketMaker(Strategy):
    name, project, universe = "market_maker", 28, ["SPY"]
    default = {"gamma": 0.5, "width": 1.0}
    grid = [{"gamma": g, "width": w} for g in (0.0, 0.5, 1.5) for w in (0.5, 1.0, 2.0)]
    warmup = 0
    rules = "Quote both sides 1 bar-volatility from a mid skewed against inventory; 5 clips max; flat at close."

    def load(self):
        path = out_dir() / "cache" / "spy_5m_60d.csv"
        path.parent.mkdir(exist_ok=True)
        if not _fresh(path, 12):
            import yfinance as yf

            raw = yf.download("SPY", period="60d", interval="5m", auto_adjust=True, progress=False)
            raw.columns = [c[0] for c in raw.columns]
            raw.index = raw.index.tz_convert("America/New_York").tz_localize(None)
            days = raw.index.normalize()
            now = pd.Timestamp.now(tz="America/New_York").tz_localize(None)
            if now.hour < 17:
                raw = raw[days != now.normalize()]
            raw[["Open", "High", "Low", "Close"]].dropna().to_csv(path)
        return pd.read_csv(path, index_col=0, parse_dates=True)

    def backtest(self, data, params=None) -> Result:
        p = params or self.default
        o, h, lo, c = (data[k].to_numpy() for k in ["Open", "High", "Low", "Close"])
        ret = np.diff(c, prepend=c[0]) / np.concatenate([[c[0]], c[:-1]])
        day = data.index.normalize()
        equity, daily, trades, dates = INITIAL_CASH, [], [], []
        for d in day.unique():
            idx = np.where(day == d)[0]
            if idx[0] < 80 or len(idx) < 10:
                continue
            start_eq = equity
            sigma = float(np.std(ret[idx[0] - 78 : idx[0]]))  # previous session only
            # 1% risk cap: a 2-sigma daily move on full inventory loses at most 1% of equity
            max_notional = min(equity, RISK_CAP * equity / (2 * sigma * np.sqrt(78)))
            clip = max_notional / 5
            cash, inv, lots = equity, 0.0, []
            for n, i in enumerate(idx[1:], 1):
                mid = c[i - 1]
                units = inv / (clip / mid)
                reservation = mid * (1 - p["gamma"] * units * sigma * 0.5)
                half = mid * sigma * p["width"]
                last = n == len(idx) - 1
                fills = []
                if not last:
                    bid, ask = min(reservation - half, mid), max(reservation + half, mid)
                    if lo[i] < bid and units < 4.5:
                        fills.append((clip / mid, min(bid, o[i])))
                    if h[i] > ask and units > -4.5:
                        fills.append((-clip / mid, max(ask, o[i])))
                elif inv:
                    fills.append((-inv, c[i]))
                for q, price in fills:
                    fee = abs(q) * price * (FEE if not last else 3 * FEE)
                    cash -= q * price + fee
                    inv += q
                    # FIFO-match to count round trips
                    while q and lots and np.sign(lots[0][0]) != np.sign(q):
                        m = min(abs(q), abs(lots[0][0]))
                        pnl = m * (price - lots[0][1]) * np.sign(lots[0][0])
                        trades.append(("SPY", lots[0][2], data.index[i], pnl / start_eq, False))
                        lots[0][0] -= m * np.sign(lots[0][0])
                        q -= m * np.sign(q)
                        if abs(lots[0][0]) < 1e-9:
                            lots.pop(0)
                    if abs(q) > 1e-9:
                        lots.append([q, price, data.index[i]])
            equity = cash + inv * c[idx[-1]]
            daily.append(equity / start_eq - 1)
            dates.append(d)
        return Result(pd.Series(daily, index=pd.DatetimeIndex(dates)), pd.DataFrame(), trades)

    def benchmark(self, data) -> Result:
        close = data["Close"].groupby(data.index.normalize()).last().to_frame("SPY").iloc[1:]
        return buy_and_hold(close)

    def permute(self, data, rng):
        """Shuffle bars (each bar's open/high/low/close relative to the previous close)."""
        prev = data["Close"].shift(1).bfill().to_numpy()
        rel = data.to_numpy() / prev[:, None]
        rel = rel[rng.permutation(len(rel))]
        close = prev[0] * np.cumprod(rel[:, 3])
        base = np.concatenate([[prev[0]], close[:-1]])
        return pd.DataFrame(rel * base[:, None], index=data.index, columns=data.columns)


STRATEGY = MarketMaker()


def demo(args=()) -> str:
    return "SIMULATED fills, " + STRATEGY.summary()
