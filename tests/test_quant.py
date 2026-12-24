"""Offline tests for the quant library (synthetic data only)."""
import numpy as np
import pandas as pd
import pytest

pytest.importorskip("scipy")

from agentic_trading_lab.quant import run
from agentic_trading_lab.quant.engine import backtest, buy_and_hold


def frame(cols, n=700, seed=0, vol=0.01):
    rng = np.random.default_rng(seed)
    r = rng.normal(0.0003, vol, (n, len(cols)))
    return pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=pd.bdate_range("2020-01-01", periods=n), columns=cols)


def test_registry_has_all_30_projects():
    assert len(run.PROJECTS) == len(set(run.PROJECTS)) == 30
    for name in run.PROJECTS:
        assert callable(run.module(name).demo) and run.module(name).__doc__


def test_engine_fills_next_close_and_charges_costs():
    px = frame(["A"], 100)
    raw = pd.DataFrame(0.0, index=px.index, columns=["A"])
    raw.iloc[50:] = 1.0
    res = backtest(px, raw, risk_cap=None)
    assert (res.weights.iloc[:52] == 0).all().all() and res.weights.iloc[52, 0] == 1.0
    assert res.returns.iloc[52] == pytest.approx(px.A.iloc[52] / px.A.iloc[51] - 1 - 5e-4)
    assert len(res.trades) == 1


def test_engine_applies_one_percent_risk_cap_even_to_constant_signal():
    px = frame(["A"], 300, vol=0.03)
    res = backtest(px, pd.DataFrame(1.0, index=px.index, columns=["A"]))
    weights = res.weights.A[res.weights.A > 0]
    assert len(weights) and weights.median() < 0.3
    assert buy_and_hold(px).stats()["trades"] == 1


@pytest.mark.parametrize("name", [n for n in run.STRATEGIES if n != "market_maker"])
def test_strategy_signals_have_no_lookahead(name):
    s = run.module(name).STRATEGY
    px = frame(s.universe, 800, seed=4)
    full = s.signals(px, s.default)
    part = s.signals(px.iloc[:700], s.default)
    pd.testing.assert_frame_equal(full.iloc[:700], part)
    assert np.isfinite(s.run(px, s.default)[0]).all()


def test_market_maker_is_flat_each_day_and_capped():
    s = run.module("market_maker").STRATEGY
    idx = pd.DatetimeIndex([d + pd.Timedelta(minutes=570 + 5 * i)
                            for d in pd.bdate_range("2026-01-05", periods=5) for i in range(78)])
    rng = np.random.default_rng(2)
    close = 500 * np.cumprod(1 + rng.normal(0, 0.001, len(idx)))
    bars = pd.DataFrame({"Open": close, "High": close * 1.001, "Low": close * 0.999, "Close": close}, index=idx)
    res = s.backtest(bars)
    assert len(res.returns) == 3 and res.trades and res.returns.abs().max() < 0.05
    assert s.permute(bars, rng).shape == bars.shape


def test_permutation_keeps_returns_but_changes_order():
    from agentic_trading_lab.quant.strategy import permute_prices

    px = frame(["A", "B"], 100)
    out = permute_prices(px, np.random.default_rng(1))
    np.testing.assert_allclose(np.sort(out.A.pct_change().dropna()), np.sort(px.A.pct_change().dropna()))
    assert not np.allclose(out.A, px.A)


def test_robustness_rejects_noise():
    from agentic_trading_lab.quant import robustness

    s = run.module("ma_backtest").STRATEGY
    v = robustness.evaluate(s.run, s.permute, frame(["SPY"], 900, seed=9), s.default, s.grid, n_perm=20, workers=1)
    assert v["variants"] == len(s.grid) and not v["promote"]


def test_option_models_agree():
    from agentic_trading_lab.quant.binomial import crr
    from agentic_trading_lab.quant.heston import price
    from agentic_trading_lab.quant.options import bs_price, implied_vol

    bs = bs_price(100, 100, 0.5, 0.04, 0.2)
    assert crr(100, 100, 0.5, 0.04, 0.2) == pytest.approx(bs, abs=0.02)
    assert implied_vol(bs, 100, 100, 0.5, 0.04) == pytest.approx(0.2, abs=1e-6)
    assert price((0.04, 2.0, 0.04, 0.01, 0.0), 100, [100], 0.5, 0.04)[0] == pytest.approx(bs, abs=0.01)
    assert crr(100, 100, 0.5, 0.04, 0.2, call=False, american=True) > crr(100, 100, 0.5, 0.04, 0.2, call=False)


def test_risk_and_credit_maths():
    from agentic_trading_lab.quant.almgren_chriss import trajectory
    from agentic_trading_lab.quant.merton import solve
    from agentic_trading_lab.quant.risk_parity import equal_risk_weights
    from agentic_trading_lab.quant.var import var_table

    r = np.random.default_rng(0).normal(0, 0.01, 5000)
    v = var_table(r)
    assert v["normal"] == pytest.approx(0.0233, abs=0.002) and v["expected_shortfall"] > v["historical"]
    cov = np.diag([0.04, 0.01])
    np.testing.assert_allclose(equal_risk_weights(cov), [1 / 3, 2 / 3], atol=1e-4)
    path = trajectory(1000, 10, 2.0, 1e-3, 1e-4)
    assert path[0] == pytest.approx(1000) and path[-1] == pytest.approx(0) and (np.diff(path) < 0).all()
    asset, asset_vol, dd, pd_ = solve(100.0, 0.4, 80.0, 0.04)
    assert asset > 100 and asset_vol < 0.4 and dd > 0 and 0 < pd_ < 0.5


def test_purged_splits_do_not_overlap_labels():
    from agentic_trading_lab.quant.purged_cv import purged_kfold

    for train, test in purged_kfold(500, horizon=10, embargo=10):
        assert not np.intersect1d(train, test).size
        assert all(i + 10 < test[0] or i > test[-1] + 20 for i in train)


def test_deep_hedging_gradient_matches_finite_difference():
    from agentic_trading_lab.quant import deep_hedging as dh

    rng = np.random.default_rng(0)
    net, paths = dh.Net(rng, hidden=4), dh.make_paths(32, 0.2, rng)
    _, grads = dh.loss_and_grads(net, paths, 0.2, 0.002)
    eps = 1e-6
    net.p[0][1, 2] += eps
    up, _ = dh.loss_and_grads(net, paths, 0.2, 0.002)
    net.p[0][1, 2] -= 2 * eps
    down, _ = dh.loss_and_grads(net, paths, 0.2, 0.002)
    assert grads[0][1, 2] == pytest.approx((up - down) / (2 * eps), rel=1e-3, abs=1e-8)


def test_paper_step_is_paper_only_and_flags_restatement():
    from agentic_trading_lab.quant import paper

    book = paper.step("momentum", frame(run.module("momentum").STRATEGY.universe, 700))
    assert book["mode"] == "PAPER ONLY" and book["initial_cash"] == 100_000
    assert "RESTATEMENT" in paper.change_note({**book, "equity": book["equity"] - 10}, book)
