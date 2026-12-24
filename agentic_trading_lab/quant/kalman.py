"""#25 Kalman-filter hedge ratio on EWA/EWC (textbook default after E. Chan, Algorithmic Trading)."""
import numpy as np
import pandas as pd

from .common import plt, savefig
from .strategy import Strategy


def kalman_hedge(y: np.ndarray, x: np.ndarray, delta: float = 1e-4, ve: float = 1e-3):
    """Return (beta, alpha, standardised forecast error) using only past and current prices."""
    vw = delta / (1 - delta) * np.eye(2)
    theta, p = np.zeros(2), np.zeros((2, 2))
    out = np.zeros((len(y), 3))
    for t in range(len(y)):
        r = p + vw if t else p
        h = np.array([x[t], 1.0])
        err = y[t] - h @ theta
        q = h @ r @ h + ve
        gain = r @ h / q
        theta = theta + gain * err
        p = r - np.outer(gain, h) @ r
        out[t] = theta[0], theta[1], err / np.sqrt(q)
    return out


class Kalman(Strategy):
    name, project, universe = "kalman", 25, ["EWA", "EWC"]
    default = {"delta": 1e-4, "entry": 1.0}
    grid = [{"delta": d, "entry": e} for d in (1e-5, 1e-4, 1e-3) for e in (0.5, 1.0, 1.5)]
    max_gross = 2.0
    rules = "EWA vs EWC: trade the Kalman forecast error when it passes 1 standard deviation, exit at zero."

    def signals(self, px, p):
        y, x = px.iloc[:, 0].to_numpy(), px.iloc[:, 1].to_numpy()
        state = kalman_hedge(y, x, p["delta"])
        out = np.zeros((len(px), 2))
        pos, w = 0, np.zeros(2)
        for t in range(60, len(px)):
            beta, z = state[t, 0], state[t, 2]
            if pos and pos * z >= 0:
                pos, w = 0, np.zeros(2)
            if not pos and abs(z) > p["entry"]:
                pos = -int(np.sign(z))
                legs = np.array([y[t], -beta * x[t]])
                w = pos * legs / np.abs(legs).sum()
            out[t] = w
        return pd.DataFrame(out, index=px.index, columns=px.columns)


STRATEGY = Kalman()


def demo(args=()) -> str:
    data = STRATEGY.load()
    state = kalman_hedge(data.iloc[:, 0].to_numpy(), data.iloc[:, 1].to_numpy())
    fig, ax = plt().subplots(figsize=(9, 3.5))
    ax.plot(data.index[60:], state[60:, 0])
    ax.set_title("Kalman hedge ratio EWA on EWC")
    savefig(fig, "kalman_beta")
    return STRATEGY.summary() + f"; hedge ratio now {state[-1, 0]:.2f}"
