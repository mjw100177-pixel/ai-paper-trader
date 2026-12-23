"""Command-line interface.

Examples:
    python -m ai_paper_trader.cli generate-data
    python -m ai_paper_trader.cli backtest
    python -m ai_paper_trader.cli paper --log trades.json
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .backtest import run_backtest
from .data import generate_sample_bars, load_bars, write_bars_csv
from .paper import PaperTrader
from .risk import RiskManager
from .strategy import MovingAverageRsiStrategy

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "data" / "sample_prices.csv"


def _load_or_generate(path: Path):
    if path.exists():
        return load_bars(path)
    bars = generate_sample_bars()
    write_bars_csv(bars, path)
    print(f"No data file found; generated synthetic sample data at {path}")
    return bars


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ai-paper-trader",
        description="Paper-trading (simulated) AI-assisted trading bot. "
        "No real money, no broker, no real orders.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate-data", help="Write deterministic synthetic sample data")
    gen.add_argument("--output", type=Path, default=DEFAULT_DATA)
    gen.add_argument("--days", type=int, default=365)
    gen.add_argument("--seed", type=int, default=42)

    back = sub.add_parser("backtest", help="Backtest the strategy on price data")
    back.add_argument("--data", type=Path, default=DEFAULT_DATA)
    back.add_argument("--cash", type=float, default=10_000.0)

    paper = sub.add_parser("paper", help="Replay data through the paper-trading engine")
    paper.add_argument("--data", type=Path, default=DEFAULT_DATA)
    paper.add_argument("--cash", type=float, default=10_000.0)
    paper.add_argument("--log", type=Path, default=None, help="Save simulated trades as JSON")

    args = parser.parse_args(argv)

    if args.command == "generate-data":
        bars = generate_sample_bars(days=args.days, seed=args.seed)
        write_bars_csv(bars, args.output)
        print(f"Wrote {len(bars)} synthetic daily bars to {args.output}")
        return 0

    bars = _load_or_generate(args.data)
    print(f"Loaded {len(bars)} bars ({bars[0].day} to {bars[-1].day})")

    if args.command == "backtest":
        result = run_backtest(bars, starting_cash=args.cash)
        print(result.summary())
        return 0

    if args.command == "paper":
        strategy = MovingAverageRsiStrategy()
        risk = RiskManager()
        account = PaperTrader(cash=args.cash)
        closes: list[float] = []
        for bar in bars:
            if closes:
                trade = account.act(bar.day, bar.close, strategy.signal(closes), risk)
                if trade is not None:
                    print(
                        f"{trade.day} {trade.side:4s} {trade.shares:.4f} shares "
                        f"@ {trade.price:.2f} ({trade.reason})"
                    )
            closes.append(bar.close)
        if account.in_position:
            trade = account.sell_all(bars[-1].day, bars[-1].close, reason="end-of-data")
            if trade is not None:
                print(
                    f"{trade.day} {trade.side:4s} {trade.shares:.4f} shares "
                    f"@ {trade.price:.2f} ({trade.reason})"
                )
        print(f"Final simulated cash: {account.cash:,.2f} (started {args.cash:,.2f})")
        if args.log is not None:
            account.save_log(args.log)
            print(f"Saved {len(account.trades)} simulated trades to {args.log}")
        return 0

    return 1  # pragma: no cover - argparse enforces valid commands


if __name__ == "__main__":
    raise SystemExit(main())
