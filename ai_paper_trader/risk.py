"""Risk management: position sizing, stop-loss, and a drawdown guard.

These helpers are deliberately conservative. The goal of this project is
to learn how automated strategies behave, not to maximise exposure.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RiskManager:
    """Risk rules applied before and during every simulated trade.

    Attributes:
        risk_per_trade: Fraction of equity risked per trade (e.g. 0.01
            means risking 1% of equity between entry and stop-loss).
        max_position_fraction: Hard cap on position value as a fraction
            of equity, regardless of the risk calculation.
        stop_loss_pct: Stop-loss distance below entry, as a fraction.
        max_drawdown: Maximum tolerated peak-to-trough equity decline,
            as a fraction. Once breached, the guard halts new trades.
    """

    risk_per_trade: float = 0.01
    max_position_fraction: float = 0.25
    stop_loss_pct: float = 0.05
    max_drawdown: float = 0.20

    def __post_init__(self) -> None:
        for name in (
            "risk_per_trade",
            "max_position_fraction",
            "stop_loss_pct",
            "max_drawdown",
        ):
            value = getattr(self, name)
            if not 0 < value <= 1:
                raise ValueError(f"{name} must be in (0, 1], got {value}")

    def stop_loss_price(self, entry_price: float) -> float:
        """Stop-loss price for a long entry at ``entry_price``."""
        if entry_price <= 0:
            raise ValueError("entry_price must be positive")
        return entry_price * (1.0 - self.stop_loss_pct)

    def position_size(self, equity: float, entry_price: float) -> float:
        """Number of shares to buy, sized by risk and capped by equity.

        Risk-based size: risking ``risk_per_trade`` of equity over the
        entry-to-stop distance. The result is then capped so the total
        position value never exceeds ``max_position_fraction`` of equity.
        Fractional shares are allowed (this is a simulation).
        """
        if equity <= 0 or entry_price <= 0:
            return 0.0
        stop_distance = entry_price - self.stop_loss_price(entry_price)
        risk_budget = equity * self.risk_per_trade
        shares_by_risk = risk_budget / stop_distance
        shares_by_cap = (equity * self.max_position_fraction) / entry_price
        return max(0.0, min(shares_by_risk, shares_by_cap))

    def drawdown(self, equity: float, peak_equity: float) -> float:
        """Current drawdown as a fraction of peak equity (0 if at peak)."""
        if peak_equity <= 0:
            return 0.0
        return max(0.0, (peak_equity - equity) / peak_equity)

    def drawdown_breached(self, equity: float, peak_equity: float) -> bool:
        """True when the max-drawdown guard should halt trading."""
        return self.drawdown(equity, peak_equity) >= self.max_drawdown
