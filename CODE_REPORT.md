# Code report: the momentum bot

_Updated 10 Dec 2026 (first written 3 Dec). No code was changed to write this._

**What this report is based on.** I read `CLAUDE.md`, `SPEC.md`, `STATUS.md` and every Python file on the `step-g-live-trader` branch: `prices.py`, `policy.py`, `stats.py`, `logger.py`, `broker.py`, `momentum/momentum_bot.py`, `momentum/live_trader.py` and `tests/test_policy.py`. Steps A to F are on `main`. Step G (`broker.py`, `live_trader.py`) is only on the branch until its pull request is merged.

**What I checked.** The 21 policy tests pass. Every file follows the `CLAUDE.md` style rules (no classes, list comprehensions, `lambda`, `map` or `filter`). The live trader was tested here against a fake Alpaca, and on the PC on 9 Dec against the real Alpaca paper account, where it printed the plan and stopped because the market was closed.

**What I could not check.** No order has been sent to Alpaca yet, so the format of Alpaca's order reply is unchecked. The price files and keys live only on the PC, so every number in section 5 is made up.

**No line numbers.** They go out of date within days. Search for `def function_name` instead.

---

## 1. What the project does

The project is a pretend share-trading program. No real money is used anywhere.

Once a month the bot looks at 24 big American companies, works out how much each share price rose from **6 months ago to 1 month ago**, ranks them, and picks the top 5.

It does two jobs:

- **`momentum_bot.py` (the backtest).** Prints this month's ranking and picks, then replays history with $10,500 of pretend money: once on 2014 to 2020 (the years the setting was chosen on) and once on 2021 onwards (kept hidden until then). Each is compared with buying all 24 equally and waiting, and with the S&P 500. Every trade costs 0.1%.
- **`live_trader.py` (step G).** Compares the top 5 with what the Alpaca **paper** account holds, prints a plan, and, only if the market is open and you type `YES`, sends the sells and then the buys.

**Decisions already made (see `STATUS.md`):** a 6-month score (step E), top 5, and no exit rules (step D). Step H is skipped.

There is also an older, finished bot in `crossover/`. It is not covered here.

---

## 2. How to run it

Run everything from the **main folder** (`trading-bot`, the one that contains `prices.py`).

**One-time setup**

```
pip install -r requirements.txt
```

Then make a file called `.env` in the main folder with three lines:

```
ALPHA_VANTAGE_KEY=...
ALPACA_KEY=...
ALPACA_SECRET=...
```

`ALPACA_KEY` is the paper account's **Key ID**; `ALPACA_SECRET` is its **Secret Key**. No spaces round `=`, no quote marks. Never commit `.env` and never paste the keys into a chat. To check Python can see them without showing them:

```
python -c "from dotenv import dotenv_values; print(list(dotenv_values('.env').keys()))"
```

**The backtest**

```
python momentum/momentum_bot.py
```

It prints, in order:

1. One line per company: `Using saved prices from ...` or `Downloading ...`.
2. This month's ranking (all 24, best first, `BUY` next to the top 5) and the picks with $10,500.
3. **The honest test:** a results table and scorecard for 2014 to 2020, then the same for 2021 onwards. Each has three columns: "6m, top 5", "Equal-weight 24" and "S&P 500".

**The live trader**

```
python momentum/live_trader.py
```

Once a month, on a weekday between **14:30 and 21:00 UK time** (when the US market is open). It prints the plan, asks for `YES`, sends the orders and writes them to `momentum/live_log.csv`. Outside market hours it prints the plan and stops.

**What gets saved**

- `prices_TICKER_monthly.json`, `prices_TICKER_weekly.json` and the SPY files in the main folder.
- `momentum/momentum_chart.png` (the hidden years: the strategy against equal-weight).
- `momentum/bot_log.txt` (only if something went wrong).
- `momentum/live_log.csv` (every order sent).

All of these are in `.gitignore`, so they never go to GitHub.

**Downloads.** The free Alpha Vantage key allows 25 downloads a day, with a 15-second wait after each. Monthly files are downloaded again the first time the bot runs in a new month: 24 companies plus SPY is **25**, the whole day's allowance. Weekly files are only used by the step D experiment, which no longer runs.

**The tests**

```
python tests/test_policy.py
```

Prints PASS or FAIL for 21 tests of `policy.py`, then "21 of 21 tests passed." The exit code is 1 if any fail.

---

## 3. File by file

### `prices.py`: gets the prices

The only file that talks to Alpha Vantage and the only file that reads its key.

| Function | What goes in | What comes out |
|---|---|---|
| `get_prices(ticker, interval)` | A ticker like `"AAPL"` and `"weekly"` or `"monthly"` | Two lists, oldest first: dates (text) and prices (numbers). Uses the saved file if it is fresh; otherwise downloads, saves and waits 15 seconds. Stops with a plain message (exit code 1) on a timeout, a lost connection, an error code or an unexpected reply. |
| `print_download_failure(ticker, reason)` | A ticker and a reason | Nothing. Logs the error. Never shows the web address, because it contains the key. |
| `keep_prices_from(dates, prices, start_date)` | The two lists and a date | The lists with everything before that date removed. |
| `keep_prices_until(dates, prices, end_date)` | The two lists and a date | The lists with everything after that date removed. |
| `remove_unfinished_month(dates, prices)` | The two lists | The lists without the last entry if it is the month we are in now. |

### `policy.py`: the safety rules

Decides **how many** shares may be bought. Knows nothing about momentum or Alpaca.

| Function | What comes out |
|---|---|
| `shares_allowed(price, cash, portfolio_value, positions_held)` | A whole number of shares: the smaller of the 20% limit and the cash above the 10% reserve. 0 if 5 shares are already held. |
| `stop_loss_hit(buy_price, current_price)` | `True` if 15% or more below the buy price. Crossover bot only. |
| `take_profit_hit`, `trailing_stop_hit`, `exit_reason` | The ceiling and floor. Only used by the step D experiment, which rejected them. |

### `stats.py`: the scorecard maths

| Function | What comes out |
|---|---|
| `average(values)` | The mean. |
| `standard_deviation(values)` | How spread out the numbers are. |
| `sharpe_ratio(monthly_returns)` | Return per unit of risk, scaled to a year. 0 if the returns never change. |
| `max_drawdown(values)` | The biggest fall from a high to a later low, as a fraction. |
| `monthly_returns(values)` | Each month's change as a fraction. One shorter than the input. |
| `annual_return(values)` | The steady yearly growth that turns the first value into the last. |

### `logger.py`: the record of errors

`log(message)` prints the message and adds it, with the date and time, to the end of `momentum/bot_log.txt`.

### `broker.py`: talks to Alpaca (step G)

The only file that talks to the broker and the only file that reads the Alpaca keys.

**Safety.** `BASE_URL` is `https://paper-api.alpaca.markets/v2`. The moment another file imports `broker.py`, it checks the address contains `paper`; if not, it stops before anything can be sent. Orders are never retried, because sending the same order twice would buy twice.

| Function | What comes out |
|---|---|
| `send_request(method, path, body)` | Alpaca's reply as lists and dictionaries. Reads `ALPACA_KEY` and `ALPACA_SECRET` from `.env` and sends them as two headers. Stops with a plain message (exit code 1) if the keys are missing, on a timeout or lost connection, on any reply that isn't code 200, or if the reply isn't readable. Hints for 401/403 (wrong key) and 429 (too many requests). |
| `get_cash()` | Two numbers: free cash and total value (cash plus shares). |
| `get_holdings()` | A dictionary: ticker → `[quantity, average buy price, current price]`. |
| `is_tradable(ticker)` | `True` if Alpaca will trade that share. |
| `is_market_open()` | `True` if the US market is open now. |
| `place_market_order(ticker, side, quantity)` | Sends one market order (`"buy"` or `"sell"`, whole shares, good for the day) and returns Alpaca's reply. |

### `momentum/momentum_bot.py`: the strategy and the backtests

**Settings at the top:** `LOOKBACK_MONTHS = 6`, `SKIP_MONTHS = 1`, `TOP_N = 5`, `STARTING_CASH = 10500`, `TRADE_COST_PERCENT = 0.1`, `EXPERIMENT_END_DATE = "2020-12-31"`, `HIDDEN_START_DATE = "2021-01-01"`.

**Used every run**

| Function | What it does |
|---|---|
| `load_all_prices()` | Monthly prices for all 24 from 2013, without the unfinished month. Stops if the dates don't all match. |
| `print_date_mismatch(...)` | Shows which company's prices don't line up, and which file to delete. |
| `calculate_momentum(prices, month, lookback_months)` | The score: `prices[month - 1] / prices[month - lookback_months] - 1`. |
| `rank_shares(all_prices, month, lookback_months)` | A list of `[score, ticker]`, best first. |
| `top_tickers(all_prices, month, lookback_months, top_count)` | The best `top_count` tickers. **Also used by the live trader.** |
| `choose_portfolio(all_prices, dates, cash)` | This month's top 5 with the number of shares of each. |
| `print_ranking(all_prices, dates)` | Prints the ranking table. |
| `find_first_backtest_month(dates, lookback_months, start_date)` | The first position on or after `start_date`. Stops if there isn't enough history before it. |
| `find_last_backtest_month(dates, end_date)` | The last position on or before `end_date`. |
| `trade_cost(trade_value)` | 0.1% of the trade. |
| `portfolio_worth(cash, holdings, all_prices, month)` | Cash plus the value of every share held. |
| `run_backtest(all_prices, dates, lookback_months, top_count, start_date, end_date)` | Replays the strategy month by month. Returns the dates, the value each month, the number of trades and the costs. |
| `run_benchmark(all_prices, dates, start_date, end_date)` | Buys an equal amount of all 24 on the first date and never trades again. |
| `load_market_values(value_dates, interval)` | SPY's price on each date. |
| `print_result_line`, `print_scorecard`, `print_scorecard_row` | The results table and the scorecard. |
| `draw_chart(value_dates, strategy_values, benchmark_values)` | Saves the chart. |
| `run_one_period(all_prices, dates, start_date, end_date)` | Runs the chosen setting and both benchmarks over one period and prints them. |
| `run_hidden_test(all_prices, dates)` | Step E part 2: `run_one_period` on 2014 to 2020, then on 2021 onwards, then the chart. |
| `main()` | Ranking, picks, then `run_hidden_test`. |

**Kept as the record, no longer run:** `run_experiments` (step E part 1: 6 vs 12 months), `run_exit_experiment`, `run_weekly_backtest`, `load_all_weekly_prices`, `calculate_weekly_momentum`, `top_weekly_tickers` and `month_end_values` (step D).

The last lines are `if __name__ == "__main__": main()`. Running the file directly runs `main()`. When `live_trader.py` imports it to borrow `top_tickers`, nothing runs.

### `momentum/live_trader.py`: the monthly rebalance (step G)

| Function | What it does |
|---|---|
| `already_rebalanced_this_month()` | `True` if `live_log.csv` already has an order dated this calendar month. |
| `write_log_row(ticker, side, quantity, reply_text)` | Adds one row (date, time, ticker, side, quantity, Alpaca's reply) to `live_log.csv`, writing the heading first if the file is new. |
| `send_order(ticker, side, quantity)` | Calls `place_market_order`, logs it, prints "sent". |
| `main()` | The whole rebalance, in 8 steps (section 4). |

Settings: `LIVE_LOG_FILE = "momentum/live_log.csv"`, `SECONDS_TO_WAIT_AFTER_SELLS = 10`. From `policy.py` it also uses `MAX_TRADES_PER_RUN = 10`.

### `tests/test_policy.py`

21 small tests, each feeding made-up numbers into one `policy.py` function and checking the answer with `assert`. `run_test` catches a failed `assert` so one failure doesn't stop the rest.

---

## 4. How the data flows

### The backtest

```
momentum_bot.py: main
 ├─ load_all_prices
 │    ├─ get_prices(ticker, "monthly")   (prices.py)  × 24
 │    ├─ remove_unfinished_month         (prices.py)  × 24
 │    └─ keep_prices_from                (prices.py)  × 24
 ├─ print_ranking ─ rank_shares ─ calculate_momentum × 24
 ├─ choose_portfolio ─ rank_shares, shares_allowed (policy.py) × 5
 └─ run_hidden_test
      ├─ run_one_period (2014 to 2020)
      │    ├─ run_backtest
      │    │    └─ each month: top_tickers, sell drop-outs, buy new entries (shares_allowed, trade_cost)
      │    ├─ run_benchmark
      │    ├─ load_market_values ─ get_prices("SPY")
      │    └─ print_scorecard                (stats.py)
      ├─ run_one_period (2021 onwards)       same as above
      └─ draw_chart
```

### The live trader

```
live_trader.py: main
 1. already_rebalanced_this_month?  yes → stop, nothing sent
 2. load_all_prices, top_tickers           (momentum_bot.py)   the top 5 on the last finished month
    is_tradable × 5, get_holdings, get_cash (broker.py)        reading only
 3. plan: sell anything of ours not in the top 5;
          buy each new top-5 share, sized by shares_allowed at last month's close
          (shares not among our 24 are listed and left alone)
 4. print the plan; nothing to do → stop; more than 10 orders → stop
 5. is_market_open?  no → stop, nothing sent
 6. ask for YES      anything else → stop, nothing sent
 7. send the sells → wait 10 seconds → get_cash again
 8. send the buys, never more shares than planned, fewer if cash is short
    every order → write_log_row → live_log.csv
```

Any error in either program goes through `log` (logger.py) and stops it with exit code 1.

---

## 5. Worked examples

**All numbers here are made up**, except where it says "from the PC".

### The score

Ranking on position 20 in the monthly list, with the 6-month lookback. `calculate_momentum` reads `prices[19] / prices[14] - 1`.

| Position | NVDA | KO |
|---|---|---|
| 14 (6 months back) | 80 | 50 |
| 19 (1 month back) | 120 | 52 |
| 20 (this month) | 125 | 30 |

- NVDA: 120 ÷ 80 − 1 = **0.5** (+50%).
- KO: 52 ÷ 50 − 1 = **0.04** (+4%).

The price at position 20 is **not** in the score. That is the "skip the most recent month" rule, and it is why the backtest can't see the future: the score uses only earlier months, and the trade happens at this month's price.

### How many shares

With $10,500, `shares_allowed` has two limits:

- **20% limit:** 20% of 10,500 = **$2,100** per share.
- **Cash limit:** cash minus the 10% reserve of **$1,050**.

| Pick | Price | 20% limit (2,100 // price) | Cash limit ((cash − 1,050) // price) | Shares | Spent | Cash left |
|---|---|---|---|---|---|---|
| NVDA | 180 | 11 | 52 | **11** | 1,980 | 8,520 |
| CAT | 380 | 5 | 19 | **5** | 1,900 | 6,620 |
| JPM | 250 | 8 | 22 | **8** | 2,000 | 4,620 |
| WMT | 95 | 22 | 37 | **22** | 2,090 | 2,530 |
| KO | 70 | 30 | 21 | **21** | 1,470 | 1,060 |

For the first four, the 20% limit decides. For KO, the **cash reserve** decides. `//` means divide and throw away the remainder, so the answer is always whole shares.

**The fifth pick always gets less.** Four picks at about 20% each use about 80%, and 10% must stay as cash, so only about 10% is left for the fifth. On the PC on 9 Dec (from the PC, $100,000 paper account), CVX, XOM, JNJ and KO each got about $19,900 and PFE got $10,464. The backtest sizes trades the same way, so live and backtest match.

### One backtest month

In `run_backtest`, each month:

1. Find the top 5 using earlier months' prices only.
2. Sell anything held that isn't in the top 5, at this month's price, paying 0.1%.
3. Buy each top-5 share not already held, best first, using `shares_allowed` and paying 0.1%.
4. Record what everything is worth.

Shares that stay in the top 5 are kept, not topped up or trimmed. So a share that has grown can end up more than 20% of the portfolio. The 20% limit is only checked when buying. The live trader works the same way.

### One live month

Say the account holds CVX, XOM, JNJ, KO and PFE, and next month's top 5 is CVX, XOM, JNJ, KO and **NVDA**.

1. Plan: **SELL** all the PFE shares; **BUY** NVDA, sized by `shares_allowed` with the cash PFE will free up.
2. You type `YES`.
3. The PFE sell is sent. The bot waits 10 seconds and asks Alpaca for the cash again.
4. The NVDA buy is sent: never more shares than the plan said, fewer if the cash came in lower.
5. Two rows are added to `live_log.csv`. A second run that month is refused.

---

## 6. The trade policy

All settings are at the top of `policy.py`.

| Setting | Value | What it does | Used? |
|---|---|---|---|
| `MAX_POSITION_PERCENT` | 20 | No share may cost more than 20% of everything, when bought. | **Yes**, backtest and live |
| `CASH_RESERVE_PERCENT` | 10 | A buy may never take cash below 10% of everything. | **Yes**, backtest and live |
| `MAX_POSITIONS` | 5 | 0 shares if 5 are already held. | **Yes**, backtest and live |
| `MAX_TRADES_PER_RUN` | 10 | One live run never sends more than 10 orders. | **Yes**, live only |
| `STOP_LOSS_PERCENT` | 15 | Fixed floor below the buy price. | **No**, crossover bot only |
| `TAKE_PROFIT_PERCENT` | 50 | The ceiling. | **No.** Rejected in step D |
| `TRAILING_STOP_PERCENT` | 15 | The moving floor. | **No.** Rejected in step D |

---

## 7. Built vs not built

| SPEC.md step | Status | Notes |
|---|---|---|
| Prices, policy, ranking, this month's picks | **Done** | |
| A. Backtest | **Done** | 0.1% costs, equal-weight benchmark, chart. |
| B. Scorecard | **Done** | `stats.py`, with an S&P 500 column. |
| C. Policy tests | **Done** | 21 tests, all pass. |
| D. Exit rules | **Done, rejected** | No exits: Sharpe 1.45; floor only 1.47; floor + ceiling 1.42. Not better by the 0.1 margin. |
| E. Honest test | **Done** | 6 months chosen (Sharpe 1.45 vs 1.24 on 2014–2020). Hidden years: Sharpe 0.84, max drawdown 20.9%. |
| F. Safe to run on its own | **Done** | Timeouts, plain messages, exit code 1, `logger.py`. |
| G. Live on Alpaca paper | **Built, first YES run to do** | Connected and printed the plan on 9 Dec. On the branch, not yet merged. |
| H. Daily exit check | **Skipped** | Step D showed the exits didn't help. |

---

## 8. Problems

Most important first.

### 1. A run that stops halfway blocks the rest of the month

If an order fails partway through (say the second buy gets an error), the bot stops at once. The orders already sent are in `live_log.csv`, so running it again is refused for the rest of the month, even though some buys never went. That is the safe way round (it can't double-buy), but the fix is by hand: check the Alpaca dashboard, then either buy the missing share on the website or rename `live_log.csv` and run again. Worth knowing before the first real run.

### 2. "Sent" doesn't mean "bought"

The bot logs Alpaca's reply, which says the order was **accepted**, not that it **filled**. Market orders on big shares during market hours almost always fill within seconds, but the bot never checks. After each run, check the positions on the Alpaca dashboard.

### 3. Buys are sized on last month's closing price

The plan uses `all_prices[ticker][month]`, the price at the end of last month, which can be weeks old. If a share has risen 10% since, the buy costs about 10% more than planned, so a position can start slightly over 20% and cash slightly under the 10% reserve. On a paper account this is harmless. The fix would be to use the `current_price` Alpaca gives, but only for shares already held, so it needs another broker call. Leave it for now.

### 4. The hidden years did worse, and that's the real result

From 2021 the strategy's Sharpe was 0.84, below equal-weight 24 (1.07) and the S&P 500 (0.95). Don't change any setting because of it: that would turn the hidden years into more tuning. Say it plainly in any write-up.

### 5. Small differences between experiments are probably luck

Step E compared 84 months. A Sharpe difference of 0.1 over 7 years is well within luck. The rules in `STATUS.md` handled this by keeping the simpler option when results were close (that is why step D kept no exits).

### 6. Dead code in `momentum_bot.py`

About 220 of its 659 lines are the step D and E experiments, which no longer run. They are kept on purpose as the record of how the decisions were made. If you ever tidy them, delete them in one change and check `python momentum/momentum_bot.py` gives the same numbers.

### 7. Small things

- **Long lines:** 8 lines in `momentum_bot.py` are over 120 characters. Not against a rule; leave them unless you can run the bot to check.
- **Confusing names:** `find_first_backtest_month` and `find_last_backtest_month` were also used for weeks in step D.
- **`SPEC.md` layout:** lists `REVIEW.md`, which doesn't exist, and doesn't list this report. Both harmless.

### 8. The `CLAUDE.md` rules

- **Style:** no classes, list comprehensions, `lambda`, `map` or `filter`, no extra libraries. I searched every file: all clear.
- **One-sentence comments:** every function has one.
- **Security:** keys only in `.env`, read with `os.getenv`, never printed. `broker.py` refuses any address without `paper`. Nothing is sent without the plan printed and `YES` typed.

### 9. Python a GCSE student may not have met

None of these are wrong. They are the lines most likely to need explaining.

| What it looks like | What it means |
|---|---|
| `sys.path.append(".")` | Adds the current folder to the places Python looks for files to import. |
| `dates, prices = get_prices(...)` | A function handing back two things at once. |
| `ranking.sort(reverse=True)` on `[score, ticker]` lists | Sorts by score, biggest first. |
| `"2026-11-28"[:7]` | The first 7 characters: `"2026-11"`. |
| `try:` / `except requests.exceptions.Timeout:` | Try something; if that error happens, run the `except` part instead of crashing. |
| `sys.exit(1)` | Stop now and tell the computer it failed (0 means it worked). |
| `with open(LOG_FILE, "a") as file:` | `"a"` adds to the end of the file. `"w"` would wipe it. |
| `if __name__ == "__main__":` | "Only if this file was run directly, not imported by another file." |
| `headers = {"APCA-API-KEY-ID": key, ...}` | Extra labelled information sent with a web request. Alpaca reads the key from here. |
| `response.json()` | Turns Alpaca's text reply into Python lists and dictionaries. |
| `csv.DictReader(file)` | Reads a spreadsheet-style file row by row, so `row["date"]` gives that row's date. |
| `input("Type YES ...")` | Waits for you to type something and press Enter. |
| `time.sleep(10)` | Pause for 10 seconds. |
| `format(total_value, ",.2f")` | Writes 12345.678 as `12,345.68`. |

---

## 9. Three questions to test your understanding

Try to answer from the code before you open the answers.

**Question 1.** `calculate_momentum(prices, 30, 6)` is called. Which two positions does it read? Why is position 30 not one of them, and what is the price at position 30 used for in the backtest?

**Question 2.** The paper account has $100,000 and holds nothing. The top 5 all cost about $100 a share. Roughly how much goes into each, and why does the fifth get less?

**Question 3.** You run `live_trader.py` at 10:00 UK time on a Tuesday and type `YES`. What happens? Then you run it again at 15:00 the same day, type `YES`, and it works. You run it a third time at 16:00. What happens, and why?

<details>
<summary>Answers (click to open)</summary>

**Answer 1.** It reads positions 29 and 24: `prices[30 - 1] / prices[30 - 6] - 1`. Position 30 is left out on purpose: the most recent month is skipped, and it keeps the backtest fair, because the score must only use earlier months. The price at position 30 is the price the backtest buys and sells at that month.

**Answer 2.** The 20% limit is $20,000, so each of the first four gets about $20,000 (200 shares). That uses $80,000. The reserve is $10,000 (10%), so only $10,000 is above it: the fifth gets about $10,000 (100 shares). The cash reserve decides the fifth.

**Answer 3.** At 10:00 the US market is closed, so it prints the plan and stops **before** asking for `YES`: you never get to type it, and nothing is sent. At 16:00 it refuses straight away, because `live_log.csv` already has orders from this month. That stops the bot buying everything twice.

</details>
