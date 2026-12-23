"""Paper-trading engine: simulated orders and a trade log.

Every "fill" here is imaginary. The engine tracks cash, an optional long
position, and a list of simulated trades that can be saved as JSON.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

from .risk import RiskManager
from .strategy import Signal


@dataclass
class Trade:
    """One simulated fill."""

    day: str  # ISO date
    side: str  # "BUY" or "SELL"
    price: float
    shares: float
    reason: str  # e.g. "signal", "stop-loss", "end-of-data"


@dataclass
class PaperTrader:
    """A minimal long-only paper-trading account.

    Attributes:
        cash: Simulated cash balance.
        fee_rate: Simulated commission as a fraction of trade value.
        slippage_rate: Simulated slippage as a fraction of price
            (buys fill slightly higher, sells slightly lower).
    """

    cash: float = 10_000.0
    fee_rate: float = 0.0005
    slippage_rate: float = 0.0005
    shares: float = 0.0
    entry_price: float | None = None
    trades: list[Trade] = field(default_factory=list)

    @property
    def in_position(self) -> bool:
        return self.shares > 0

    def equity(self, price: float) -> float:
        """Total simulated account value at ``price``."""
        return self.cash + self.shares * price

    def buy(self, day: date, price: float, shares: float, reason: str = "signal") -> Trade | None:
        """Simulate buying ``shares`` at ``price``. None if unaffordable."""
        if shares <= 0 or price <= 0 or self.in_position:
            return None
        fill = price * (1.0 + self.slippage_rate)
        cost = fill * shares * (1.0 + self.fee_rate)
        if cost > self.cash:
            shares = self.cash / (fill * (1.0 + self.fee_rate))
            cost = fill * shares * (1.0 + self.fee_rate)
            if shares <= 0:
                return None
        self.cash -= cost
        self.shares = shares
        self.entry_price = fill
        trade = Trade(day.isoformat(), "BUY", round(fill, 4), round(shares, 6), reason)
        self.trades.append(trade)
        return trade

    def sell_all(self, day: date, price: float, reason: str = "signal") -> Trade | None:
        """Simulate selling the whole position at ``price``."""
        if not self.in_position or price <= 0:
            return None
        fill = price * (1.0 - self.slippage_rate)
        proceeds = fill * self.shares * (1.0 - self.fee_rate)
        self.cash += proceeds
        trade = Trade(day.isoformat(), "SELL", round(fill, 4), round(self.shares, 6), reason)
        self.trades.append(trade)
        self.shares = 0.0
        self.entry_price = None
        return trade

    def act(
        self,
        day: date,
        price: float,
        signal: Signal,
        risk: RiskManager,
    ) -> Trade | None:
        """Apply a strategy signal under the risk rules."""
        if signal is Signal.BUY and not self.in_position:
            shares = risk.position_size(self.equity(price), price)
            return self.buy(day, price, shares, reason="signal")
        if signal is Signal.SELL and self.in_position:
            return self.sell_all(day, price, reason="signal")
        return None

    def save_log(self, path: str | Path) -> None:
        """Write the simulated trade log as JSON."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = [asdict(trade) for trade in self.trades]
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
