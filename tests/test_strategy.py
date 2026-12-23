import unittest

from ai_paper_trader.strategy import MovingAverageRsiStrategy, Signal, rsi, sma


class TestIndicators(unittest.TestCase):
    def test_sma(self):
        self.assertEqual(sma([1.0, 2.0, 3.0, 4.0], 2), 3.5)
        self.assertIsNone(sma([1.0], 5))

    def test_rsi_bounds(self):
        rising = [float(i) for i in range(1, 30)]
        falling = [float(i) for i in range(30, 1, -1)]
        self.assertEqual(rsi(rising), 100.0)
        self.assertEqual(rsi(falling), 0.0)
        self.assertEqual(rsi([5.0] * 30), 50.0)
        self.assertIsNone(rsi([1.0, 2.0]))

    def test_rsi_mixed_series_in_range(self):
        closes = [100 + (i % 5) - (i % 3) for i in range(40)]
        value = rsi([float(c) for c in closes])
        self.assertIsNotNone(value)
        self.assertGreaterEqual(value, 0.0)
        self.assertLessEqual(value, 100.0)


class TestStrategy(unittest.TestCase):
    def test_hold_without_enough_history(self):
        strategy = MovingAverageRsiStrategy()
        self.assertIs(strategy.signal([100.0] * 10), Signal.HOLD)

    def test_rejects_bad_periods(self):
        with self.assertRaises(ValueError):
            MovingAverageRsiStrategy(fast_period=30, slow_period=10)

    def test_buy_on_upward_crossover(self):
        # A decline, then a gentle climb that is not overbought:
        # alternate small up/down steps with an upward bias.
        closes = [120.0 - 0.5 * i for i in range(40)]
        price = closes[-1]
        for i in range(40):
            price += 1.0 if i % 2 == 0 else -0.6
            closes.append(price)
        strategy = MovingAverageRsiStrategy(fast_period=5, slow_period=20)
        signals = [strategy.signal(closes[: i + 1]) for i in range(len(closes))]
        self.assertIn(Signal.BUY, signals)

    def test_sell_on_downward_crossover(self):
        closes = [80.0 + 0.5 * i for i in range(40)]
        price = closes[-1]
        for i in range(40):
            price += -1.0 if i % 2 == 0 else 0.6
            closes.append(price)
        strategy = MovingAverageRsiStrategy(fast_period=5, slow_period=20)
        signals = [strategy.signal(closes[: i + 1]) for i in range(len(closes))]
        self.assertIn(Signal.SELL, signals)


if __name__ == "__main__":
    unittest.main()
