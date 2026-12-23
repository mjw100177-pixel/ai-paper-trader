import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from ai_paper_trader.paper import PaperTrader
from ai_paper_trader.risk import RiskManager
from ai_paper_trader.strategy import Signal


class TestRiskManager(unittest.TestCase):
    def test_stop_loss_price(self):
        risk = RiskManager(stop_loss_pct=0.05)
        self.assertAlmostEqual(risk.stop_loss_price(100.0), 95.0)

    def test_position_size_respects_cap(self):
        risk = RiskManager(risk_per_trade=0.50, max_position_fraction=0.25)
        shares = risk.position_size(equity=10_000.0, entry_price=100.0)
        self.assertAlmostEqual(shares, 25.0)  # capped at 25% of equity

    def test_position_size_by_risk(self):
        # Risk 1% of 10,000 = 100 over a 5.00 stop distance -> 20 shares.
        risk = RiskManager(risk_per_trade=0.01, stop_loss_pct=0.05)
        self.assertAlmostEqual(risk.position_size(10_000.0, 100.0), 20.0)

    def test_position_size_zero_for_bad_inputs(self):
        risk = RiskManager()
        self.assertEqual(risk.position_size(0.0, 100.0), 0.0)
        self.assertEqual(risk.position_size(10_000.0, 0.0), 0.0)

    def test_drawdown_guard(self):
        risk = RiskManager(max_drawdown=0.20)
        self.assertFalse(risk.drawdown_breached(9_000.0, 10_000.0))
        self.assertTrue(risk.drawdown_breached(7_900.0, 10_000.0))
        self.assertEqual(risk.drawdown(11_000.0, 10_000.0), 0.0)

    def test_rejects_out_of_range_settings(self):
        with self.assertRaises(ValueError):
            RiskManager(risk_per_trade=0.0)
        with self.assertRaises(ValueError):
            RiskManager(max_drawdown=1.5)


class TestPaperTrader(unittest.TestCase):
    def test_buy_and_sell_round_trip(self):
        account = PaperTrader(cash=10_000.0, fee_rate=0.0, slippage_rate=0.0)
        buy = account.buy(date(2025, 1, 2), 100.0, 10.0)
        self.assertIsNotNone(buy)
        self.assertTrue(account.in_position)
        self.assertAlmostEqual(account.cash, 9_000.0)
        sell = account.sell_all(date(2025, 1, 3), 110.0)
        self.assertIsNotNone(sell)
        self.assertFalse(account.in_position)
        self.assertAlmostEqual(account.cash, 10_100.0)
        self.assertEqual(len(account.trades), 2)

    def test_no_double_buy_or_empty_sell(self):
        account = PaperTrader(cash=10_000.0)
        self.assertIsNone(account.sell_all(date(2025, 1, 2), 100.0))
        account.buy(date(2025, 1, 2), 100.0, 1.0)
        self.assertIsNone(account.buy(date(2025, 1, 3), 100.0, 1.0))

    def test_act_applies_risk_sizing(self):
        account = PaperTrader(cash=10_000.0, fee_rate=0.0, slippage_rate=0.0)
        trade = account.act(date(2025, 1, 2), 100.0, Signal.BUY, RiskManager())
        self.assertIsNotNone(trade)
        self.assertAlmostEqual(account.shares, 20.0)
        self.assertIsNone(
            account.act(date(2025, 1, 3), 100.0, Signal.HOLD, RiskManager())
        )

    def test_save_log(self):
        account = PaperTrader(cash=10_000.0)
        account.buy(date(2025, 1, 2), 100.0, 1.0)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trades.json"
            account.save_log(path)
            payload = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(len(payload), 1)
        self.assertEqual(payload[0]["side"], "BUY")


if __name__ == "__main__":
    unittest.main()
