import tempfile
import unittest
from pathlib import Path

from ai_paper_trader.backtest import run_backtest
from ai_paper_trader.data import generate_sample_bars, load_bars, write_bars_csv


class TestSampleData(unittest.TestCase):
    def test_generation_is_deterministic(self):
        first = generate_sample_bars(days=60, seed=7)
        second = generate_sample_bars(days=60, seed=7)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 60)

    def test_csv_round_trip(self):
        bars = generate_sample_bars(days=30, seed=3)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prices.csv"
            write_bars_csv(bars, path)
            loaded = load_bars(path)
        self.assertEqual(len(loaded), 30)
        self.assertEqual(loaded[0].day, bars[0].day)
        self.assertAlmostEqual(loaded[-1].close, bars[-1].close)


class TestBacktest(unittest.TestCase):
    def test_backtest_runs_on_sample_data(self):
        bars = generate_sample_bars(days=365, seed=42)
        result = run_backtest(bars, starting_cash=10_000.0)
        self.assertGreater(result.final_equity, 0.0)
        self.assertGreaterEqual(result.num_trades, 0)
        self.assertGreaterEqual(result.win_rate_pct, 0.0)
        self.assertLessEqual(result.win_rate_pct, 100.0)
        self.assertGreaterEqual(result.max_drawdown_pct, 0.0)
        # Every completed round trip contributes a BUY and a SELL.
        self.assertEqual(len(result.trades), result.num_trades * 2)

    def test_backtest_needs_data(self):
        with self.assertRaises(ValueError):
            run_backtest(generate_sample_bars(days=1))

    def test_summary_mentions_key_metrics(self):
        result = run_backtest(generate_sample_bars(days=120, seed=1))
        summary = result.summary()
        self.assertIn("Final equity", summary)
        self.assertIn("Max drawdown", summary)


if __name__ == "__main__":
    unittest.main()
