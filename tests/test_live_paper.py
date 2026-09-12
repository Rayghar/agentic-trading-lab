"""Paper-live session and risk-cap tests — offline, mocked fetcher."""

from __future__ import annotations

import pytest

from agentic_trading_lab.agents.base import TradingAgent
from agentic_trading_lab.data.synthetic import generate_gbm_ohlcv
from agentic_trading_lab.engine.live_paper import (
    PAPER_BANNER,
    PAPER_DISCLAIMER,
    PaperLiveSession,
    RiskCappedAgent,
    RiskGuard,
    RiskLimits,
    format_session_report,
)
from agentic_trading_lab.live_paper import main as live_paper_main
from agentic_trading_lab.types import Bar, Decision, MarketData, Side, Snapshot
from tests.conftest import bars_from_closes, market_from_closes, snapshot_from_closes


class AlwaysBuyAgent(TradingAgent):
    name = "always-buy"

    def __init__(self, symbol: str = "AAPL") -> None:
        self.symbol = symbol

    def decide(self, snapshot: Snapshot) -> Decision:
        price = snapshot.bars[self.symbol].close
        size = (snapshot.cash / price) if price else 0.0
        return Decision(
            symbol=self.symbol,
            side=Side.BUY,
            size=size,
            reasoning="test: buy everything",
        )


class OneShareBuyAgent(TradingAgent):
    name = "one-share-buy"

    def __init__(self, symbol: str = "AAPL") -> None:
        self.symbol = symbol

    def decide(self, snapshot: Snapshot) -> Decision:
        return Decision(
            symbol=self.symbol,
            side=Side.BUY,
            size=1.0,
            reasoning="test: buy one share",
        )


class AlwaysSellAgent(TradingAgent):
    name = "always-sell"

    def __init__(self, symbol: str = "AAPL") -> None:
        self.symbol = symbol

    def decide(self, snapshot: Snapshot) -> Decision:
        qty = snapshot.positions.get(self.symbol, 0.0)
        if qty <= 0:
            return Decision(
                symbol=self.symbol, side=Side.HOLD, size=0.0, reasoning="flat"
            )
        return Decision(
            symbol=self.symbol,
            side=Side.SELL,
            size=qty,
            reasoning="test: flatten",
        )


def _buy(symbol: str = "AAPL", size: float = 100.0) -> Decision:
    return Decision(symbol=symbol, side=Side.BUY, size=size, reasoning="unit buy")


def test_risk_limits_validate() -> None:
    with pytest.raises(ValueError):
        RiskLimits(max_position_pct=0.0)
    with pytest.raises(ValueError):
        RiskLimits(max_daily_loss_pct=1.5)
    with pytest.raises(ValueError):
        RiskLimits(max_trades_per_day=-1)


def test_position_cap_clips_oversized_buy() -> None:
    guard = RiskGuard(RiskLimits(max_position_pct=0.25), initial_cash=10_000.0)
    snap = snapshot_from_closes([100.0], cash=10_000.0)
    filtered, reason = guard.evaluate(_buy(size=1_000.0), snap)
    assert reason is None
    assert filtered.side is Side.BUY
    # 25% of 10_000 at $100 → 25 shares
    assert filtered.size == pytest.approx(25.0)
    assert "clipped" in filtered.reasoning
    assert "position cap" in filtered.reasoning


def test_position_cap_rejects_when_already_full() -> None:
    guard = RiskGuard(RiskLimits(max_position_pct=0.25), initial_cash=10_000.0)
    snap = snapshot_from_closes(
        [100.0], cash=7_500.0, positions={"AAPL": 25.0}
    )
    # equity = 7500 + 25*100 = 10_000; already at 25%
    assert snap.equity == pytest.approx(10_000.0)
    filtered, reason = guard.evaluate(_buy(size=10.0), snap)
    assert reason == "max_position_pct"
    assert filtered.side is Side.HOLD
    assert "RISK REJECT" in filtered.reasoning


def test_max_trades_per_day_rejects_after_cap() -> None:
    guard = RiskGuard(
        RiskLimits(max_position_pct=1.0, max_trades_per_day=2),
        initial_cash=10_000.0,
    )
    snap = snapshot_from_closes([100.0], cash=10_000.0)
    first, r1 = guard.evaluate(_buy(size=1.0), snap)
    second, r2 = guard.evaluate(_buy(size=1.0), snap)
    third, r3 = guard.evaluate(_buy(size=1.0), snap)
    assert r1 is None and first.side is Side.BUY
    assert r2 is None and second.side is Side.BUY
    assert r3 == "max_trades_per_day"
    assert third.side is Side.HOLD
    assert guard.trades_today == 2


def test_max_trades_resets_on_new_day() -> None:
    guard = RiskGuard(
        RiskLimits(max_position_pct=1.0, max_trades_per_day=1),
        initial_cash=10_000.0,
    )
    day1 = snapshot_from_closes([100.0], cash=10_000.0)
    a, ra = guard.evaluate(_buy(size=1.0), day1)
    b, rb = guard.evaluate(_buy(size=1.0), day1)
    assert ra is None and rb == "max_trades_per_day"

    day2 = Snapshot(
        timestamp="2024-01-03",
        bars=day1.bars,
        history=day1.history,
        cash=day1.cash,
        positions=day1.positions,
        equity=day1.equity,
    )
    c, rc = guard.evaluate(_buy(size=1.0), day2)
    assert rc is None
    assert c.side is Side.BUY


def test_daily_loss_rejects_buy_allows_sell() -> None:
    guard = RiskGuard(
        RiskLimits(max_position_pct=1.0, max_daily_loss_pct=0.03, max_trades_per_day=10),
        initial_cash=10_000.0,
    )
    day1 = snapshot_from_closes([100.0], cash=10_000.0)
    allowed, reason = guard.evaluate(_buy(size=1.0), day1)
    assert reason is None
    assert allowed.side is Side.BUY

    # Next calendar day, equity is down 5% vs yesterday's last mark.
    day2 = Snapshot(
        timestamp="2024-01-03",
        bars=day1.bars,
        history=day1.history,
        cash=9_500.0,
        positions={},
        equity=9_500.0,
    )
    rejected, why = guard.evaluate(_buy(size=1.0), day2)
    assert why == "max_daily_loss_pct"
    assert rejected.side is Side.HOLD

    sell, sell_reason = guard.evaluate(
        Decision(symbol="AAPL", side=Side.SELL, size=5.0, reasoning="flatten"),
        day2,
    )
    assert sell_reason is None
    assert sell.side is Side.SELL


def test_hold_passes_through_unmodified() -> None:
    guard = RiskGuard(RiskLimits(), initial_cash=1_000.0)
    snap = snapshot_from_closes([50.0], cash=1_000.0)
    hold = Decision(symbol="AAPL", side=Side.HOLD, size=0.0, reasoning="wait")
    out, reason = guard.evaluate(hold, snap)
    assert reason is None
    assert out is hold


def test_risk_capped_agent_wraps_inner() -> None:
    inner = AlwaysBuyAgent("AAPL")
    agent = RiskCappedAgent(
        inner, limits=RiskLimits(max_position_pct=0.10), initial_cash=1_000.0
    )
    snap = snapshot_from_closes([100.0], cash=1_000.0)
    decision = agent.decide(snap)
    assert decision.side is Side.BUY
    assert decision.size == pytest.approx(1.0)  # 10% of 1000 at $100
    assert agent.name.startswith("risk-capped:")


def test_session_with_mock_fetcher_runs() -> None:
    data = generate_gbm_ohlcv(symbols=["AAPL", "MSFT"], n_bars=40, seed=7)

    def fake_fetch(symbols, period="3mo", interval="1d"):
        assert list(symbols) == ["AAPL", "MSFT"]
        return data

    session = PaperLiveSession(
        symbols=["AAPL", "MSFT"],
        initial_cash=50_000.0,
        fast=3,
        slow=8,
        period="3mo",
        fetcher=fake_fetch,
        limits=RiskLimits(max_position_pct=0.25),
    )
    result = session.run()
    assert result.banner == PAPER_BANNER
    assert result.symbols == ["AAPL", "MSFT"]
    assert len(result.equity_curve) == len(data)
    assert result.initial_cash == 50_000.0
    assert result.final_equity == pytest.approx(result.equity_curve[-1][1])
    assert "total_return" in result.metrics
    assert "total_return" in result.buy_and_hold_metrics
    report = format_session_report(result, data, fast=3, slow=8, period="3mo")
    assert PAPER_BANNER in report
    assert PAPER_DISCLAIMER in report
    assert "NO REAL" in report


def test_session_run_with_injected_data_skips_fetcher() -> None:
    data = market_from_closes("AAPL", [100.0, 101.0, 102.0])

    def boom(*_a, **_k):
        raise AssertionError("fetcher should not be called when data is passed")

    session = PaperLiveSession(symbols=["AAPL"], fetcher=boom)
    result = session.run(data=data)
    assert len(result.equity_curve) == 3
    assert result.source == "injected"


def test_session_enforces_position_cap_on_always_buy() -> None:
    data = market_from_closes("AAPL", [100.0] * 8)
    session = PaperLiveSession(
        symbols=["AAPL"],
        initial_cash=10_000.0,
        limits=RiskLimits(max_position_pct=0.25, max_trades_per_day=20),
        agent_factory=lambda symbol: AlwaysBuyAgent(symbol),
        commission_rate=0.0,
        slippage_bps=0.0,
        fetcher=lambda *_a, **_k: data,
    )
    result = session.run()
    assert result.trades, "expected at least one clipped paper fill"
    # First fill at $100, 25% of 10k → 25 shares. Later buys rejected (already full).
    assert result.trades[0].quantity == pytest.approx(25.0)
    assert all(t.quantity <= 25.0 + 1e-9 for t in result.trades)
    assert any(reason == "max_position_pct" for _, _, reason in result.rejected)


def test_session_enforces_max_trades_per_day() -> None:
    # Same calendar day, always-buy would want a fill every bar.
    series = bars_from_closes("AAPL", [100.0, 100.0, 100.0, 100.0])
    # Force identical calendar day so the daily trade cap is the binding limit.
    dates = ["2024-01-02T09:30:00", "2024-01-02T10:30:00", "2024-01-02T11:30:00", "2024-01-02T12:30:00"]
    bars = [
        Bar(
            timestamp=ts,
            symbol=bar.symbol,
            open=bar.open,
            high=bar.high,
            low=bar.low,
            close=bar.close,
            volume=bar.volume,
        )
        for ts, bar in zip(dates, series)
    ]
    data = MarketData(symbols=["AAPL"], dates=dates, bars={"AAPL": bars})
    session = PaperLiveSession(
        symbols=["AAPL"],
        initial_cash=10_000.0,
        limits=RiskLimits(max_position_pct=0.05, max_trades_per_day=2),
        agent_factory=lambda symbol: OneShareBuyAgent(symbol),
        commission_rate=0.0,
        slippage_bps=0.0,
        fetcher=lambda *_a, **_k: data,
    )
    result = session.run()
    assert len(result.trades) == 2
    assert any(reason == "max_trades_per_day" for _, _, reason in result.rejected)


def test_session_missing_symbol_raises() -> None:
    data = market_from_closes("AAPL", [10.0, 11.0])
    session = PaperLiveSession(symbols=["MSFT"], fetcher=lambda *_a, **_k: data)
    with pytest.raises(ValueError, match="missing symbols"):
        session.run()


def test_session_requires_symbols_and_cash() -> None:
    with pytest.raises(ValueError, match="at least one symbol"):
        PaperLiveSession(symbols=[])
    with pytest.raises(ValueError, match="initial_cash"):
        PaperLiveSession(symbols=["AAPL"], initial_cash=0.0)


def test_cli_with_mock_fetcher(monkeypatch, capsys) -> None:
    data = generate_gbm_ohlcv(symbols=["AAPL", "MSFT"], n_bars=30, seed=1)

    def fake_fetch(symbols, period="3mo", interval="1d"):
        return data

    monkeypatch.setattr(
        "agentic_trading_lab.live_paper.fetch_yahoo_ohlcv", fake_fetch
    )
    code = live_paper_main(
        ["--symbols", "AAPL,MSFT", "--cash", "100000", "--fast", "5", "--slow", "20", "--period", "3mo"]
    )
    assert code == 0
    out = capsys.readouterr().out
    assert PAPER_BANNER in out
    assert "NO REAL ORDERS" in out
    assert "total return" in out
    assert "AAPL" in out
    assert "MSFT" in out
    assert "Paper-live" in out


def test_cli_days_override(monkeypatch, capsys) -> None:
    seen: dict[str, object] = {}

    def fake_fetch(symbols, period="3mo", interval="1d"):
        seen["period"] = period
        return generate_gbm_ohlcv(symbols=["AAPL"], n_bars=15, seed=2)

    monkeypatch.setattr(
        "agentic_trading_lab.live_paper.fetch_yahoo_ohlcv", fake_fetch
    )
    code = live_paper_main(["--symbols", "AAPL", "--days", "45"])
    assert code == 0
    assert seen["period"] == 45
    assert PAPER_BANNER in capsys.readouterr().out


def test_cli_reports_fetch_error(monkeypatch, capsys) -> None:
    from agentic_trading_lab.data.yahoo import YahooFinanceError

    def boom(*_a, **_k):
        raise YahooFinanceError("network down")

    monkeypatch.setattr("agentic_trading_lab.live_paper.fetch_yahoo_ohlcv", boom)
    code = live_paper_main(["--symbols", "AAPL"])
    assert code == 1
    err = capsys.readouterr().err
    assert PAPER_BANNER in err
    assert "network down" in err
