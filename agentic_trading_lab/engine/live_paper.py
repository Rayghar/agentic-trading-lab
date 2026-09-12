"""Paper-live session: real market data, simulated portfolio only.

PAPER ONLY — NO REAL ORDERS

This module never talks to a broker. Fills are applied to an in-memory
``Portfolio`` / ``PaperBroker`` the same way offline backtests are.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from agentic_trading_lab.agents.base import TradingAgent
from agentic_trading_lab.agents.ma_crossover import MovingAverageCrossoverAgent
from agentic_trading_lab.engine.backtest import _buy_and_hold
from agentic_trading_lab.engine.metrics import compute_metrics
from agentic_trading_lab.engine.paper import PaperBroker
from agentic_trading_lab.types import Decision, MarketData, Side, Snapshot, Trade

PAPER_BANNER = "PAPER ONLY — NO REAL ORDERS"
PAPER_DISCLAIMER = (
    "Simulated portfolio only. No broker connection. No real money. No orders."
)

Fetcher = Callable[..., MarketData]
AgentFactory = Callable[[str], TradingAgent]


@dataclass
class RiskLimits:
    """Hard caps enforced on every paper decision."""

    max_position_pct: float = 0.25
    max_daily_loss_pct: float = 0.03
    max_trades_per_day: int = 10

    def __post_init__(self) -> None:
        if not 0.0 < self.max_position_pct <= 1.0:
            raise ValueError("max_position_pct must be in (0, 1]")
        if not 0.0 <= self.max_daily_loss_pct <= 1.0:
            raise ValueError("max_daily_loss_pct must be in [0, 1]")
        if self.max_trades_per_day < 0:
            raise ValueError("max_trades_per_day must be non-negative")


def _day_key(timestamp: str) -> str:
    return timestamp[:10]


class RiskGuard:
    """Reject or clip decisions that breach :class:`RiskLimits`.

    * ``max_position_pct`` — per-symbol notional vs current equity (BUYs clipped).
    * ``max_daily_loss_pct`` — vs previous session-day equity (BUYs rejected;
      SELLs still flatten). Overnight gaps count: day-start is yesterday's last
      marked equity, not today's already-marked-down price.
    * ``max_trades_per_day`` — allowed BUY/SELL intents per calendar day.
    """

    def __init__(self, limits: RiskLimits, initial_cash: float) -> None:
        self.limits = limits
        self._day: str | None = None
        self._day_start_equity: float = initial_cash
        self._prev_equity: float | None = None
        self._trades_today: int = 0

    @property
    def trades_today(self) -> int:
        return self._trades_today

    @property
    def day_start_equity(self) -> float:
        return self._day_start_equity

    def _roll_day(self, snapshot: Snapshot) -> None:
        day = _day_key(snapshot.timestamp)
        if self._day is None:
            self._day = day
            self._day_start_equity = snapshot.equity
            self._trades_today = 0
        elif day != self._day:
            self._day_start_equity = (
                self._prev_equity if self._prev_equity is not None else snapshot.equity
            )
            self._day = day
            self._trades_today = 0
        self._prev_equity = snapshot.equity

    def _hold(self, decision: Decision, reason: str) -> Decision:
        return Decision(
            symbol=decision.symbol,
            side=Side.HOLD,
            size=0.0,
            reasoning=f"RISK REJECT ({reason}): {decision.reasoning}",
            confidence=decision.confidence,
        )

    def evaluate(
        self, decision: Decision, snapshot: Snapshot
    ) -> tuple[Decision, str | None]:
        """Return ``(filtered_decision, reject_reason_or_None)``."""

        self._roll_day(snapshot)
        if decision.side is Side.HOLD or decision.size <= 0:
            return decision, None

        bar = snapshot.bars.get(decision.symbol)
        price = bar.close if bar is not None else 0.0

        if (
            self._day_start_equity > 0
            and decision.side is Side.BUY
            and (self._day_start_equity - snapshot.equity) / self._day_start_equity
            >= self.limits.max_daily_loss_pct
        ):
            return self._hold(decision, "max_daily_loss_pct"), "max_daily_loss_pct"

        if self._trades_today >= self.limits.max_trades_per_day:
            return self._hold(decision, "max_trades_per_day"), "max_trades_per_day"

        if decision.side is Side.BUY and price > 0 and snapshot.equity > 0:
            cap_notional = snapshot.equity * self.limits.max_position_pct
            current_qty = snapshot.positions.get(decision.symbol, 0.0)
            current_notional = current_qty * price
            room = cap_notional - current_notional
            if room <= 1e-12:
                return self._hold(decision, "max_position_pct"), "max_position_pct"
            max_qty = room / price
            if decision.size > max_qty + 1e-12:
                decision = Decision(
                    symbol=decision.symbol,
                    side=decision.side,
                    size=max_qty,
                    reasoning=(
                        f"{decision.reasoning} "
                        f"[clipped to {self.limits.max_position_pct:.0%} position cap]"
                    ),
                    confidence=decision.confidence,
                )

        if decision.side is not Side.HOLD and decision.size > 0:
            self._trades_today += 1
        return decision, None


class RiskCappedAgent(TradingAgent):
    """Wrap any :class:`TradingAgent` with a :class:`RiskGuard`."""

    name = "risk-capped"

    def __init__(
        self,
        inner: TradingAgent,
        limits: RiskLimits | None = None,
        initial_cash: float = 100_000.0,
        guard: RiskGuard | None = None,
    ) -> None:
        self.inner = inner
        self.guard = guard or RiskGuard(limits or RiskLimits(), initial_cash)
        self.name = f"risk-capped:{getattr(inner, 'name', inner.__class__.__name__)}"

    def decide(self, snapshot: Snapshot) -> Decision:
        raw = self.inner.decide(snapshot)
        filtered, _reason = self.guard.evaluate(raw, snapshot)
        return filtered


@dataclass
class PaperLiveResult:
    equity_curve: list[tuple[str, float]]
    trades: list[Trade]
    decisions: list[tuple[str, Decision]]
    rejected: list[tuple[str, Decision, str]]
    metrics: dict[str, float]
    buy_and_hold_metrics: dict[str, float] = field(default_factory=dict)
    buy_and_hold_equity_curve: list[tuple[str, float]] = field(default_factory=list)
    initial_cash: float = 0.0
    final_equity: float = 0.0
    final_cash: float = 0.0
    final_positions: dict[str, float] = field(default_factory=dict)
    limits: RiskLimits = field(default_factory=RiskLimits)
    symbols: list[str] = field(default_factory=list)
    banner: str = PAPER_BANNER
    source: str = "yahoo"


class PaperLiveSession:
    """Fetch real bars and walk a paper portfolio with risk caps.

    Inject ``fetcher`` in tests (no network). The default fetcher is Yahoo
    Finance via :func:`agentic_trading_lab.data.yahoo.fetch_yahoo_ohlcv`.
    """

    def __init__(
        self,
        symbols: list[str] | str,
        initial_cash: float = 100_000.0,
        fast: int = 5,
        slow: int = 20,
        period: str | int = "3mo",
        interval: str = "1d",
        limits: RiskLimits | None = None,
        fetcher: Fetcher | None = None,
        agent_factory: AgentFactory | None = None,
        commission_rate: float = 0.001,
        slippage_bps: float = 5.0,
    ) -> None:
        if isinstance(symbols, str):
            symbols = [part.strip().upper() for part in symbols.split(",") if part.strip()]
        else:
            symbols = [str(part).strip().upper() for part in symbols if str(part).strip()]
        if not symbols:
            raise ValueError("PaperLiveSession requires at least one symbol")
        if initial_cash <= 0:
            raise ValueError("initial_cash must be positive")
        self.symbols = symbols
        self.initial_cash = initial_cash
        self.fast = fast
        self.slow = slow
        self.period = period
        self.interval = interval
        self.limits = limits or RiskLimits()
        self.fetcher = fetcher
        self.agent_factory = agent_factory
        self.commission_rate = commission_rate
        self.slippage_bps = slippage_bps

    def _make_agent(self, symbol: str) -> TradingAgent:
        if self.agent_factory is not None:
            return self.agent_factory(symbol)
        return MovingAverageCrossoverAgent(
            symbol=symbol, fast=self.fast, slow=self.slow
        )

    def fetch(self) -> MarketData:
        if self.fetcher is not None:
            return self.fetcher(
                self.symbols, period=self.period, interval=self.interval
            )
        from agentic_trading_lab.data.yahoo import fetch_yahoo_ohlcv

        return fetch_yahoo_ohlcv(
            self.symbols, period=self.period, interval=self.interval
        )

    def run(self, data: MarketData | None = None) -> PaperLiveResult:
        """Walk ``data`` (or a fresh fetch) through :class:`PaperBroker`."""

        injected = data is not None
        data = data if data is not None else self.fetch()
        missing = [s for s in self.symbols if s not in data.symbols]
        if missing:
            raise ValueError(f"MarketData missing symbols: {missing}")

        broker = PaperBroker(
            data,
            initial_cash=self.initial_cash,
            commission_rate=self.commission_rate,
            slippage_bps=self.slippage_bps,
        )
        guard = RiskGuard(self.limits, self.initial_cash)
        agents = {symbol: self._make_agent(symbol) for symbol in self.symbols}
        rejected: list[tuple[str, Decision, str]] = []
        equity_curve: list[tuple[str, float]] = []

        while True:
            snap = broker.snapshot()
            for symbol in self.symbols:
                decision = agents[symbol].decide(snap)
                filtered, reason = guard.evaluate(decision, snap)
                if reason is not None:
                    rejected.append((snap.timestamp, decision, reason))
                broker.submit(filtered)
                snap = broker.snapshot()
            equity_curve.append((data.dates[broker.index], broker.equity()))
            if not broker.advance():
                break

        bh_curve, bh_trades = _buy_and_hold(
            data,
            self.initial_cash,
            self.commission_rate,
            self.slippage_bps,
            self.symbols[0],
        )
        final = equity_curve[-1][1] if equity_curve else self.initial_cash
        return PaperLiveResult(
            equity_curve=equity_curve,
            trades=list(broker.trades),
            decisions=list(broker.decisions),
            rejected=rejected,
            metrics=compute_metrics(equity_curve, broker.trades, self.initial_cash),
            buy_and_hold_metrics=compute_metrics(
                bh_curve, bh_trades, self.initial_cash
            ),
            buy_and_hold_equity_curve=bh_curve,
            initial_cash=self.initial_cash,
            final_equity=final,
            final_cash=float(broker.cash),
            final_positions=dict(broker.positions),
            limits=self.limits,
            symbols=list(self.symbols),
            banner=PAPER_BANNER,
            source="injected" if injected or self.fetcher is not None else "yahoo",
        )


def format_session_report(
    result: PaperLiveResult,
    data: MarketData | None = None,
    *,
    fast: int | None = None,
    slow: int | None = None,
    period: str | int | None = None,
    interval: str | None = None,
    recent: int = 8,
) -> str:
    """Human-readable paper-live report. Always starts with the safety banner."""

    def pct(value: float) -> str:
        return f"{value * 100:.2f}%"

    def block(title: str, metrics: dict[str, float]) -> list[str]:
        return [
            title,
            f"  total return : {pct(metrics.get('total_return', 0.0))}",
            f"  max drawdown : {pct(metrics.get('max_drawdown', 0.0))}",
            f"  sharpe       : {metrics.get('sharpe', 0.0):.3f}",
            f"  trade count  : {int(metrics.get('trade_count', 0))}",
            f"  final equity : ${metrics.get('final_equity', result.final_equity):,.2f}",
        ]

    window = ""
    n_bars = int(result.metrics.get("n_bars", len(result.equity_curve)))
    if data is not None and data.dates:
        window = f"  window={data.dates[0]} → {data.dates[-1]}"
    elif result.equity_curve:
        window = f"  window={result.equity_curve[0][0]} → {result.equity_curve[-1][0]}"

    agent_bit = "ma-crossover"
    if fast is not None and slow is not None:
        agent_bit = f"ma-crossover (fast={fast} slow={slow})"

    source = "Yahoo Finance (OHLCV only)"
    if period is not None or interval is not None:
        source += f"  period={period or '-'} interval={interval or '-'}"

    lines = [
        "=" * 64,
        result.banner,
        PAPER_DISCLAIMER,
        "=" * 64,
        "",
        "=== Agentic Trading Lab — paper-live ===",
        f"agent          : {agent_bit}",
        f"symbols        : {', '.join(result.symbols)}",
        f"source         : {source}",
        f"bars           : {n_bars}{window}",
        f"initial cash   : ${result.initial_cash:,.2f}",
        (
            f"risk caps      : max_position={result.limits.max_position_pct:.0%}  "
            f"max_daily_loss={result.limits.max_daily_loss_pct:.0%}  "
            f"max_trades/day={result.limits.max_trades_per_day}"
        ),
        "",
        *block("Paper-live (risk-capped, simulated)", result.metrics),
        "",
        *block(
            f"Buy-and-hold baseline ({result.symbols[0] if result.symbols else '?'})",
            result.buy_and_hold_metrics,
        ),
        "",
        "Equity (last 5):",
    ]
    tail = result.equity_curve[-5:] if result.equity_curve else []
    if not tail:
        lines.append("  (none)")
    else:
        for ts, equity in tail:
            lines.append(f"  {ts}  ${equity:,.2f}")

    lines.append("")
    lines.append("Recent decisions:")
    shown = 0
    for timestamp, decision in result.decisions:
        if decision.side is Side.HOLD and shown >= 3:
            continue
        lines.append(
            f"  {timestamp}  {decision.side.value:4s}  "
            f"{decision.symbol:6s}  size={decision.size:10.4f}  {decision.reasoning}"
        )
        shown += 1
        if shown >= recent:
            break
    if shown == 0:
        lines.append("  (none)")

    lines.append("")
    lines.append("Trades (paper fills only):")
    if not result.trades:
        lines.append("  (none)")
    else:
        for trade in result.trades[:recent]:
            lines.append(
                f"  {trade.timestamp}  {trade.side.value:4s}  "
                f"{trade.quantity:.4f} {trade.symbol} @ {trade.price:.4f}  "
                f"comm={trade.commission:.2f}"
            )
        extra = len(result.trades) - recent
        if extra > 0:
            lines.append(f"  ... {extra} more paper fill(s)")

    lines.append("")
    lines.append("Rejected by risk guard:")
    if not result.rejected:
        lines.append("  (none)")
    else:
        for timestamp, decision, reason in result.rejected[:recent]:
            lines.append(
                f"  {timestamp}  {reason}  {decision.side.value} "
                f"{decision.symbol} size={decision.size:.4f}"
            )
        extra = len(result.rejected) - recent
        if extra > 0:
            lines.append(f"  ... {extra} more rejection(s)")

    lines.append("")
    lines.append(result.banner)
    return "\n".join(lines)
