# Code report: the momentum bot

_Updated 9 Dec 2026 (first written 3 Dec). No code was changed to write this._

**What this report is based on.** I read `CLAUDE.md`, `SPEC.md`, `STATUS.md` and every Python file on `main`: `prices.py`, `policy.py`, `stats.py`, `logger.py`, `momentum/momentum_bot.py` and `tests/test_policy.py`. Steps A, B, C, D, E (part 1) and F are all in this version.

**What I could not check.** The saved price files and the API key live only on the PC, so I could not run the bot on real prices. Where I tested something, I used made-up prices. Every number in section 5 is made up, but the sums were checked with the real `shares_allowed` and `exit_reason` functions.

**No line numbers.** The first version of this report used line numbers, and they went out of date within days. This one names functions instead: search for `def function_name` to find them.

---

## 1. What the project does

The project is a pretend share-trading program. No real money is used anywhere. The momentum bot looks at 24 big American companies once a month, works out how much each share price went up over roughly the past year, ranks them, and picks the top 5. It prints this month's ranking and picks.

It then replays history with $10,500 of pretend money, to see how the idea would have done:

- **Step E (the honest test):** a 6-month score against a 12-month score, on 2014 to 2020 only. 2021 onwards is kept hidden until one has been chosen.
- **Step D (the exit rules):** the same idea on weekly prices, run three ways: no exits, a trailing floor, and a floor plus a ceiling. Also 2014 to 2020 only.

Each result is compared with buying all 24 equally and waiting, and with the S&P 500. Every trade costs 0.1%. Nothing is sent to a real or practice broker yet.

There is also an older, finished bot in `crossover/`. It is not covered here.

---

## 2. How to run it

Run everything from the **main folder** (`trading-bot`, the one that contains `prices.py`). Do not `cd` into `momentum` first, or Python cannot find `prices.py`.

**One-time setup**

```
pip install -r requirements.txt
```

Then make a file called `.env` with the line `ALPHA_VANTAGE_KEY=yourkey`. Never commit it and never paste the key into a chat.

**The momentum bot**

```
python momentum/momentum_bot.py
```

What it prints, in order:

1. One line per company: `Using saved prices from ...` or `Downloading ...`.
2. This month's ranking (all 24, best first, `BUY` next to the top 5) and this month's picks with the number of shares.
3. **Step E:** final value, trades and costs for "6m, top 5", "12m, top 5" and equal-weight 24, then a scorecard with an S&P 500 column. All 2014 to 2020.
4. **Step D:** the same table for "no exits", "floor only" and "floor + ceiling", a table of how many sales each exit rule caused, and a scorecard.

The full 2014-to-now backtest is not printed any more. It comes back in step E part 2.

**What it saves**

- `prices_TICKER_monthly.json` and `prices_TICKER_weekly.json` (plus SPY) in the main folder.
- `momentum/momentum_chart.png` (the 12-month strategy against equal-weight).
- `momentum/bot_log.txt` (only if something went wrong).

All of these are in `.gitignore`, so they never go to GitHub.

**Downloads and time.** The free key allows 25 downloads a day. Each download is followed by a 15-second wait.

- Monthly files are downloaded again the first time the bot runs in a new month: 24 companies plus SPY is **25**, the whole day's allowance.
- Weekly files are downloaded once and then always reused: 24 plus SPY weekly if it isn't saved yet.
- So the first run with step D needs up to 25 weekly downloads **on top of** any monthly ones. If the monthly files are already from this month, it fits in one day. If not, it takes two days. Either way, run it again the next day and it carries on where it stopped.

**The tests**

```
python tests/test_policy.py
```

Prints PASS or FAIL for 21 tests of `policy.py` and "21 of 21 tests passed." The exit code is 1 if any fail.

---

## 3. File by file

### `prices.py`: gets the prices

The only file that talks to Alpha Vantage and the only file that reads the API key.

| Function | What goes in | What comes out |
|---|---|---|
| `get_prices(ticker, interval)` | A ticker like `"AAPL"` and `"weekly"` or `"monthly"` | Two lists, oldest first: dates (text) and prices (numbers). Uses the saved file if it is fresh; otherwise downloads, saves and waits 15 seconds. Stops with a plain message (and exit code 1) on a timeout, a lost connection, an error code or an unexpected reply. |
| `print_download_failure(ticker, reason)` | A ticker and a reason | Nothing. Logs the error and says saved prices are kept. Never shows the web address, because it contains the API key. |
| `keep_prices_from(dates, prices, start_date)` | The two lists and a date | The lists with everything before that date removed. |
| `keep_prices_until(dates, prices, end_date)` | The two lists and a date | The lists with everything after that date removed. |
| `remove_unfinished_month(dates, prices)` | The two lists | The lists without the last entry if it is the month we are in now. |

### `policy.py`: the safety rules

Decides **how many** shares may be bought and **when** a share must be sold. Knows nothing about momentum.

| Function | What comes out |
|---|---|
| `shares_allowed(price, cash, portfolio_value, positions_held)` | A whole number of shares. The smaller of: the 20% limit, and the cash above the 10% reserve. 0 if 5 shares are already held. |
| `stop_loss_hit(buy_price, current_price)` | `True` if 15% or more below the buy price. Crossover bot only. |
| `take_profit_hit(buy_price, current_price)` | `True` if 50% or more above the buy price (the ceiling). |
| `trailing_stop_hit(highest_price, current_price)` | `True` if 15% or more below the highest price since buying (the floor). |
| `exit_reason(buy_price, highest_price, current_price)` | `"TAKE PROFIT"`, `"TRAILING STOP"` or `None` (keep it). Take-profit is checked first. |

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

### `momentum/momentum_bot.py`: the strategy and the backtests

**Loading prices**

| Function | What it does |
|---|---|
| `load_all_prices()` | Monthly prices for all 24 from 2013, without the unfinished month. Stops if the dates don't all match. |
| `load_all_weekly_prices()` | Weekly prices for all 24 from 2013 to the end of 2020. Same date check. |
| `print_date_mismatch(all_dates, shared_dates, interval)` | Prints each company's number of prices and last date, with an arrow and the file to delete next to the ones that don't match. |
| `load_market_values(value_dates, interval)` | SPY's price on each of the given dates. |

**Scoring and choosing**

| Function | What it does |
|---|---|
| `calculate_momentum(prices, month, lookback_months)` | The score: `prices[month - 1] / prices[month - lookback_months] - 1`. |
| `rank_shares(all_prices, month, lookback_months)` | A list of `[score, ticker]`, best first. |
| `top_tickers(all_prices, month, lookback_months, top_count)` | The best `top_count` tickers. |
| `choose_portfolio(all_prices, dates, cash)` | This month's top 5 with the number of shares of each. |
| `print_ranking(all_prices, dates)` | Prints the ranking table. |
| `calculate_weekly_momentum(prices, week)` | The weekly score: from 52 weeks back to 4 weeks back. |
| `top_weekly_tickers(all_prices, week)` | The best 5 on the weekly score. |

**Backtesting**

| Function | What it does |
|---|---|
| `find_first_backtest_month(dates, lookback_months)` | The first position on or after 1 Jan 2014. Stops if there isn't enough history before it for a score. |
| `find_last_backtest_month(dates, end_date)` | The last position on or before `end_date`. |
| `trade_cost(trade_value)` | 0.1% of the trade. |
| `portfolio_worth(cash, holdings, all_prices, month)` | Cash plus the value of every share held. |
| `run_backtest(all_prices, dates, lookback_months, top_count, end_date)` | Replays the strategy month by month. Returns the dates, the value each month, the number of trades and the costs. |
| `run_benchmark(all_prices, dates, end_date)` | Buys an equal amount of all 24 on the first date and never trades again. |
| `run_weekly_backtest(all_prices, dates, exit_rule)` | The weekly replay with one of the three exit rules. Also returns how many sales each rule caused. |
| `month_end_values(value_dates, values)` | Keeps the last week of each month, so weekly results fit the monthly scorecard. |

**Printing and running**

| Function | What it does |
|---|---|
| `print_result_line`, `print_scorecard`, `print_scorecard_row` | The results table and the scorecard. |
| `draw_chart(value_dates, strategy_values, benchmark_values)` | Saves the chart. |
| `run_experiments(all_prices, dates)` | Step E: 6 and 12 months, top 5, on 2014 to 2020. |
| `run_exit_experiment()` | Step D: the three exit rules on weekly prices, 2014 to 2020. |
| `main()` | Runs everything in order. |

### `tests/test_policy.py`

21 small tests, each feeding made-up numbers into one `policy.py` function and checking the answer with `assert`. `run_test` catches a failed `assert` so one failure doesn't stop the rest.

---

## 4. How the data flows

The last line of `momentum_bot.py`, `main()`, starts everything.

```
main
 ├─ load_all_prices
 │    ├─ get_prices(ticker, "monthly")   (prices.py)  × 24
 │    ├─ remove_unfinished_month         (prices.py)  × 24
 │    └─ keep_prices_from                (prices.py)  × 24
 ├─ print_ranking
 │    └─ rank_shares ─ calculate_momentum × 24
 ├─ choose_portfolio
 │    ├─ rank_shares ─ calculate_momentum × 24
 │    └─ shares_allowed                  (policy.py)  × 5
 ├─ run_experiments                                   (step E)
 │    ├─ run_backtest × 2   (6 and 12 months)
 │    │    └─ each month: top_tickers, sell drop-outs, buy new entries (shares_allowed, trade_cost)
 │    ├─ run_benchmark
 │    ├─ load_market_values(…, "monthly") ─ get_prices("SPY")
 │    ├─ print_scorecard                 (stats.py)
 │    └─ draw_chart
 └─ run_exit_experiment                               (step D)
      ├─ load_all_weekly_prices ─ get_prices(ticker, "weekly") × 24, keep_prices_from, keep_prices_until
      ├─ run_weekly_backtest × 3   (no exits, floor only, floor + ceiling)
      │    ├─ every 4 weeks: top_weekly_tickers, sell drop-outs, buy new entries
      │    └─ every week: trailing_stop_hit or exit_reason (policy.py)
      ├─ run_benchmark
      ├─ month_end_values
      ├─ load_market_values(…, "weekly")
      └─ print_scorecard                 (stats.py)
```

Any error goes through `log` (logger.py) and stops the program with exit code 1.

---

## 5. Worked examples

**All numbers here are made up.**

### The score

Say we are ranking on position 20 in the monthly list, with the 12-month lookback. `calculate_momentum` reads `prices[19] / prices[8] - 1`.

| Position | NVDA | KO |
|---|---|---|
| 8 (12 months back) | 80 | 50 |
| 19 (1 month back) | 120 | 52 |
| 20 (this month) | 125 | 30 |

- NVDA: 120 ÷ 80 − 1 = **0.5** (+50%).
- KO: 52 ÷ 50 − 1 = **0.04** (+4%).

The price at position 20 is **not** in the score. That is the "skip the most recent month" rule, and it is also why the backtest cannot see the future: the score only uses earlier months, and the trade happens at this month's price.

With the 6-month lookback, it would read `prices[19] / prices[14] - 1` instead.

### How many shares

With $10,500, `shares_allowed` has two limits:

- **20% limit:** 20% of 10,500 = **$2,100** per share.
- **Cash limit:** cash minus the 10% reserve. The reserve is **$1,050**.

| Pick | Price | 20% limit (2,100 // price) | Cash limit ((cash − 1,050) // price) | Shares | Spent | Cash left |
|---|---|---|---|---|---|---|
| NVDA | 180 | 11 | 52 | **11** | 1,980 | 8,520 |
| CAT | 380 | 5 | 19 | **5** | 1,900 | 6,620 |
| JPM | 250 | 8 | 22 | **8** | 2,000 | 4,620 |
| WMT | 95 | 22 | 37 | **22** | 2,090 | 2,530 |
| KO | 70 | 30 | 21 | **21** | 1,470 | 1,060 |

For the first four, the 20% limit decides. For KO, the **cash reserve** decides: only $1,480 is above the reserve. About $9,440 ends up in shares and $1,060 (10%) stays as cash. `//` means divide and throw away the remainder, so the answer is always whole shares.

(The old report used $1,000, where any share over $200 got 0 shares. Raising the cash to $10,500 fixed that.)

### One backtest month

In `run_backtest`, each month:

1. Find the top 5 using earlier months' prices only.
2. Sell anything held that isn't in the top 5, at this month's price, paying 0.1%.
3. Buy each top-5 share not already held, best first, using `shares_allowed` and paying 0.1%.
4. Record what everything is worth.

Shares that stay in the top 5 are kept, not topped up. So a share that has grown can end up more than 20% of the portfolio. The 20% limit is checked only when buying.

### One exit check (step D)

Bought at $100. The highest price since then was $140. This week it is $118.

- Floor: 15% below 140 is 119. 118 is below it, so `trailing_stop_hit` is `True`.
- Ceiling: 50% above 100 is 150. Not reached.
- `exit_reason(100, 140, 118)` returns `"TRAILING STOP"` (checked with the real function).

The whole holding is sold at $118 minus 0.1%. The money stays as cash until the next 4-weekly rebalance, so after an exit some money can sit idle for up to 3 weeks.

---

## 6. The trade policy

All settings are at the top of `policy.py`.

| Setting | Value | What it does | Used by the momentum bot? |
|---|---|---|---|
| `MAX_POSITION_PERCENT` | 20 | No share may cost more than 20% of everything, when bought. | **Yes** |
| `CASH_RESERVE_PERCENT` | 10 | A buy may never take cash below 10% of everything. | **Yes** |
| `MAX_POSITIONS` | 5 | 0 shares if 5 are already held. | **Yes** (can only matter in the backtests) |
| `STOP_LOSS_PERCENT` | 15 | Fixed floor below the buy price. | **No**, crossover bot only |
| `TAKE_PROFIT_PERCENT` | 50 | The ceiling. | **Step D only**, in "floor + ceiling" |
| `TRAILING_STOP_PERCENT` | 15 | The moving floor. | **Step D only**, in "floor only" and "floor + ceiling" |
| `MAX_TRADES_PER_RUN` | 10 | At most 10 orders per run. | **No.** Waiting for the live trader (step G) |

Whether the exits stay depends on step D and the rule fixed in `STATUS.md` before the results were seen.

---

## 7. Built vs not built

| SPEC.md step | Status | Notes |
|---|---|---|
| Prices, policy, ranking, this month's picks | **Built** | |
| A. Backtest | **Built** | 0.1% costs, equal-weight benchmark, chart. |
| B. Scorecard | **Built** | `stats.py`, with an S&P 500 column. |
| C. Policy tests | **Built** | 21 tests, all pass. |
| F. Safe to run on its own | **Built** | Timeout, plain messages, exit code 1, `logger.py`. |
| E. The honest test, part 1 | **Built, not yet run** | 6 vs 12 months on 2014 to 2020. Needs the PC. |
| D. Exit rules | **Built, not yet run** | Needs the PC and the weekly downloads. |
| E. Part 2 | **Not built** | Run the chosen setting once on 2021 onwards. Waits for the 6 vs 12 decision. |
| G. Live on Trading 212 practice | **Not built** | No `broker.py` or `live_trader.py`. Needs John's practice account and key. |
| H. Daily exit check | **Not built** | Only if step D shows the exits help. |

---

## 8. Problems

Most important first.

### 1. Importing `momentum_bot.py` runs the whole program

The last line is a bare `main()`. Step G's `live_trader.py` will want to `import` functions like `choose_portfolio`. The moment it does, Python runs `main()`: all the downloads, both experiments and the scorecards, before the live trader starts. This must be dealt with at the start of step G. The usual fix is `if __name__ == "__main__":` before `main()`, which needs explaining but is short.

### 2. The step D run needs a lot of downloads

See section 2. If the monthly files are from an earlier month, the first run needs about 50 downloads, so it takes two days. Nothing breaks: the bot stops with a clear message, keeps what it saved, and carries on the next day. Running it in the same month as the last monthly download keeps it to one day.

### 3. Small differences between the experiments are probably luck

Step E compares 84 months (2014 to 2020). A Sharpe ratio difference of 0.1 over 7 years is well within what luck alone can produce. The rules in `STATUS.md` handle this by keeping the simpler or default option when results are close. Remember it when writing up: "A beat B by 0.1" does not prove A is better.

### 4. The file's opening comment is out of date

The comment at the top of `momentum_bot.py` still says "step 4" and describes the old full-period backtest. It doesn't mention steps D and E. Comments only, so it is safe to fix from the iPad.

### 5. Confusing names

- `find_first_backtest_month` and `find_last_backtest_month` are also used for **weeks** in step D. They work because they only count positions in a list, and there is a comment saying so, but the names say "month".
- `run_benchmark` checks there are 12 positions of history, even for weekly prices. Harmless (it starts on the same date as the strategy), but it reads oddly.

### 6. Weekly price files never refresh

Monthly files are downloaded again each new month. Weekly files are kept forever. That is fine for step D, which stops at 2020. It would matter if weekly prices were ever used for recent dates. Step H plans to get current prices from Trading 212 instead.

### 7. Long lines

13 lines in `momentum_bot.py` are over 120 characters. That's not against a `CLAUDE.md` rule, just harder to read on a small screen. They are code, so I'd only change them where the bot can be run to check nothing changed.

### 8. Things to know about `CLAUDE.md` and `SPEC.md`

- **No classes, no list comprehensions, no `lambda`, no `map` or `filter`, no extra libraries.** I searched every file. All clear.
- **One-sentence comments.** Every function has one. (The two-sentence one above `get_prices` was fixed on 9 Dec.)
- **"Don't add files beyond the layout in `SPEC.md`".** This report, `CODE_REPORT.md`, isn't in that layout. It was asked for, but it is an exception. The layout also lists `REVIEW.md`, which doesn't exist.

### 9. Python a GCSE student may not have met

None of these are wrong. They are the lines most likely to need explaining.

| What it looks like | What it means |
|---|---|
| `sys.path.append(".")` | Adds the current folder to the places Python looks for files to import. |
| `dates, prices = get_prices(...)` | A function handing back two things at once. |
| `ranking.sort(reverse=True)` on `[score, ticker]` lists | Sorts by score, biggest first. If two scores are exactly equal, it compares the tickers. |
| `"2026-11-28"[:7]` | The first 7 characters: `"2026-11"`. |
| `(week - first_week) % REBALANCE_WEEKS == 0` | `%` is the remainder. This is true on weeks 0, 4, 8, 12... so the bot rebalances every 4 weeks. |
| `try:` / `except requests.exceptions.Timeout:` | Try something; if that particular error happens, run the `except` part instead of crashing. |
| `sys.exit(1)` | Stop now and tell the computer it failed (0 means it worked). |
| `with open(LOG_FILE, "a") as file:` | `"a"` adds to the end of the file. `"w"` would wipe it. |
| `del holdings[ticker]` | Removes that ticker from the dictionary. |
| `format(final_value, ",.2f")` | Writes 12345.678 as `12,345.68`. |
| `growth ** (12 / number_of_months)` | `**` is "to the power of". |
| `test_function()` where `test_function` was passed in | A function can be handed over like any other value; adding `()` calls it. |
| "12-1 momentum" | From 12 months back to 1 month back is a gap of **11** months. That is the normal way of doing it; the name is just confusing. |

---

## 9. Three questions to test your understanding

Try to answer from the code before you open the answers.

**Question 1.** In the step E experiment, `calculate_momentum(prices, 30, 6)` is called. Which two positions does it read? Why is position 30 not one of them, and what is the price at position 30 used for?

**Question 2.** You hold nothing and everything is worth $10,500. A share costs $90. What does `shares_allowed(90, 10500, 10500, 0)` return, and which limit decided it? Now your cash is only $1,500, but everything is still worth $10,500. What does `shares_allowed(90, 1500, 10500, 0)` return, and why?

**Question 3.** In the "floor + ceiling" version of step D, a share was bought at $100, rose to $160, and is now $150. What does `exit_reason(100, 160, 150)` return, and why? Would the "floor only" version sell it?

<details>
<summary>Answers (click to open)</summary>

**Answer 1.** It reads positions 29 and 24: `prices[30 - 1] / prices[30 - 6] - 1`. Position 30 is left out on purpose: the most recent month is skipped, and it keeps the backtest fair, because the score must only use earlier months. The price at position 30 is the price the backtest buys and sells at that month.

**Answer 2.** First case: **23 shares**. The 20% limit is $2,100, and `2100 // 90` is 23. The cash limit is $10,500 minus the $1,050 reserve = $9,450, and `9450 // 90` is 105. The smaller wins, so the 20% limit decided it. Second case: **5 shares**. The 20% limit still says 23, but only $1,500 − $1,050 = $450 is above the reserve, and `450 // 90` is 5. The cash reserve decided it.

**Answer 3.** It returns `"TAKE PROFIT"`. The ceiling is 50% above $100, which is $150, and the price is exactly on it. The floor is 15% below $160, which is $136, and $150 is above it, so the trailing stop isn't hit. "Floor only" would **keep** it, because it never looks at the ceiling. This is the whole question step D asks: does selling winners at +50% help, or does it cut them off just as momentum would carry them higher?

</details>
