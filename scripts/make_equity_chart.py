"""Render the demo backtest equity curve as a dependency-free SVG.

Usage: python scripts/make_equity_chart.py [output.svg]
Defaults to docs/equity-curve.svg. Data is the bundled synthetic sample,
so the chart demos the mechanics only -- it is not a performance claim.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai_paper_trader.backtest import run_backtest
from ai_paper_trader.data import load_bars

W, H, PAD = 880, 360, 48


def polyline(values: list[float], lo: float, hi: float) -> str:
    span = (hi - lo) or 1.0
    pts = []
    for i, v in enumerate(values):
        x = PAD + i * (W - 2 * PAD) / max(len(values) - 1, 1)
        y = H - PAD - (v - lo) / span * (H - 2 * PAD)
        pts.append(f"{x:.1f},{y:.1f}")
    return " ".join(pts)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    bars = load_bars(root / "data" / "sample_prices.csv")
    result = run_backtest(bars)
    strategy = result.equity_curve
    buy_hold = [result.starting_cash * b.close / bars[0].close for b in bars]
    lo = min(min(strategy), min(buy_hold)) * 0.98
    hi = max(max(strategy), max(buy_hold)) * 1.02
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="sans-serif">
<rect width="100%" height="100%" fill="#0d1117"/>
<text x="{PAD}" y="28" fill="#e6edf3" font-size="16" font-weight="bold">Demo backtest equity (synthetic data, starting cash 10,000)</text>
<polyline fill="none" stroke="#8b949e" stroke-width="1.5" points="{polyline(buy_hold, lo, hi)}"/>
<polyline fill="none" stroke="#3fb950" stroke-width="2.5" points="{polyline(strategy, lo, hi)}"/>
<text x="{PAD}" y="{H - 14}" fill="#3fb950" font-size="13">Strategy {result.total_return_pct:+.2f}% · max drawdown {result.max_drawdown_pct:.2f}%</text>
<text x="{W - PAD}" y="{H - 14}" fill="#8b949e" font-size="13" text-anchor="end">Buy-and-hold {result.buy_and_hold_return_pct:+.2f}%</text>
</svg>
"""
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "docs" / "equity-curve.svg"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg, encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
