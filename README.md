# AI Paper Trader

![tests](https://github.com/mjw100177-pixel/ai-paper-trader/actions/workflows/tests.yml/badge.svg)

AI Paper Trader is a small, dependency-free Python project for learning how
automated trading strategies behave — without risking any money. It combines
a transparent moving-average/RSI strategy, conservative risk rules, a
backtester, and a paper-trading engine that simulates orders and logs every
fill. Everything runs on bundled synthetic sample data, so you can clone it
and see a full backtest in seconds. It never connects to a broker and never
places a real order.

## Features

- **Strategy** (`ai_paper_trader/strategy.py`) — moving-average crossover
  (fast 10 / slow 30 by default) gated by an RSI filter: no buying into
  overbought conditions, and an RSI spike can trigger an exit on its own.
- **Risk manager** (`ai_paper_trader/risk.py`) — risk-based position sizing
  (default: risk 1% of equity per trade), a hard cap on position size
  (default: 25% of equity), a 5% stop-loss, and a max-drawdown guard that
  halts trading after a 20% peak-to-trough decline.
- **Backtester** (`ai_paper_trader/backtest.py`) — replays daily bars with
  no look-ahead (signals use history up to the prior day), simulated fees
  and slippage, and reports return, buy-and-hold comparison, win rate,
  max drawdown, and an annualised Sharpe ratio.
- **Paper-trading engine** (`ai_paper_trader/paper.py`) — a simulated
  long-only account that applies signals under the risk rules and can save
  its trade log as JSON.
- **Synthetic sample data** (`data/sample_prices.csv`) — 365 deterministic
  daily bars generated from a seeded random walk, so demos and tests are
  fully reproducible offline.
- **Zero dependencies** — Python 3.10+ standard library only.

## Quick start

```bash
git clone <your-fork-url>
cd ai-paper-trader

# Run the demo backtest on the bundled synthetic data
python -m ai_paper_trader.cli backtest

# Replay the data through the paper-trading engine and save a trade log
python -m ai_paper_trader.cli paper --log trades.json

# Regenerate the synthetic sample data (deterministic, seed 42)
python -m ai_paper_trader.cli generate-data

# Run the test suite
python -m unittest discover -s tests -v
```

You can also backtest your own daily data in the same CSV format
(`date,open,high,low,close,volume`):

```bash
python -m ai_paper_trader.cli backtest --data path/to/prices.csv --cash 50000
```

## Demo results (synthetic data)

Output of `python -m ai_paper_trader.cli backtest` on the bundled synthetic
sample data (365 bars, 2025-01-01 to 2025-12-31, starting cash 10,000):

```
Loaded 365 bars (2025-01-01 to 2025-12-31)
Starting cash:        10,000.00
Final equity:         10,255.67
Strategy return:      +2.56%
Buy-and-hold return:  +59.91%
Completed trades:     2
Win rate:             100.0%
Max drawdown:         0.74%
Sharpe ratio (ann.):  1.24
Drawdown guard halt:  no
```

![Demo equity curve](docs/equity-curve.svg)

Regenerate the chart with `python scripts/make_equity_chart.py` (standard
library only, like the rest of the project).

These numbers describe behaviour on made-up data with a strong upward
drift, where a cautious, mostly-out-of-the-market strategy naturally lags
buy-and-hold. They are a demo of the mechanics, **not** a performance claim
about any real market.

## Architecture

```
ai_paper_trader/
    strategy.py   # SMA / RSI indicators + crossover strategy -> Signal
    risk.py       # position sizing, stop-loss, drawdown guard
    paper.py      # simulated account, fills, JSON trade log
    backtest.py   # bar-by-bar replay + performance metrics
    data.py       # CSV loading + deterministic synthetic data generator
    cli.py        # generate-data / backtest / paper commands
data/
    sample_prices.csv
tests/            # unittest suite (22 tests)
scripts/          # equity-curve SVG chart generator
docs/             # generated demo chart
```

Data flows one way: bars feed the strategy, the strategy emits a signal,
the risk manager sizes (or vetoes) the trade, and the paper account records
the simulated fill. The backtester is just that loop run over history.

## Roadmap

- **LLM market-sentiment layer (planned, not built yet)** — integrate the
  Grok API to summarise news and social sentiment for a symbol and use it as
  an additional filter on strategy signals (e.g. skip buys when sentiment is
  sharply negative). This is the main reason the project is applying for
  Grok developer access; no LLM code exists in the repo yet.
- Multi-symbol portfolios with per-symbol risk budgets.
- Walk-forward parameter testing to check for overfitting.
- A live-data paper mode that polls public price feeds (still simulated
  fills only).
- HTML equity-curve report generated from the trade log.

## Disclaimer

This project is for education and research only. It is **paper trading
only**: no real money, no broker connection, no real orders. Nothing here
is financial advice, and the bundled data is synthetic. Automated trading
with real money can lose money quickly — do your own research and consider
speaking to a licensed financial adviser before risking capital.

## License

MIT — see [LICENSE](LICENSE).
