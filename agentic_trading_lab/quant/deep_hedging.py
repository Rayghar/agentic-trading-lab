"""#30 Deep hedging: a small neural network (numpy, manual backprop) learns to hedge a short call
under transaction costs. All training and test paths are SYNTHETIC (GBM, volatility from real SPY)."""
import numpy as np
from scipy.stats import norm

from .common import plt, prices, savefig

STEPS, T, K, S0 = 30, 30 / 252, 100.0, 100.0


def make_paths(n, sigma, rng):
    z = rng.standard_normal((STEPS, n))
    dt = T / STEPS
    return S0 * np.exp(np.vstack([np.zeros(n), np.cumsum(-0.5 * sigma**2 * dt + sigma * np.sqrt(dt) * z, axis=0)]))


class Net:
    """delta_t = sigmoid(MLP(log-moneyness, time left, BS delta, previous delta))."""

    def __init__(self, rng, hidden=24):
        self.p = [rng.normal(0, 0.5, (4, hidden)), np.zeros(hidden), rng.normal(0, 0.2, (hidden, 1)), np.zeros(1)]

    def forward(self, x):
        h = np.tanh(x @ self.p[0] + self.p[1])
        base = np.clip(x[:, 2], 1e-4, 1 - 1e-4)  # start from Black-Scholes and learn a correction
        logit = np.log(base / (1 - base)) + (h @ self.p[2] + self.p[3])[:, 0]
        return 1 / (1 + np.exp(-logit)), (x, h, base)

    def backward(self, grad_out, out, cache):
        x, h, _ = cache
        dl = (grad_out * out * (1 - out))[:, None]
        g2, g3 = h.T @ dl, dl.sum(axis=0)
        dh = dl @ self.p[2].T * (1 - h**2)
        return [x.T @ dh, dh.sum(axis=0), g2, g3], dh @ self.p[0].T  # weight grads, input grads


def bs_delta(s, tau, sigma):
    return norm.cdf((np.log(s / K) + 0.5 * sigma**2 * tau) / (sigma * np.sqrt(tau)))


def features(paths, i, sigma, prev):
    tau = T * (1 - i / STEPS)
    return np.column_stack([np.log(paths[i] / K) / (sigma * np.sqrt(T)), np.full(paths.shape[1], tau / T),
                            bs_delta(paths[i], tau, sigma), prev])


def pnl_of(deltas, paths, premium, cost):
    prev = np.vstack([np.zeros(paths.shape[1]), deltas])
    trading = (deltas * np.diff(paths, axis=0)).sum(axis=0)
    fees = cost * (np.abs(np.diff(prev, axis=0)) * paths[:-1]).sum(axis=0) + cost * np.abs(deltas[-1]) * paths[-1]
    return premium + trading - fees - np.maximum(paths[-1] - K, 0)


def rollout(net, paths, sigma):
    n = paths.shape[1]
    prev, deltas, caches = np.zeros(n), [], []
    for i in range(STEPS):
        prev, cache = net.forward(features(paths, i, sigma, prev))
        deltas.append(prev)
        caches.append(cache)
    return np.array(deltas), caches


def entropic(pnl, lam=1.0):
    a = -lam * pnl
    return float((np.log(np.mean(np.exp(a - a.max()))) + a.max()) / lam)


def loss_and_grads(net, paths, sigma, cost, lam=1.0):
    deltas, caches = rollout(net, paths, sigma)
    pnl = pnl_of(deltas, paths, 0.0, cost)
    a = -lam * pnl
    weight = np.exp(a - a.max())
    dpnl = -weight / weight.sum()  # dLoss/dPnL
    trade = np.sign(np.diff(np.vstack([np.zeros(paths.shape[1]), deltas]), axis=0))
    grads = [np.zeros_like(p) for p in net.p]
    carry = np.zeros(paths.shape[1])  # gradient arriving through the next step's "previous delta" input
    for i in range(STEPS - 1, -1, -1):
        d = paths[i + 1] - paths[i] - cost * paths[i] * trade[i]
        d += cost * paths[i + 1] * trade[i + 1] if i + 1 < STEPS else -cost * paths[-1] * np.sign(deltas[-1])
        g, gx = net.backward(dpnl * d + carry, deltas[i], caches[i])
        carry = gx[:, 3]
        grads = [a_ + b_ for a_, b_ in zip(grads, g)]
    return entropic(pnl, lam), grads


def train(sigma, cost, iters=600, batch=1024, lr=0.01, seed=11):
    rng = np.random.default_rng(seed)
    net = Net(rng)
    m = [np.zeros_like(p) for p in net.p]
    v = [np.zeros_like(p) for p in net.p]
    for it in range(1, iters + 1):
        _, grads = loss_and_grads(net, make_paths(batch, sigma, rng), sigma, cost)
        for j, g in enumerate(grads):
            m[j] = 0.9 * m[j] + 0.1 * g
            v[j] = 0.999 * v[j] + 0.001 * g**2
            net.p[j] -= lr * (m[j] / (1 - 0.9**it)) / (np.sqrt(v[j] / (1 - 0.999**it)) + 1e-8)
    return net


def evaluate(net, sigma, cost, n=20_000, seed=99):
    paths = make_paths(n, sigma, np.random.default_rng(seed))
    d1 = 0.5 * sigma * np.sqrt(T)
    premium = S0 * (norm.cdf(d1) - norm.cdf(-d1))
    deep = pnl_of(rollout(net, paths, sigma)[0], paths, premium, cost)
    bs = np.array([bs_delta(paths[i], T * (1 - i / STEPS), sigma) for i in range(STEPS)])
    return deep, pnl_of(bs, paths, premium, cost)


def demo(args=()) -> str:
    sigma = float(np.log(prices(["SPY"], "1y")["SPY"]).diff().std() * np.sqrt(252))
    cost = 0.002
    net = train(sigma, cost)
    deep, bs = evaluate(net, sigma, cost)
    fig, ax = plt().subplots(figsize=(8, 4))
    ax.hist(bs, bins=80, alpha=0.5, label="Black-Scholes delta"), ax.hist(deep, bins=80, alpha=0.5, label="network")
    ax.legend(), ax.set_title("SYNTHETIC hedge P&L with 20bp costs")
    savefig(fig, "deep_hedging")
    return (f"Synthetic test paths (vol {sigma:.1%}, 20bp cost): entropic risk network {entropic(deep):.3f} vs "
            f"Black-Scholes delta {entropic(bs):.3f} (lower is better); mean P&L {deep.mean():+.3f} vs {bs.mean():+.3f}, "
            f"std {deep.std():.3f} vs {bs.std():.3f}")
