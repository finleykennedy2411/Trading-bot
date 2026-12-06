# Momentum Bot — Build Plan

_Updated 3 Dec 2026. The project is now the **momentum bot**. The crossover bot in `crossover/` is finished as v1 (a backtester) and isn't changed any more. Every prompt below is about momentum._

Rules for all code are in `CLAUDE.md`: functions only, `for` loops and `if`s, full-word names, a comment above every function, show changes before applying.

---

## 1. The strategy

Every month, rank 24 companies by how much they rose from 12 months ago to 1 month ago. Hold the top 5. Sell anything that drops out of the top 5, buy anything that enters. Wait a month, repeat.

`score = price one month ago / price twelve months ago - 1`

Skipping the most recent month is the standard "12-1" version from the research (Jegadeesh & Titman, 1993). It also means the score never uses the current month's price, so buying at the current month's price is fair: no information the bot couldn't have had.

**Universe:** `AAPL, MSFT, GOOGL, AMZN, NVDA, META, INTC, VZ, JPM, BAC, GS, JNJ, PFE, UNH, XOM, CVX, WMT, KO, PG, MCD, DIS, NKE, BA, CAT`

**Data:** Alpha Vantage, monthly adjusted closes (split- and dividend-corrected), 25 free calls a day, cached to `prices_TICKER_monthly.json`.

**Trade policy (`policy.py`):**

| Setting | Value | Rule |
|---|---|---|
| `MAX_POSITION_PERCENT` | 20 | Never more than 20% of total value in one share |
| `CASH_RESERVE_PERCENT` | 10 | Always keep at least 10% in cash |
| `MAX_POSITIONS` | 5 | Never hold more than 5 shares |
| `TAKE_PROFIT_PERCENT` | 50 | Ceiling: sell at buy price × 1.50 |
| `TRAILING_STOP_PERCENT` | 15 | Floor: sell at highest price since buying × 0.85 |
| `MAX_TRADES_PER_RUN` | 10 | One live run never sends more than 10 orders |

---

## 2. What's done

- `prices.py`: `get_prices(ticker, "weekly" or "monthly")`, caching, 15-second pause, monthly refresh.
- All 24 companies' monthly prices downloaded.
- `momentum/momentum_bot.py`: `load_all_prices`, `calculate_momentum`, `rank_shares`, `find_last_complete_month`, `choose_portfolio`, `print_ranking`. Prints this month's top 5.
- `policy.py`: `shares_allowed`, `take_profit_hit`, `trailing_stop_hit`, `exit_reason` (plus `stop_loss_hit`, used by the crossover).

---

## 3. What's next, in order

Each step has one prompt. Paste it into Claude Code (PC or iPad). Steps that download prices or run the bot need the **PC**, because the price files and API key are only there.

### Step A — Backtest  (PC)

**Why:** the bot has picked shares, but nothing shows the rule has ever worked.

> Build a momentum backtest in `momentum/momentum_bot.py`. Each month from 2014: rank with `calculate_momentum(prices, month)`, which only uses earlier months, then sell anything outside the top 5 and buy the new entries at `prices[month]`, using `shares_allowed` from `policy.py` for sizing. Charge 0.1% of the trade value on every buy and sell. Record the total value at the end of every month. Track an equal-weight buy-and-hold of all 24 as the benchmark, with the same 0.1% on its first purchases. Print the final value, number of trades and total costs for both, and save a chart of both lines to `momentum/momentum_chart.png`. Don't add the exit rules yet. Show me each change first.

**Done when:** two lines on a chart and both final values printed.

### Step B — Scorecard  (PC)

**Why:** one final number doesn't show risk. Two strategies can end at the same value, one smoothly and one with a 50% crash halfway.

> Create `stats.py` in the main folder with four functions, each a plain `for` loop with the formula explained in a comment: `average(values)`, `standard_deviation(values)`, `sharpe_ratio(monthly_returns)` (average × 12, divided by standard deviation × square root of 12), and `max_drawdown(values)` (the biggest percentage fall from any high point to a later low). In the momentum backtest, turn the monthly values into monthly returns and print a scorecard with annual return, volatility, Sharpe ratio and max drawdown for the strategy and the benchmark side by side. Also download SPY monthly (1 API call) and add it as a third column, labelled "S&P 500". Show me each change first.

Rough guide: Sharpe under 0.5 is weak, around 1 is good, above 2 is suspicious (probably a bug).

### Step C — Tests for the policy  (iPad or PC)

**Why:** `policy.py` decides how much money goes into each trade. A mistake there loses money silently.

> Create `tests/test_policy.py` that checks every function in `policy.py` with made-up numbers, using plain `assert` statements (no extra libraries). Include edge cases: exactly on the ceiling, exactly on the trailing floor, already holding 5 positions, cash below the 10% reserve, a price higher than all the cash. Each test is its own function with a comment saying what it checks; a `main()` at the bottom runs them all and prints PASS or FAIL for each. Run it from the main folder with `python tests/test_policy.py`. Before writing each test, tell me what result you expect and why. Don't change `policy.py`; if a test fails, stop and tell me.

### Step D — Backtest the exit rules  (PC, uses 24 API calls)

**Why:** the ceiling and trailing floor exist but have never been tested on history. Momentum's idea is to let winners run, so a ceiling might make it worse. Only the data can say.

Monthly prices can't see a share falling 20% mid-month. So this step switches the backtest to weekly prices: score from 52 weeks ago to 4 weeks ago, rebalance every 4 weeks, check the exits every week.

> Download weekly prices for all 24 (`get_prices(ticker, "weekly")`). This uses 24 API calls, so do it on a day nothing else has been downloaded. Then add a weekly version of the backtest: `LOOKBACK_WEEKS = 52`, `SKIP_WEEKS = 4`, rebalance every 4 weeks, same 0.1% costs and `shares_allowed` sizing. Every week, for each holding, update its highest price since buying and call `exit_reason`; if it returns a reason, sell the whole position and record why. Run it three ways: no exits, trailing floor only, and trailing floor plus ceiling. Print the step B scorecard for all three plus the benchmark. Show me each change first.

**Done when:** a table that says whether the exits helped. Keep the rules only if they did.

### Step E — The honest test  (PC)

**Why:** if settings are tuned on the same years they're judged on, the result looks better than it will be. This is called overfitting.

> Split the history: 2014–2020 for experimenting, 2021 onwards kept hidden. On 2014–2020 only, run the backtest with lookback 6 vs 12 months and top 3 vs top 5, and print all four scorecards. Don't run anything on 2021 onwards yet; I'll pick one setting first. Show me each change first.

Then, after choosing:

> Run the setting I chose on 2021 onwards, once, and print its scorecard next to its 2014–2020 scorecard.

If the second is worse, that's normal, and showing it is the point.

### Step F — Make it safe to run on its own  (iPad or PC)

**Why:** a backtest you run by hand can crash and nothing happens. A live bot on a schedule that crashes halfway could buy without selling.

> Make `prices.py` safer for a bot that runs on its own: add a 30-second timeout to the request, catch connection errors and print a clear message instead of crashing, and add a `log(message)` function in a new file `logger.py` that writes the date, time and message to `momentum/bot_log.txt`. Use `log` everywhere the bot currently prints an error. Don't change any results. Show me each change first.

### Step G — Live on Trading 212 practice  (PC; needs John's practice account and API key)

**Before this step:** John opens a Trading 212 account, switches on **Practice** mode, generates an API key with the `orders:execute` permission, and adds `T212_KEY=` and `T212_SECRET=` lines to `.env`. Account holders must be 18+.

**API facts (checked 28 Nov 2026):** the API is in **beta**. Practice URL `https://demo.trading212.com/api/v0`; live is a different host. Auth is HTTP Basic (key as username, secret as password). Market order: `POST /equity/orders/market` with `{"ticker": "AAPL_US_EQ", "quantity": N}`, positive to buy, negative to sell. Not idempotent in beta: the same request twice can place two orders.

> Read step G in SPEC.md. Create `broker.py` in the main folder with four functions wrapping the Trading 212 practice API using `requests` and HTTP Basic auth from `T212_KEY` and `T212_SECRET` in `.env`: `get_cash()`, `get_holdings()` (a dictionary of ticker → quantity, average buy price and current price), `get_instruments()` (maps plain tickers like `AAPL` to Trading 212 tickers like `AAPL_US_EQ`), and `place_market_order(ticker, quantity)`. The base URL is a constant at the top, and the file must refuse to run if it doesn't contain `demo`. Then create `momentum/live_trader.py`: refuse to run if `momentum/live_log.csv` shows a rebalance already done this month; refresh prices; call `choose_portfolio`; get holdings and cash; print the full plan (every sell and buy); wait for me to type YES; do the sells first, then the buys; never more than `MAX_TRADES_PER_RUN` orders; log every order and the reply to `live_log.csv`. Whole shares only. Show me all the code before running anything. The first real run must be with me watching.

**Done when:** the practice account holds the 5 picks and `live_log.csv` shows what was sent.

### Step H — Daily exit check  (PC; only if step D showed the exits help)

> Create `momentum/check_exits.py`. For each holding from `broker.get_holdings()`, update its highest price in `momentum/peaks.json` (ticker → highest price seen), then call `exit_reason(buy_price, highest_price, current_price)`. Print a table of every holding: buy price, highest, current, ceiling, floor and the decision. If any need selling, wait for me to type YES, then sell the whole position, remove it from `peaks.json`, and log the order and the reason to `live_log.csv`. Same safety rules as `live_trader.py`. Show me the code first.

**Then:** once both scripts have run cleanly by hand for two or three months, schedule them with Windows Task Scheduler: `live_trader.py` on the first weekday of each month, `check_exits.py` every weekday at 20:30 UK.

---

## 4. Files

```
trading-bot/
  .env                  <- API keys. NEVER committed.
  CLAUDE.md, SPEC.md, STATUS.md, REVIEW.md, README.md
  prices.py             <- get_prices, keep_prices_from
  policy.py             <- position sizing and exit rules
  stats.py              <- scorecard maths                  (step B)
  logger.py             <- log(message)                     (step F)
  broker.py             <- Trading 212 practice API only    (step G)
  tests/test_policy.py  <- checks for policy.py             (step C)
  momentum/
    momentum_bot.py     <- ranking + backtest
    live_trader.py      <- monthly rebalance                (step G)
    check_exits.py      <- daily exit check                 (step H)
    peaks.json, live_log.csv, bot_log.txt, momentum_chart.png
  crossover/            <- v1, finished, not changed
  (run everything from the main trading-bot folder, e.g. python momentum/momentum_bot.py)
```

---

## 5. Known weaknesses (say these in an interview)

- **Survivorship bias.** The 24 are big *today*; companies that collapsed aren't on the list. A few that did badly are included on purpose, but it isn't fixed.
- **Small universe.** Real momentum funds rank hundreds of shares; with 24, one share can swing the result.
- **Costs are a guess.** 0.1% is plausible for big shares; real costs vary.
- **Momentum crashes.** After big market falls (2009, spring 2020) the losers rebound hard and momentum can lose a lot quickly.
- **A practice account isn't real.** It proves the plumbing works, not that the strategy does.

---

## 6. For the CV

> **Cross-Sectional Momentum Trading Bot** — Python, Trading 212 API
> Built a 12-1 momentum strategy across 24 US equities with a separate risk policy (position caps, cash reserve, trailing stops). Backtested with transaction costs against equal-weight and S&P 500 benchmarks, with Sharpe ratio, drawdown and out-of-sample testing. Rebalances monthly on a brokerage practice account via REST API, with order logging and safety checks.

Questions to be ready for:

- *Why does momentum work?* Nobody is sure. Common explanations: investors react slowly to news, and people pile into recent winners.
- *Why skip the last month?* Short-term reversal. It also stops the bot using a price it couldn't have known.
- *Why those 24?* Big, liquid, mixed sectors, and I know picking today's big companies is survivorship bias.
- *Did the stops help?* Whatever step D showed.
- *What's wrong with your backtest?* Section 5.
