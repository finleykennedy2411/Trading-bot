# Simple Trading Bot

A Python program that tests a trading strategy on real share prices using pretend money.
It downloads weekly prices for one company going back to 2010, runs a simple buy/sell rule
over them, and tells you what $1,000 would have become — and whether that beat just
buying the shares and holding them.

No real money is involved anywhere.

![chart](crossover/chart.png)

## The strategy: moving average crossover

- **10-week average** — the mean closing price of the last 10 weeks (the "fast" line)
- **40-week average** — the mean closing price of the last 40 weeks (the "slow" line)

| What happened | Action |
|---|---|
| Fast line crosses **above** the slow line | BUY as many whole shares as the safety rules in `policy.py` allow (at most 20% of everything you own) |
| Fast line crosses **below** the slow line | SELL everything |
| Price falls 15% below what we paid | STOP: sell everything (the stop-loss) |
| Neither | HOLD |

The *crossing* is the signal, so the program compares this week's lines with last week's.

The prices are "adjusted", which means old prices have already been corrected for stock
splits and dividends, so a split doesn't look like a crash.

## How to run it

1. Install Python 3 if you don't have it.
2. Get a free API key from https://www.alphavantage.co/support/#api-key (no card needed).
3. In this folder, copy `.env.example` to a new file called `.env` and paste your key in.
4. Install the three libraries it needs:

   ```
   pip install -r requirements.txt
   ```

5. Run it from this main folder (not from inside the `crossover` folder):

   ```
   python crossover/trading_bot.py
   ```

It prints the results and saves `crossover/chart.png` and `crossover/trades.csv`.

To see this month's momentum picks, run `python momentum/momentum_bot.py` from the same place.

## Files

| File | What it is |
|---|---|
| `crossover/trading_bot.py` | The crossover bot: strategy, backtest, chart and results |
| `momentum/momentum_bot.py` | The momentum bot: ranks 24 companies and picks the top 5 |
| `prices.py` | `get_prices` and `keep_prices_from`, shared by both bots |
| `policy.py` | The safety rules: how many shares may be bought, and the stop-loss |
| `.env` | Your API key. Never share it, never commit it. Already in `.gitignore`. |
| `prices_AAPL_weekly.json` | Downloaded weekly prices, saved so repeat runs don't use up your free API calls. Delete it to download fresh ones. |
| `crossover/trades.csv` | Every buy and sell the strategy made |
| `crossover/chart.png` | Price, both averages, and green/red triangles for each trade |

## Things to try

Change the settings at the top of `crossover/trading_bot.py`:

- `TICKER` — try `"MSFT"`, `"TSLA"`, `"NVDA"` (delete the old `prices_*.json` first, or keep it and compare)
- `SHORT_WEEKS` / `LONG_WEEKS` — try 5/20 or 13/52 and see if the result changes
- `START_DATE` — try `"2015-01-01"` or `"2020-01-01"` and see how much the starting point matters
- `STARTING_CASH` — does starting with more money change the percentage?

## Does it make money?

Usually not more than buy-and-hold. Moving average strategies react late — by the time
the lines cross, the move has already happened — and they get whipsawed in sideways
markets, buying and selling repeatedly for small losses. That's a real finding, and it's
the point of testing before you trade.

## Security note

The API key is read from `.env` using environment variables and is only ever used inside
`get_prices()`. It is never printed and never appears in the code. If you ever paste it
somewhere by accident, go to the Alpha Vantage site and get a new one.
