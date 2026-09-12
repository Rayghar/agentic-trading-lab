"""Cash / position book used by the backtest engine and paper broker."""

from __future__ import annotations

from dataclasses import dataclass, field

from agentic_trading_lab.types import Decision, Side, Trade


@dataclass
class Portfolio:
    cash: float
    positions: dict[str, float] = field(default_factory=dict)
    commission_rate: float = 0.001
    slippage_bps: float = 5.0
    allow_short: bool = False

    def quantity(self, symbol: str) -> float:
        return self.positions.get(symbol, 0.0)

    def equity(self, mark_prices: dict[str, float]) -> float:
        value = self.cash
        for symbol, qty in self.positions.items():
            price = mark_prices.get(symbol)
            if price is None:
                continue
            value += qty * price
        return value

    def apply(self, decision: Decision, timestamp: str, raw_price: float) -> Trade | None:
        """Fill a decision at ``raw_price`` after slippage and commission.

        Sizes are clipped so the book never goes negative-cash on buys (and
        never shorts unless ``allow_short`` is set). HOLD returns None.
        """

        if decision.side is Side.HOLD or decision.size <= 0 or raw_price <= 0:
            return None

        slip = self.slippage_bps / 10_000.0
        if decision.side is Side.BUY:
            price = raw_price * (1.0 + slip)
            max_affordable = self.cash / (price * (1.0 + self.commission_rate))
            qty = min(decision.size, max_affordable)
            if qty <= 1e-12:
                return None
            notional = qty * price
            commission = notional * self.commission_rate
            self.cash -= notional + commission
            self.positions[decision.symbol] = self.quantity(decision.symbol) + qty
            return Trade(
                timestamp=timestamp,
                symbol=decision.symbol,
                side=Side.BUY,
                quantity=qty,
                price=price,
                commission=commission,
                slippage=price - raw_price,
            )

        price = raw_price * (1.0 - slip)
        held = self.quantity(decision.symbol)
        qty = decision.size if self.allow_short else min(decision.size, held)
        if qty <= 1e-12:
            return None
        notional = qty * price
        commission = notional * self.commission_rate
        self.cash += notional - commission
        remaining = held - qty
        if abs(remaining) < 1e-12:
            self.positions.pop(decision.symbol, None)
        else:
            self.positions[decision.symbol] = remaining
        return Trade(
            timestamp=timestamp,
            symbol=decision.symbol,
            side=Side.SELL,
            quantity=qty,
            price=price,
            commission=commission,
            slippage=raw_price - price,
        )
