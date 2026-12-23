"""Trading strategy: moving-average crossover with an RSI filter.

The strategy is intentionally simple and transparent. It looks at a series
of closing prices and emits one of three signals for the latest bar:

- ``BUY``  — the fast moving average crosses above the slow one while RSI
  is not overbought.
- ``SELL`` — the fast moving average crosses below the slow one, or RSI
  spikes into strongly overbought territory.
- ``HOLD`` — anything else (including not enough history yet).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Signal(Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


def sma(values: list[float], period: int) -> float | None:
    """Simple moving average of the last ``period`` values.

    Returns ``None`` when there is not enough history.
    """
    if period <= 0:
        raise ValueError("period must be positive")
    if len(values) < period:
        return None
    return sum(values[-period:]) / period


def rsi(closes: list[float], period: int = 14) -> float | None:
    """Relative Strength Index (simple-average variant), 0-100.

    Returns ``None`` when there is not enough history. A flat series
    (no gains, no losses) returns 50.0; a series with only gains
    returns 100.0.
    """
    if period <= 0:
        raise ValueError("period must be positive")
    if len(closes) < period + 1:
        return None
    gains = 0.0
    losses = 0.0
    for prev, cur in zip(closes[-period - 1 : -1], closes[-period:]):
        change = cur - prev
        if change > 0:
            gains += change
        else:
            losses -= change
    avg_gain = gains / period
    avg_loss = losses / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


@dataclass
class MovingAverageRsiStrategy:
    """MA-crossover strategy gated by RSI.

    Attributes:
        fast_period: Lookback for the fast moving average.
        slow_period: Lookback for the slow moving average.
        rsi_period: Lookback for RSI.
        rsi_buy_max: Do not buy when RSI is at or above this level
            (avoids chasing overbought moves).
        rsi_sell_min: Sell when RSI reaches this level even without a
            bearish crossover.
    """

    fast_period: int = 10
    slow_period: int = 30
    rsi_period: int = 14
    rsi_buy_max: float = 70.0
    rsi_sell_min: float = 80.0

    def __post_init__(self) -> None:
        if self.fast_period >= self.slow_period:
            raise ValueError("fast_period must be smaller than slow_period")

    def signal(self, closes: list[float]) -> Signal:
        """Signal for the most recent bar in ``closes``."""
        if len(closes) < self.slow_period + 1:
            return Signal.HOLD

        fast_now = sma(closes, self.fast_period)
        slow_now = sma(closes, self.slow_period)
        fast_prev = sma(closes[:-1], self.fast_period)
        slow_prev = sma(closes[:-1], self.slow_period)
        current_rsi = rsi(closes, self.rsi_period)
        if None in (fast_now, slow_now, fast_prev, slow_prev, current_rsi):
            return Signal.HOLD

        crossed_up = fast_prev <= slow_prev and fast_now > slow_now
        crossed_down = fast_prev >= slow_prev and fast_now < slow_now

        if crossed_up and current_rsi < self.rsi_buy_max:
            return Signal.BUY
        if crossed_down or current_rsi >= self.rsi_sell_min:
            return Signal.SELL
        return Signal.HOLD
