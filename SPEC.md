# Trading Bot — Spec v3: Cross-Sectional Momentum (Python)

**Decision (26 Nov):** the project stays in Python. This replaces the earlier JavaScript draft of v3, keeping its best ideas — adjusted prices, the 12-1 lookback, transaction costs, a Sharpe/drawdown scorecard, an out-of-sample test, and an honest limitations list — but long-only to start, and in the same plain Python as `trading_bot.py`. Shorting is an optional final step.

Same rules as always: functions only, `for` loops and `if`s, full-word names, a comment above every function, small steps, each one working before the next.

---

## 1. The idea in three sentences

Shares that have beaten other shares over the past year tend to keep beating them for a while. So every month we rank a fixed list of companies by how much they've gone up, buy the top 5 in equal amounts, and hold for a month. Then we sell, re-rank, and do it again.

"Cross-sectional" just means comparing shares *against each other* at the same moment, rather than comparing one share against its own past (which is what the crossover bot does).

Still no real money and no broker.

---

## 2. The rules, exactly

**Universe — 24 large US companies, mixed sectors:**

`AAPL, MSFT, GOOGL, AMZN, NVDA, META, INTC, VZ, JPM, BAC, GS, JNJ, PFE, UNH, XOM, CVX, WMT, KO, PG, MCD, DIS, NKE, BA, CAT`

Several of these (INTC, VZ, PFE, BA, DIS) had a bad decade. That's deliberate — see section 6.

**Data:** monthly *adjusted* closing prices from Alpha Vantage (`TIME_SERIES_MONTHLY_ADJUSTED`). Adjusted means splits and dividends are already corrected, so the split problem from v2 disappears.

**At the end of every month:**

1. For each share, work out its **momentum score** — the change from 12 months ago to 1 month ago:
   `score = price_one_month_ago / price_twelve_months_ago - 1`
2. Sort the 24 shares by score, highest first.
3. Sell everything. Buy the **top 5**, equal money in each, whole shares only.
4. Hold for a month. Repeat.

**Why skip the most recent month?** Over very short periods shares tend to bounce back the other way. Skipping it is the standard "12-1" version from the academic papers (Jegadeesh & Titman, 1993). Good interview answer.

**Costs:** every time a share enters or leaves the portfolio, subtract 0.1% of that position's value. A share that stays in costs nothing that month.

**Benchmark:** £1,000 split equally across all 24 shares in month one and never touched. This is the number to beat.

---

## 3. Getting the data

Two limits on the free Alpha Vantage key shape this:

- **25 calls a day.** 24 companies = 24 calls, so the first download uses almost the whole day's allowance. Every call is saved to a file, so after day one it costs nothing.
- **Free daily prices only go back 100 days.** Monthly prices go back 25+ years for free, and momentum only needs monthly anyway.

So `get_prices` gets one change: it takes an `interval` — `"weekly"` for the crossover bot, `"monthly"` for this one — and picks the right API function and JSON key. It already caches to a file and skips the download if the file exists. Add a 15-second pause after each *real* download so 24 in a row doesn't trip the per-minute limit. If the API returns a message instead of prices (it does this when the limit is hit), print it and stop — the next run picks up where it left off.

**Test with one company first** before using up the day's allowance.

Key rules from v2 still apply: key lives in `.env`, never committed, never pasted into a chat.

---

## 4. Build order — five steps

### Step 0 — Shared files (small refactor first)

Move `get_prices` and `keep_prices_from` out of `trading_bot.py` into `prices.py`. Give `get_prices` the `interval` parameter. `trading_bot.py` imports them with one line. Check the crossover bot still runs.

**Done when:** `python trading_bot.py` works exactly as before.

### Step 1 — Download the 24 companies

`momentum_bot.py` starts with just the settings and a loop that calls `get_prices(ticker, "monthly")` for each one and prints how many months it got.

**Done when:** 24 `prices_XXX_monthly.json` files, each going back to at least 2013.

### Step 2 — Momentum scores and ranking

- `calculate_momentum(prices, month)` — price one month ago divided by price twelve months ago, minus 1.
- `rank_shares(all_prices, month)` — builds a list of `[score, ticker]` pairs, sorts it with `.sort(reverse=True)`, returns it. (Python sorts a list of lists by the first item, so no lambdas needed.)
- Print a table for the latest month: rank, ticker, score as a percentage, and BUY for the top 5.

**Done when:** you can read off this month's 5 picks.

### Step 3 — The backtest

- `run_backtest(all_prices, dates)` — loops month by month from January 2014. Each month: sell everything, rank, split the cash equally across the top 5, buy whole shares, subtract 0.1% for every share that entered or left. Record the portfolio value in a list.
- Also track the benchmark month by month.
- Draw both lines on one chart, saved as `momentum_chart.png`.

**Done when:** two lines on a chart, strategy and benchmark.

### Step 4 — The scorecard

New file `stats.py` with four small functions, each a `for` loop:

| Function | What it means | How |
|---|---|---|
| `average(values)` | mean | add up, divide by count |
| `standard_deviation(values)` | how spread out | mean of squared differences from the average, then square root |
| `sharpe_ratio(monthly_returns)` | return per unit of risk — the number funds care about | (average × 12) ÷ (standard deviation × √12) |
| `max_drawdown(values)` | worst fall from a peak | biggest % drop from any high point to a later low |

Rough guide: Sharpe under 0.5 is weak, around 1 is good, above 2 is suspicious (probably a bug).

**Done when:** it prints a box like this:

```
                 Strategy    Hold all 24
Annual return      9.1%        12.2%
Volatility        17.8%        15.0%
Sharpe ratio       0.51        0.81
Max drawdown     -29.0%       -23.5%
```

(Made-up numbers. Yours will differ, and the strategy will probably lose. That's fine.)

### Step 5 — The honest test

- Split the history: **2014–2020** to experiment on, **2021 onwards** kept hidden.
- Try a few settings on 2014–2020 only: 6-month vs 12-month lookback, top 3 vs top 5.
- Pick ONE. Run it once on 2021 onwards and print both scorecards side by side.

**Done when:** it shows "tested on" and "never seen" results next to each other. If the second is worse, that's normal, and showing it is the point.

### Step 6 (optional) — Add shorting

Short the bottom 5 as well as buying the top 5. In a backtest a short is just a minus sign: if a shorted share falls 3%, you gain 3%. Month return becomes *average of the longs minus average of the shorts*. This makes the strategy "market-neutral" — it earns from *which* shares win, not from the market rising. Only do this once steps 1–5 are solid.

---

## 5. Files

```
trading-bot/
  .env                 <- API key. NEVER committed.
  prices.py            <- get_prices(ticker, interval), keep_prices_from
  stats.py             <- average, standard_deviation, sharpe_ratio, max_drawdown
  trading_bot.py       <- the crossover bot (v2), now importing from prices.py
  momentum_bot.py      <- this one
  prices_*.json        <- saved prices (in .gitignore; re-downloadable)
  chart.png, momentum_chart.png
```

Each file does one job. That's the "separation of concerns" idea from the mentors' call, in its simplest form.

---

## 6. Things that are wrong with it (know these)

- **Survivorship bias.** The 24 were picked because they're big *today*. Companies that collapsed aren't on the list, which makes any backtest look better than real life. Real funds use the list as it was at each date. Including a few that did badly helps, but doesn't fix it.
- **Small universe.** Real momentum funds rank hundreds or thousands of shares. With 24, one share can swing the result.
- **Monthly prices only.** We assume we trade at the month-end close. Real trades get slightly worse prices.
- **Costs are a guess.** 0.1% is plausible for a big liquid share, but real costs vary.
- **Momentum crashes.** After big market falls (2009, spring 2020) the losers rebound hard and momentum can lose a lot quickly.
- **2014–2026 was a good time to just own big US companies.** Beating buy-and-hold over this period is hard for any strategy.

Being able to list these is worth more in an interview than a good Sharpe ratio.

---

## 7. Copy-paste prompts for Claude Code

**Step 0:**
> Move `get_prices` and `keep_prices_from` out of `trading_bot.py` into a new file `prices.py`, and have `trading_bot.py` import them with `from prices import get_prices, keep_prices_from`. Give `get_prices` a second parameter `interval` which is either `"weekly"` or `"monthly"`: for weekly use `TIME_SERIES_WEEKLY_ADJUSTED` and the JSON key `"Weekly Adjusted Time Series"`; for monthly use `TIME_SERIES_MONTHLY_ADJUSTED` and `"Monthly Adjusted Time Series"`. Both use the `"5. adjusted close"` price. Name the cache file `prices_TICKER_INTERVAL.json`. After a real download (not a cache hit), `time.sleep(15)`. If the response has no price data, print whatever the API said and `exit()`. Same style rules. Check `trading_bot.py` still runs.

**Step 1:**
> Create `momentum_bot.py`. Settings at the top: `TICKERS` (the 24 from the spec), `STARTING_CASH = 1000`, `LOOKBACK_MONTHS = 12`, `SKIP_MONTHS = 1`, `TOP_N = 5`, `COST_PERCENT = 0.1`, `START_DATE = "2014-01-01"`. For now just loop through `TICKERS`, call `get_prices(ticker, "monthly")`, and print how many months each one returned. Run it for AAPL only first so I can check the monthly call works on the free key, then the full list.

**Step 2:**
> Add `calculate_momentum(prices, month)` returning `prices[month - SKIP_MONTHS] / prices[month - LOOKBACK_MONTHS] - 1`, and `rank_shares(all_prices, month)` that builds a list of `[score, ticker]` pairs, calls `.sort(reverse=True)`, and returns it. Print a table for the latest month: rank, ticker, score as a percentage, and BUY next to the top 5. Explain why sorting a list of lists works without a key function.

**Step 3:**
> Add `run_backtest(all_prices, dates)`. Loop month by month from the first month after `START_DATE` that has 12 months of history. Each month: sell all holdings at this month's price, call `rank_shares`, split the cash equally across the top 5 and buy whole shares, and subtract `COST_PERCENT` of the position value for every ticker that entered or left since last month. Append the total value to a list. Also track a benchmark: £1,000 split equally across all 24 in the first month and held. Return both lists. Draw both on one chart saved as `momentum_chart.png`. Walk me through the loop step by step.

**Step 4:**
> Create `stats.py` with `average`, `standard_deviation`, `sharpe_ratio` (average monthly return × 12, divided by standard deviation × square root of 12) and `max_drawdown`, each as a plain `for` loop with the formula explained in a comment. In `momentum_bot.py`, turn the value lists into monthly returns and print a scorecard for the strategy and the benchmark side by side.

**Step 5:**
> Let me set a `TEST_START` and `TEST_END` for the backtest. Run it for 2014-01-01 to 2020-12-31 with 6 vs 12 month lookback and top 3 vs top 5, and print all four scorecards. Then I'll pick one and we'll run it on 2021-01-01 onwards once.

---

## 8. For the CV

> **Cross-Sectional Momentum Backtester** — Python
> Built a backtesting engine for a 12-1 momentum strategy across 24 US equities, with transaction costs, Sharpe ratio and drawdown analysis, and out-of-sample validation against an equal-weight benchmark. Fetches adjusted price data via a REST API with local caching and environment-variable credential handling.

Interview questions and honest answers:

- *Why does momentum work?* Nobody is sure. Common explanations: investors react slowly to news, and people pile into recent winners.
- *Why skip the last month?* Short-term reversal.
- *Why those 24?* Big, liquid, mixed sectors — and I know that picking today's big companies is survivorship bias, which is why a few that did badly are in there.
- *What's wrong with your backtest?* Section 6. Being able to list these is the mark of someone who understands what they built.
