"""Price data: loading CSV bars and generating deterministic sample data.

The bundled sample data is synthetic — a seeded random walk with a mild
trend and seasonal wave. It exists so the backtester and paper engine can
be demoed and tested offline. It is not real market data and results on
it say nothing about real-world performance.
"""

from __future__ import annotations

import csv
import math
import random
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path


@dataclass(frozen=True)
class Bar:
    """One daily OHLCV bar."""

    day: date
    open: float
    high: float
    low: float
    close: float
    volume: int


def load_bars(path: str | Path) -> list[Bar]:
    """Load bars from a CSV with header: date,open,high,low,close,volume."""
    bars: list[Bar] = []
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            bars.append(
                Bar(
                    day=date.fromisoformat(row["date"]),
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=float(row["close"]),
                    volume=int(float(row["volume"])),
                )
            )
    bars.sort(key=lambda bar: bar.day)
    return bars


def generate_sample_bars(
    days: int = 365,
    seed: int = 42,
    start: date = date(2025, 1, 1),
    start_price: float = 100.0,
) -> list[Bar]:
    """Deterministic synthetic daily bars (same seed -> same data)."""
    rng = random.Random(seed)
    bars: list[Bar] = []
    price = start_price
    for i in range(days):
        drift = 0.0006  # mild upward trend
        seasonal = 0.004 * math.sin(i / 18.0)  # slow wave -> MA crossovers
        shock = rng.gauss(0.0, 0.014)
        open_price = price
        close_price = max(1.0, price * (1.0 + drift + seasonal + shock))
        high = max(open_price, close_price) * (1.0 + abs(rng.gauss(0.0, 0.004)))
        low = min(open_price, close_price) * (1.0 - abs(rng.gauss(0.0, 0.004)))
        volume = int(800_000 + abs(rng.gauss(0.0, 250_000)))
        bars.append(
            Bar(
                day=start + timedelta(days=i),
                open=round(open_price, 2),
                high=round(high, 2),
                low=round(low, 2),
                close=round(close_price, 2),
                volume=volume,
            )
        )
        price = close_price
    return bars


def write_bars_csv(bars: list[Bar], path: str | Path) -> None:
    """Write bars to ``path`` in the format :func:`load_bars` reads."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["date", "open", "high", "low", "close", "volume"])
        for bar in bars:
            writer.writerow(
                [
                    bar.day.isoformat(),
                    f"{bar.open:.2f}",
                    f"{bar.high:.2f}",
                    f"{bar.low:.2f}",
                    f"{bar.close:.2f}",
                    bar.volume,
                ]
            )
