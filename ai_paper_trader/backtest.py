"""Backtester: replay bars through the strategy, risk rules, and paper
account, then summarise what would have happened.

Results on the bundled synthetic data are a demo of the mechanics only —
they are not evidence about any real market.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .data import Bar
from .paper import PaperTrader, Trade
from .risk import RiskManager
from .strategy import MovingAverageRsiStrategy, Signal


@dataclass
class BacktestResult:
    starting_cash: float
    final_equity: float
    total_return_pct: float
    buy_and_hold_return_pct: float
    num_trades: int  # completed round trips
    win_rate_pct: float
    max_drawdown_pct: float
    sharpe_ratio: float
    halted_by_drawdown_guard: bool
    trades: list[Trade] = field(default_factory=list)
    equity_curve: list[float] = field(default_factory=list)  # equity at each bar's close

    def summary(self) -> str:
        lines = [
            f"Starting cash:        {self.starting_cash:,.2f}",
            f"Final equity:         {self.final_equity:,.2f}",
            f"Strategy return:      {self.total_return_pct:+.2f}%",
            f"Buy-and-hold return:  {self.buy_and_hold_return_pct:+.2f}%",
            f"Completed trades:     {self.num_trades}",
            f"Win rate:             {self.win_rate_pct:.1f}%",
            f"Max drawdown:         {self.max_drawdown_pct:.2f}%",
            f"Sharpe ratio (ann.):  {self.sharpe_ratio:.2f}",
            f"Drawdown guard halt:  {'yes' if self.halted_by_drawdown_guard else 'no'}",
        ]
        return "\n".join(lines)


def run_backtest(
    bars: list[Bar],
    strategy: MovingAverageRsiStrategy | None = None,
    risk: RiskManager | None = None,
    starting_cash: float = 10_000.0,
) -> BacktestResult:
    """Replay ``bars`` day by day. Signals use closes up to the prior day
    and fill at the current day's close, so there is no look-ahead."""
    if len(bars) < 2:
        raise ValueError("need at least 2 bars to backtest")
    strategy = strategy or MovingAverageRsiStrategy()
    risk = risk or RiskManager()
    account = PaperTrader(cash=starting_cash)

    closes: list[float] = []
    equity_curve: list[float] = []
    peak_equity = starting_cash
    max_drawdown = 0.0
    halted = False
    round_trip_pnls: list[float] = []
    open_cost: float | None = None

    for bar in bars:
        price = bar.close
        equity_now = account.equity(price)
        peak_equity = max(peak_equity, equity_now)
        max_drawdown = max(max_drawdown, risk.drawdown(equity_now, peak_equity))

        # Stop-loss is checked against the day's low before anything else.
        if account.in_position and account.entry_price is not None:
            if bar.low <= risk.stop_loss_price(account.entry_price):
                stop_price = risk.stop_loss_price(account.entry_price)
                before = account.cash
                account.sell_all(bar.day, stop_price, reason="stop-loss")
                if open_cost is not None:
                    round_trip_pnls.append(account.cash - before - open_cost)
                    open_cost = None

        if not halted and risk.drawdown_breached(equity_now, peak_equity):
            halted = True
            if account.in_position:
                before = account.cash
                account.sell_all(bar.day, price, reason="drawdown-guard")
                if open_cost is not None:
                    round_trip_pnls.append(account.cash - before - open_cost)
                    open_cost = None

        if not halted and closes:
            signal = strategy.signal(closes)  # history before today only
            if signal is Signal.BUY and not account.in_position:
                before = account.cash
                if account.act(bar.day, price, signal, risk) is not None:
                    open_cost = before - account.cash
            elif signal is Signal.SELL and account.in_position:
                before = account.cash
                account.act(bar.day, price, signal, risk)
                if open_cost is not None:
                    round_trip_pnls.append(account.cash - before - open_cost)
                    open_cost = None

        closes.append(price)
        equity_curve.append(account.equity(price))

    # Close any open position at the final close so equity is all cash.
    if account.in_position:
        before = account.cash
        account.sell_all(bars[-1].day, bars[-1].close, reason="end-of-data")
        if open_cost is not None:
            round_trip_pnls.append(account.cash - before - open_cost)

    final_equity = account.cash
    wins = sum(1 for pnl in round_trip_pnls if pnl > 0)
    daily_returns = [
        (cur - prev) / prev
        for prev, cur in zip(equity_curve, equity_curve[1:])
        if prev > 0
    ]
    sharpe = 0.0
    if len(daily_returns) > 1:
        mean = sum(daily_returns) / len(daily_returns)
        variance = sum((r - mean) ** 2 for r in daily_returns) / (len(daily_returns) - 1)
        std = math.sqrt(variance)
        if std > 0:
            sharpe = (mean / std) * math.sqrt(252)

    return BacktestResult(
        starting_cash=starting_cash,
        final_equity=final_equity,
        total_return_pct=(final_equity / starting_cash - 1.0) * 100.0,
        buy_and_hold_return_pct=(bars[-1].close / bars[0].close - 1.0) * 100.0,
        num_trades=len(round_trip_pnls),
        win_rate_pct=(wins / len(round_trip_pnls) * 100.0) if round_trip_pnls else 0.0,
        max_drawdown_pct=max_drawdown * 100.0,
        sharpe_ratio=sharpe,
        halted_by_drawdown_guard=halted,
        trades=account.trades,
        equity_curve=equity_curve,
    )
