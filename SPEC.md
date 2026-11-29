# Trading Bot — Spec v3: Cross-Sectional Momentum (Python) — LIVE FIRST

**Decisions:** Python (26 Nov). Long-only to start. **Build order changed 28 Nov:** get the ranking working, then go live on a Trading 212 *practice* account, and do the long backtest and scorecard afterwards. Reason: the crossover made 13 trades in 16 years — it's a strategy you can't watch. Momentum rebalances every month, so there's something to see.

Same rules as always: functions only, `for` loops and `if`s, full-word names, a comment above every function, small steps, each one working before the next.

---

## 1. The idea in three sentences

Shares that have beaten other shares over the past year tend to keep beating them for a while. So every month we rank a fixed list of companies by how much they've gone up, buy the top 5 in equal amounts, and hold for a month. Then we sell what's dropped out of the top 5, buy what's entered it, and wait another month.

"Cross-sectional" just means comparing shares *against each other* at the same moment, rather than comparing one share against its own past (which is what the crossover bot does).

Practice account only. No real money.

---

## 2. The rules, exactly

**Universe — 24 large US companies, mixed sectors:**

`AAPL, MSFT, GOOGL, AMZN, NVDA, META, INTC, VZ, JPM, BAC, GS, JNJ, PFE, UNH, XOM, CVX, WMT, KO, PG, MCD, DIS, NKE, BA, CAT`

Several of these (INTC, VZ, PFE, BA, DIS) had a bad decade. That's deliberate — see section 6.

**Data:** monthly *adjusted* closing prices from Alpha Vantage (`TIME_SERIES_MONTHLY_ADJUSTED`). Adjusted means splits and dividends are already corrected.

**On the first weekday of every month:**

1. For each share, work out its **momentum score** — the change from 12 months ago to 1 month ago:
   `score = price_one_month_ago / price_twelve_months_ago - 1`
2. Sort the 24 shares by score, highest first. The top 5 are the **target portfolio**.
3. Sell anything held that isn't in the target. Buy anything in the target that isn't held, splitting the cash equally. Whole shares only.
4. Wait a month. Repeat.

**Why skip the most recent month?** Over very short periods shares tend to bounce back the other way. Skipping it is the standard "12-1" version from the academic papers (Jegadeesh & Titman, 1993). Good interview answer.

**Benchmark (for the backtest later):** £1,000 split equally across all 24 and never touched.

---

## 3. Getting the data

- **25 Alpha Vantage calls a day.** 24 companies = 24 calls on the first download. Cached to files after that; the monthly re-run only needs to refresh what's stale.
- **Free daily prices only go back 100 days.** Monthly prices go back 25+ years for free, and momentum only needs monthly.

`get_prices` gets an `interval` parameter — `"weekly"` for the crossover bot, `"monthly"` for this one — and picks the right API function and JSON key. It caches to `prices_TICKER_INTERVAL.json`. Add a 15-second pause after each *real* download. If the API returns a message instead of prices, print it and stop — the next run picks up where it left off.

For the live trader the cache must be **fresh**: store the download date in the file and re-download if it's from a previous month.

**Test with one company first** before using up the day's allowance.

Key rules still apply: keys live in `.env`, never committed, never pasted into a chat.

---

## 4. Build order

### Step 0 — Shared files (small refactor)

Move `get_prices` and `keep_prices_from` out of `trading_bot.py` into `prices.py`. Give `get_prices` the `interval` parameter and the download-date check. `trading_bot.py` imports them with one line.

**Done when:** `python trading_bot.py` works exactly as before.

### Step 1 — Download the 24 companies

`momentum_bot.py` starts with just the settings and a loop that calls `get_prices(ticker, "monthly")` for each and prints how many months it got.

**Done when:** 24 `prices_XXX_monthly.json` files, each back to at least 2013.

### Step 2 — Momentum scores and ranking

- `calculate_momentum(prices, month)` — price one month ago divided by price twelve months ago, minus 1.
- `rank_shares(all_prices, month)` — builds a list of `[score, ticker]` pairs, sorts with `.sort(reverse=True)`, returns it. (Python sorts a list of lists by the first item, so no lambdas needed.)
- `choose_portfolio(all_prices)` — ranks on the latest complete month and returns the top `TOP_N` tickers.
- Print the full ranking: rank, ticker, score as a percentage, and BUY next to the top 5.

**Done when:** `python momentum_bot.py` prints this month's 5 picks.

### Step 2b — Trade policy (position sizing)

Added 29 Nov: the bot must never put all its money into one trade. New file `policy.py`, imported by both strategies and the live trader. The strategy decides *what*; the policy decides *how much* and *whether allowed*.

| Setting | Value | Rule |
|---|---|---|
| `MAX_POSITION_PERCENT` | 20 | Never more than 20% of total portfolio value in one share |
| `CASH_RESERVE_PERCENT` | 10 | Always keep at least 10% in cash |
| `MAX_POSITIONS` | 5 | Never hold more than 5 different shares |
| `STOP_LOSS_PERCENT` | 15 | Sell any share that falls 15% below its buy price, whatever the strategy says |
| `MAX_TRADES_PER_RUN` | 10 | One run may never send more than 10 orders |

Functions: `shares_allowed(price, cash, portfolio_value, positions_held)` → whole shares permitted (0 if at `MAX_POSITIONS`; otherwise the smaller of what 20% of portfolio buys and what the cash above the reserve buys). `stop_loss_hit(buy_price, current_price)` → True/False.

Consequence for the crossover: a 20% cap on a single stock means 80% cash forever, so run the crossover across several companies (the five from v2) with each signal buying up to 20%. Expect the return to fall and the max drawdown to fall more — that's the point, and the scorecard is how you show it.

**Done when:** both bots use `shares_allowed`, the crossover has a stop-loss, and before/after results are side by side.

### Step 2c — Exit targets for every momentum trade: high ceiling + trailing floor

Added 29 Nov, revised the same day. Every share the momentum bot buys gets a **ceiling** and a **floor that moves up with the price**. If the price hits either, sell straight away, whatever the monthly ranking says.

| Setting (in `policy.py`) | Value | Rule |
|---|---|---|
| `TAKE_PROFIT_PERCENT` | 50 | Ceiling: sell if price ≥ buy price × 1.50. High on purpose, so winners aren't sold too early. |
| `TRAILING_STOP_PERCENT` | 15 | Floor: sell if price ≤ highest price since buying × 0.85. Replaces the fixed `STOP_LOSS_PERCENT`. |

**Why a trailing floor, not a fixed one.** A fixed floor (15% below the buy price) only protects the money you put in. Buy at 100, rise to 140, fall to 90: the fixed floor at 85 never triggers, and all the gain is lost. A trailing floor follows the highest price:

| Price | Highest so far | Floor | Decision |
|---|---|---|---|
| 100 (buy) | 100 | 85 | hold |
| 120 | 120 | 102 | hold |
| 140 | 140 | 119 | hold |
| 118 | 140 | 119 | **sell — kept +18%** |

The floor only ever moves up. On the day you buy it equals the old stop-loss, so nothing is lost by replacing it.

**New functions in `policy.py`:**
- `take_profit_hit(buy_price, current_price)`
- `trailing_stop_hit(highest_price, current_price)`
- `exit_reason(buy_price, highest_price, current_price)` → `"TAKE PROFIT"`, `"TRAILING STOP"` or `None`, so logs say *why* something was sold.

Keep `stop_loss_hit` for the crossover bot, which still uses a fixed floor.

**Memory.** Trading 212 gives each holding's average buy price and current price, but not the highest price since buying. So the daily check keeps `momentum/peaks.json`: ticker → highest price seen. Each run: for every holding, update its peak if today's price is higher, then call `exit_reason`. Remove a ticker from the file when it's sold; a new buy starts fresh. Peaks are from one check a day, so intraday spikes are missed. That's fine for a strategy that holds for weeks. `peaks.json` is fine to commit (no secrets).

**After a forced sell** the money stays as cash until the next monthly rebalance. The share may be bought again then if it's still in the top 5, with a fresh ceiling and peak.

**How often to check.** The rebalance is monthly. The exit check runs **every weekday**, separately:

- **Live:** `momentum/check_exits.py` (built with step 3, since it needs `broker.py`). Uses Trading 212's prices, so **no Alpha Vantage calls**. Same safety rules as `live_trader.py`: demo URL only, print each holding's buy price, peak, current price, ceiling, floor and decision, then type YES before any sells; max 10 orders. Scheduled every weekday at 20:30 UK (an hour before the US close).
- **Backtest (step 4):** monthly prices can't see mid-month moves. To model this properly, download weekly prices for the 24 as well (one more day of API calls) and run the check week by week between rebalances. Compare three versions on the scorecard: no exits, fixed floor + ceiling, and trailing floor + ceiling.

**Later upgrade:** Trading 212 also accepts stop and limit orders that the broker executes itself. Not used yet because the beta API can't link them (if the ceiling fills, the floor order would be left hanging). Our own check is simpler and visible.

**Done when:** `policy.py` has the new functions and they pass the made-up-number test in the prompt below.

### Step 3 — Live paper trading on Trading 212 ← the exciting one

**Account facts:** Trading 212 accounts are 18+, so this runs on a parent's account with **Practice mode** on. API keys are generated inside the Trading 212 app and need the `orders:execute` scope. Store as `T212_KEY` and `T212_SECRET` in `.env`.

**API facts (docs checked 28 Nov 2026):** the API is in **beta**. Demo base URL `https://demo.trading212.com/api/v0` — live is a different host; hard-code demo and make the line obvious. Auth is HTTP Basic (key as username, secret as password). Useful endpoints: `GET /equity/account/cash`, `GET /equity/portfolio`, `GET /equity/metadata/instruments`, `POST /equity/orders/market` with `{"ticker": "AAPL_US_EQ", "quantity": N}` — positive buys, negative sells. Orders are **not idempotent** in beta: the same request twice can place two orders. Invest / Stocks ISA accounts only.

**`live_trader.py`** — reuses `prices.py` and `momentum_bot.py`; adds one new file `broker.py` that wraps the four API calls above in four plain functions.

Flow, in order:
1. Refuse to run unless the base URL contains `demo`.
2. Refuse to run if `live_log.csv` shows a rebalance already done this month.
3. Fetch fresh monthly prices for all 24. Call `choose_portfolio` → the 5 targets.
4. `GET /equity/portfolio` → what's held now. `GET /equity/account/cash` → free cash.
5. **Print the plan** — holdings, targets, every intended sell and buy — and ask `Type YES to send orders:` before anything goes out. (Take this prompt away only once it's run cleanly by hand for two or three months.)
6. Sells first: for each held ticker not in the target, market sell the full quantity.
7. Then buys: split cash equally across the tickers in the target that aren't held; whole shares; market buy each.
8. Append every order and its response to `live_log.csv`. Maximum 10 orders per run, by construction.

**Done when:** on the first run the practice account holds the 5 picks, and the log shows what was sent. On the second run a month later, it sells the drop-outs and buys the new entries.

**Then:** Windows Task Scheduler, first weekday of the month, 15:00 UK (US market open) — once the manual YES step has been removed.

**Alternative broker:** Alpaca (alpaca.markets) — free paper-trading API, US stocks, not in beta, good Python docs. Also 18+. Use it if the Trading 212 beta is awkward. `broker.py` is the only file that would change.

### Step 4 — The backtest (do this once live is running)

`run_backtest(all_prices, dates)` loops month by month from January 2014, rebalances with the same `choose_portfolio` logic, subtracts 0.1% per position entering or leaving, and records portfolio value each month. Track the equal-weight benchmark alongside. Draw both on `momentum_chart.png`.

Now the live trades have context: "this is how the same rule did over the last 12 years."

### Step 5 — The scorecard

`stats.py` with four functions, each a `for` loop:

| Function | Meaning | How |
|---|---|---|
| `average(values)` | mean | add up, divide by count |
| `standard_deviation(values)` | how spread out | mean of squared differences from the average, then square root |
| `sharpe_ratio(monthly_returns)` | return per unit of risk | (average × 12) ÷ (standard deviation × √12) |
| `max_drawdown(values)` | worst fall from a peak | biggest % drop from any high to a later low |

Sharpe under 0.5 is weak, around 1 is good, above 2 is suspicious (probably a bug). Print strategy and benchmark side by side.

### Step 6 — The honest test

Experiment on 2014–2020 only (6 vs 12 month lookback, top 3 vs top 5). Pick one. Run it once on 2021 onwards and show both scorecards. If the second is worse, that's normal, and showing it is the point.

### Extras

- **`market_compare.py`** — for any ticker, % change over the last day, week, month and year next to SPY's, and the difference. Daily/weekly/monthly from the free daily data (1, 5, 21 trading days back); yearly from monthly data. Needs a `"daily"` interval in `get_prices`.
- **Shorting** — also short the bottom 5. In a backtest a short is just a minus sign. Makes the strategy market-neutral. Only once everything above is solid; Trading 212 practice accounts don't short, so this is backtest-only.

---

## 5. Files

```
trading-bot/
  .env                 <- Alpha Vantage key + Trading 212 key/secret. NEVER committed.
  prices.py            <- get_prices(ticker, interval), keep_prices_from
  policy.py            <- shares_allowed, stop_loss_hit, take_profit_hit, trailing_stop_hit, exit_reason
  broker.py            <- get_cash, get_holdings, get_instruments, place_market_order
  stats.py             <- average, standard_deviation, sharpe_ratio, max_drawdown  (step 5)
  crossover/
    trading_bot.py     <- the crossover bot (v2)
  momentum/
    momentum_bot.py    <- settings, calculate_momentum, rank_shares, choose_portfolio
    live_trader.py     <- the monthly rebalance, with the safety checks
    check_exits.py     <- the daily ceiling / trailing-floor check
    peaks.json         <- highest price seen for each holding
  (run everything from the main trading-bot folder, e.g. python momentum/momentum_bot.py)
  live_log.csv         <- every order ever sent (fine to commit — no secrets in it)
  prices_*.json        <- cached prices (in .gitignore)
```

Each file does one job. `broker.py` is the only one that knows about Trading 212, so swapping brokers means changing one file — that's the "separation of concerns" idea from the mentors' call.

---

## 6. Things that are wrong with it (know these)

- **Survivorship bias.** The 24 were picked because they're big *today*. Companies that collapsed aren't on the list, which makes any backtest look better than real life. Including a few that did badly helps, but doesn't fix it.
- **Small universe.** Real momentum funds rank hundreds or thousands of shares. With 24, one share can swing the result.
- **Monthly prices only.** We assume we trade at the month-end close. Real trades get slightly worse prices.
- **Costs.** Practice-mode orders are free; real ones aren't. The backtest's 0.1% is a guess.
- **Momentum crashes.** After big market falls (2009, spring 2020) the losers rebound hard and momentum can lose a lot quickly.
- **A practice account isn't real.** No slippage, no fees, no fear. It proves the plumbing works, not that the strategy does.

Being able to list these is worth more in an interview than a good Sharpe ratio.

---

## 7. Copy-paste prompts for Claude Code

**Step 0:**
> Move `get_prices` and `keep_prices_from` out of `trading_bot.py` into a new file `prices.py`, and have `trading_bot.py` import them. Give `get_prices` a second parameter `interval`, `"weekly"` or `"monthly"`: weekly uses `TIME_SERIES_WEEKLY_ADJUSTED` and the key `"Weekly Adjusted Time Series"`; monthly uses `TIME_SERIES_MONTHLY_ADJUSTED` and `"Monthly Adjusted Time Series"`. Both use `"5. adjusted close"`. Cache to `prices_TICKER_INTERVAL.json` and store `"downloaded"` as today's date in the file; if the interval is monthly and the saved date is from an earlier month, download again. After a real download, `time.sleep(15)`. If the response has no price data, print what the API said and `exit()`. Same style rules. Check `trading_bot.py` still runs.

**Step 1:**
> Create `momentum_bot.py`. Settings at the top: `TICKERS` (the 24 from SPEC.md), `LOOKBACK_MONTHS = 12`, `SKIP_MONTHS = 1`, `TOP_N = 5`. For now just loop through `TICKERS`, call `get_prices(ticker, "monthly")`, and print how many months each returned. Run it for AAPL only first so I can check the monthly call works, then the full list.

**Step 2:**
> Add `calculate_momentum(prices, month)` returning `prices[month - SKIP_MONTHS] / prices[month - LOOKBACK_MONTHS] - 1`, `rank_shares(all_prices, month)` that builds `[score, ticker]` pairs, calls `.sort(reverse=True)` and returns the list, and `choose_portfolio(all_prices)` that ranks on the last complete month and returns the top `TOP_N` tickers. Print the full ranking with BUY next to the top 5. Explain why sorting a list of lists works without a key function.

**Step 3 (after the Trading 212 practice account and API key exist):**
> Read step 3 in SPEC.md. Create `broker.py` with four functions wrapping the Trading 212 demo API using `requests` and HTTP Basic auth from `T212_KEY` and `T212_SECRET` in `.env`: `get_cash()`, `get_holdings()` (returns a dictionary of ticker → quantity), `get_instruments()` (returns a dictionary mapping plain tickers like `AAPL` to Trading 212 tickers like `AAPL_US_EQ`), and `place_market_order(ticker, quantity)`. The base URL is a constant at the top and the file must refuse to import if it doesn't contain `demo`. Then create `live_trader.py` following the flow in step 3 exactly: the month check against `live_log.csv`, fresh prices, `choose_portfolio`, print the full plan, wait for me to type YES, sells then buys, log everything. Whole shares only. Show me all the code before running anything, and the first real run must be with me watching.

**Step 4:**
> Add `run_backtest(all_prices, dates)` to `momentum_bot.py` — month by month from 2014-01-01, rebalance using `choose_portfolio`'s logic, 0.1% cost per position entering or leaving, record portfolio value each month, plus an equal-weight benchmark of all 24. Chart both to `momentum_chart.png`. Walk me through the loop.

**Step 5 and 6:** as in sections 4.5 and 4.6 above.

---

## 8. For the CV

> **Cross-Sectional Momentum Trading Bot** — Python, Trading 212 API
> Built a 12-1 momentum strategy across 24 US equities that rebalances monthly on a brokerage practice account via REST API, with cached adjusted-price data, environment-variable credential handling, order logging and safety checks. Backtested against an equal-weight benchmark with Sharpe ratio and drawdown analysis.

Interview questions and honest answers:

- *Why does momentum work?* Nobody is sure. Common explanations: investors react slowly to news, and people pile into recent winners.
- *Why skip the last month?* Short-term reversal.
- *Why those 24?* Big, liquid, mixed sectors — and I know that picking today's big companies is survivorship bias, which is why a few that did badly are in there.
- *What's wrong with your backtest?* Section 6. Being able to list these is the mark of someone who understands what they built.
- *What did running it live teach you?* Whatever it did — that's the point of running it.
