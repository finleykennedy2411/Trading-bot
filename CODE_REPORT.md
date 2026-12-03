# Code report: the momentum bot

_Written 3 Dec 2026. No code was changed to write this._

**What this report is based on.** I read `CLAUDE.md`, `SPEC.md`, `STATUS.md`, `README.md` and all four Python files (`prices.py`, `policy.py`, `momentum/momentum_bot.py`, `crossover/trading_bot.py`). Line numbers are from the code as it is on GitHub today.

**What I could not check.** The saved price files and the API key live only on the PC, so I could not run the bot on real prices. Where I tested something, I used made-up prices in a temporary copy. Every number in section 5 is made up.

---

## 1. What the project does

The project is a pretend share-trading program. No real money is used anywhere. It has two "bots". The older one (the crossover bot) watches one company and buys or sells when two average-price lines cross. The newer one (the momentum bot, the subject of this report) looks at 24 big American companies once a month, works out how much each share price has gone up over roughly the past year, puts them in order from best to worst, and says "these are the top 5, and this is how many shares of each the safety rules would let you buy with $1,000". Right now it only prints that list. It does not buy anything, and it does not yet replay past years to see how the idea would have done.

---

## 2. How to run it

Run everything from the **main folder** (`trading-bot`, the one that contains `prices.py`). Do not `cd` into `momentum` first. Section 8, problem 5 explains what goes wrong if you do.

**One-time setup**

```
pip install -r requirements.txt
```

Installs the three libraries: `requests`, `python-dotenv` and `matplotlib`. Prints pip's install messages.

Then copy `.env.example` to a new file called `.env` and put the Alpha Vantage key after `ALPHA_VANTAGE_KEY=`. Never commit that file and never paste the key into a chat.

**The momentum bot**

```
python momentum/momentum_bot.py
```

What it prints:

1. One line per company. Either `Using saved prices from prices_AAPL_monthly.json`, or `Downloading monthly prices for AAPL ...` followed by `Saved. Waiting 15 seconds before any more downloads...`.
2. The ranking: all 24 companies, best score first, with `BUY` next to the top 5.
3. This month's picks, with the number of shares for each.

It looks like this (made-up numbers):

```
Ranking for the month ending 2026-11-30
Score = change from 2025-11-30 to 2026-10-31

 1  GS       96.1%   BUY
 2  NKE      56.1%   BUY
 ...
24  VZ      -32.8%

This month's picks, with $1000 and the policy limits:
   GS     0 shares (the policy does not allow any)
   JNJ    3 shares
```

What it saves: 24 files called `prices_TICKER_monthly.json` in the main folder. They are in `.gitignore`, so they are not sent to GitHub. It saves no chart and no trade list.

How long it takes: a few seconds when the prices are saved. About 6 minutes when it has to download all 24 (24 waits of 15 seconds). It downloads everything again the first time you run it in a new month.

**The crossover bot** (not the subject of this report, but it shares `prices.py` and `policy.py`)

```
python crossover/trading_bot.py
```

Prints the crossover results for AAPL and a comparison with the S&P 500. Saves `crossover/chart.png` and `crossover/trades.csv`. Uses 2 downloads (AAPL and SPY, weekly).

---

## 3. File by file

### `prices.py`: gets the prices

Its one job is to hand any bot a list of dates and a list of prices for one company. It is the only file that talks to Alpha Vantage and the only file that reads the API key.

| Function | What goes in | What comes out |
|---|---|---|
| `get_prices(ticker, interval)` (line 18) | A ticker like `"AAPL"` and either `"weekly"` or `"monthly"` | Two lists, oldest first: the dates as text and the prices as numbers. It reads them from the saved file if there is a fresh one, otherwise it downloads them and saves them. |
| `keep_prices_from(dates, prices, start_date)` (line 90) | The two lists and a date like `"2013-01-01"` | The same two lists with everything before that date removed. |

### `policy.py`: the safety rules

Its job is to decide **how many** shares may be bought and **when a share must be sold**. It knows nothing about momentum or crossovers. It only does sums on the numbers it is given.

| Function | What goes in | What comes out |
|---|---|---|
| `shares_allowed(price, cash, portfolio_value, positions_held)` (line 21) | The share price, the cash you have, what everything you own is worth, and how many different shares you already hold | A whole number of shares you may buy. Can be 0. |
| `stop_loss_hit(buy_price, current_price)` (line 41) | What you paid and the price now | `True` if the price is 15% or more below what you paid. Only the crossover bot uses it. |
| `take_profit_hit(buy_price, current_price)` (line 49) | What you paid and the price now | `True` if the price is 50% or more above what you paid. |
| `trailing_stop_hit(highest_price, current_price)` (line 57) | The highest price since you bought and the price now | `True` if the price is 15% or more below that highest price. |
| `exit_reason(buy_price, highest_price, current_price)` (line 65) | What you paid, the highest price since, and the price now | The text `"TAKE PROFIT"`, the text `"TRAILING STOP"`, or `None` meaning keep it. |

### `momentum/momentum_bot.py`: the strategy

Its job is to decide **what** to buy: score the 24 companies, rank them, and print the top 5.

| Function | What goes in | What comes out |
|---|---|---|
| `load_all_prices()` (line 34) | Nothing (it uses the `TICKERS` list) | A dictionary of ticker → list of prices, and one list of dates that all 24 share. Stops the program if any company's dates are different. |
| `calculate_momentum(prices, month)` (line 53) | One company's price list and a position in that list | One number, the score. 0.5 means "up 50%". |
| `rank_shares(all_prices, month)` (line 58) | The dictionary of all prices and a position | A list of `[score, ticker]` pairs, highest score first. |
| `find_last_complete_month(dates)` (line 68) | The list of dates | The position of the last month that has finished. |
| `choose_portfolio(all_prices, dates, cash)` (line 79) | All prices, the dates and an amount of cash | A list of 5 `[ticker, shares_to_buy]` pairs. |
| `print_ranking(all_prices, dates)` (line 98) | All prices and the dates | Nothing comes back. It prints the ranking table. |
| `main()` (line 117) | Nothing | Nothing comes back. It runs the others in order and prints the picks. |

### Other files

- `crossover/trading_bot.py`: the older bot. The momentum bot does **not** use it. They only share `prices.py` and `policy.py`.
- `.env`: holds the API key. Read by `get_prices` on line 49 to 50 of `prices.py`.
- `requirements.txt`: the list of libraries for `pip`.
- `prices_*_monthly.json`: the saved prices. Each holds three things: `"downloaded"` (the date), `"dates"` and `"prices"`.

---

## 4. How the data flows

The last line of the file, `main()` on line 131, starts everything.

1. **`main`** calls **`load_all_prices`**.
2. **`load_all_prices`** loops through the 24 tickers. For each one it calls **`get_prices(ticker, "monthly")`**.
3. **`get_prices`** looks for `prices_TICKER_monthly.json`.
   - If the file exists and was downloaded this month, it returns what is in the file.
   - Otherwise it reads the key from `.env`, asks Alpha Vantage for the prices, sorts the dates oldest first, saves the file, waits 15 seconds and returns the two lists.
4. Back in **`load_all_prices`**, it calls **`keep_prices_from`** to throw away everything before 2013. It checks the dates match the first company's dates, then stores the prices in the dictionary:
   ```python
   all_prices[ticker] = prices
   ```
5. **`main`** now has `all_prices` and `dates`. It calls **`print_ranking`**.
6. **`print_ranking`** calls **`find_last_complete_month`** to get the position to rank on, then calls **`rank_shares`**.
7. **`rank_shares`** calls **`calculate_momentum`** once for each of the 24 companies, collects `[score, ticker]` pairs, sorts them biggest first and returns the list. `print_ranking` prints it.
8. **`main`** calls **`choose_portfolio`**.
9. **`choose_portfolio`** calls **`find_last_complete_month`** and **`rank_shares`** again (the same work as steps 6 and 7). Then for the top 5 it calls **`shares_allowed`** from `policy.py`, takes the money off the pretend cash, and returns the 5 picks.
10. **`main`** prints the picks.

As a picture:

```
main
 ├─ load_all_prices
 │    ├─ get_prices          (prices.py)  × 24
 │    └─ keep_prices_from    (prices.py)  × 24
 ├─ print_ranking
 │    ├─ find_last_complete_month
 │    └─ rank_shares
 │         └─ calculate_momentum  × 24
 └─ choose_portfolio
      ├─ find_last_complete_month
      ├─ rank_shares
      │    └─ calculate_momentum  × 24
      └─ shares_allowed      (policy.py)  × 5
```

---

## 5. One month, worked through

**These are made-up numbers.** The real price files are not available where this report was written. The sums use the real functions, and I ran `shares_allowed` on these numbers to check the answers.

### The score for two companies

Imagine the last complete month is at position 12 in the list. Here are the made-up prices for two companies at the three positions that matter:

| Position | Which month | NVDA | KO |
|---|---|---|---|
| 0 | 12 back | 80 | 50 |
| 11 | 1 back | 120 | 52 |
| 12 | the month we are ranking on | 125 | 30 |

The score comes from this one line (line 54):

```python
return prices[month - SKIP_MONTHS] / prices[month - LOOKBACK_MONTHS] - 1
```

With `month = 12`, `SKIP_MONTHS = 1` and `LOOKBACK_MONTHS = 12`, that is `prices[11] / prices[0] - 1`.

- **NVDA:** 120 ÷ 80 − 1 = 1.5 − 1 = **0.5**, which is +50%.
- **KO:** 52 ÷ 50 − 1 = 1.04 − 1 = **0.04**, which is +4%.

Notice that the price at position 12 is **not used in the score**. That is the "skip the most recent month" rule. It is only used later, as the price to buy at.

### The ranking

`rank_shares` builds a list like `[[0.5, "NVDA"], [0.04, "KO"], ...]` for all 24 and sorts it biggest first. Say the top of the made-up list comes out as:

| Rank | Ticker | Score |
|---|---|---|
| 1 | NVDA | +50% |
| 2 | CAT | +31% |
| 3 | JPM | +22% |
| 4 | WMT | +15% |
| 5 | KO | +4% |
| 6 | PG | +3% (misses out) |

### How many shares

`choose_portfolio` starts with $1,000 cash, so `portfolio_value` is 1,000 the whole way through. `shares_allowed` works out two limits and returns the smaller one:

- **The 20% limit:** 20% of 1,000 = **$200** per share, at most.
- **The cash limit:** cash minus the 10% reserve. The reserve is 10% of 1,000 = **$100**.

| Pick | Price | 20% limit: 200 // price | Cash limit: (cash − 100) // price | Shares | Spent | Cash left |
|---|---|---|---|---|---|---|
| NVDA | 125 | 1 | 900 // 125 = 7 | **1** | 125 | 875 |
| CAT | 230 | **0** | 775 // 230 = 3 | **0** | 0 | 875 |
| JPM | 45 | 4 | 775 // 45 = 17 | **4** | 180 | 695 |
| WMT | 60 | 3 | 595 // 60 = 9 | **3** | 180 | 515 |
| KO | 30 | 6 | 415 // 30 = 13 | **6** | 180 | 335 |

Three things to notice:

1. `//` means "divide and throw away the remainder", so you only ever get whole shares.
2. **CAT gets 0 shares.** One share costs $230, which is more than the $200 limit. The bot does not swap in the 6th-ranked company. It just holds four shares instead of five.
3. At the end $665 is in shares and **$335 is still cash**. That is a third of the money doing nothing.

---

## 6. The trade policy

Every setting is at the top of `policy.py`, lines 10 to 16.

| Setting | Value | What it does | Used by the momentum bot yet? |
|---|---|---|---|
| `MAX_POSITION_PERCENT` | 20 | No single share may cost more than 20% of everything you own, at the moment you buy it. | **Yes**, through `shares_allowed`. |
| `CASH_RESERVE_PERCENT` | 10 | A buy may never take your cash below 10% of everything you own. | **Yes**, through `shares_allowed`. |
| `MAX_POSITIONS` | 5 | If you already hold 5 different shares, the answer is 0. | **Yes** in the code, but it can never trigger yet, because the bot only looks at 5 picks and starts from nothing. |
| `STOP_LOSS_PERCENT` | 15 | Sell if the price is 15% below what you paid. | **No.** Only the crossover bot uses it. |
| `TAKE_PROFIT_PERCENT` | 50 | The ceiling: sell if the price is 50% above what you paid. | **No.** The function that uses it is never called. |
| `TRAILING_STOP_PERCENT` | 15 | The moving floor: sell if the price is 15% below its highest since you bought. | **No.** The function that uses it is never called. |
| `MAX_TRADES_PER_RUN` | 10 | Meant to stop one run sending more than 10 orders. | **No.** Nothing reads it anywhere. It is waiting for the live trader. |

So the momentum bot uses the three "how much may I buy" settings and none of the "when must I sell" settings.

I checked the exit rules with the example from `SPEC.md` step 2c (buy at 100, highest 140, now 118) and `exit_reason` gives `"TRAILING STOP"`, as the spec says it should.

---

## 7. Built vs not built

| SPEC.md step | Status | Notes |
|---|---|---|
| 0. Shared `prices.py` | **Built** | `interval` parameter, save file, download-date check and the 15-second wait are all there. |
| 1. Download the 24 | **Built** | Done by `load_all_prices`. It no longer prints how many months each company returned. |
| 2. Scores and ranking | **Built, with differences** | The spec says `choose_portfolio(all_prices)` returns 5 tickers. The code is `choose_portfolio(all_prices, dates, cash)` and returns `[ticker, shares]` pairs. `load_all_prices`, `find_last_complete_month` and `print_ranking` are extra helpers not named in the spec. |
| 2b. Trade policy | **Mostly built** | `policy.py` exists, both bots use `shares_allowed`, the crossover has a stop-loss. **Not built:** running the crossover across five companies, and the before/after results side by side. |
| 2c. Ceiling and trailing floor | **Half built** | The three functions exist and give the right answers. Nothing calls them. `check_exits.py` and `peaks.json` do not exist. |
| 3. Live paper trading | **Not built** | No `broker.py`, `live_trader.py` or `live_log.csv`. |
| 4. The backtest | **Not built** | A draft was written and shown in chat on 1 Dec. It was never approved, so it is not in the code. |
| 5. Scorecard (`stats.py`) | **Not built** | |
| 6. The honest test | **Not built** | Needs steps 4 and 5 first. |
| Extra: `market_compare.py` | **Not built** | The crossover bot has its own S&P 500 comparison (`compare_with_market`), but only for itself. |
| Extra: shorting | **Not built** | |

The spec's build order says go live (step 3) before the backtest (step 4).

---

## 8. Problems

Most important first. "Tested" means I made it happen on made-up prices in a temporary copy.

### 1. The bot refuses to run for the rest of the month if the downloads are split across two days

**Where:** `momentum/momentum_bot.py` lines 44 to 46, together with `prices.py` lines 74 to 80.

Every company's dates must match the first company's dates exactly, or the program stops:

```python
if dates != shared_dates:
    print("ERROR: the dates for", ticker, "do not match the other companies.")
    exit()
```

The newest date in each file is the unfinished current month, dated with the last day the market was open. If 20 companies download on 2 December and the last 4 on 3 December, the first group ends in `2026-12-02` and the second in `2026-12-03`. The lists no longer match, and they will not match again until January, because files downloaded this month count as fresh.

This is likely to happen. The free key allows 25 downloads a day, the momentum bot needs 24, and the crossover bot needs 2. Run both on the same day and the momentum bot is cut off part-way.

**Tested:** yes, changing one file's last date gives the error. **Not checked:** that Alpha Vantage really dates the unfinished month this way. That is from memory of how it behaves, not from a live download.

### 2. With $1,000, the bot often cannot buy what it picked

**Where:** `momentum/momentum_bot.py` line 89, `policy.py` lines 25 and 32.

20% of $1,000 is $200. Any share that costs more than $200 gets 0 shares, as CAT did in section 5. Several of the 24 trade above $200 a share in real life, though I could not check today's prices here. In one made-up test, four of the five picks got 0 shares. The bot does not move on to the 6th-ranked company, so you can end up holding one or two shares with most of the money in cash. This is not a typing mistake in the code. It is what the rules add up to with a small pot of money, and it will matter a lot in step 3 and step 4.

### 3. Importing the file runs the whole program

**Where:** `momentum/momentum_bot.py` line 131 (and `crossover/trading_bot.py` line 259).

The last line is a bare `main()`. Step 3 of the spec says `live_trader.py` "reuses" `momentum_bot.py`, which means `import`. The moment another file imports it, Python runs `main()`: all 24 loads and the whole printout, before the live trader has done anything. This has to be dealt with before step 3.

### 4. A wrong score, silently, if there is less than a year of prices

**Where:** `momentum/momentum_bot.py` line 54.

In Python a negative position counts back from the **end** of a list. `prices[-1]` is the newest price. If `month` were ever less than 12, `prices[month - 12]` would quietly read a price from the wrong end and give a nonsense score with no error. It cannot happen today, because the prices start in 2013. It would happen if `START_DATE` on line 29 were changed to a recent date, or if `LOOKBACK_MONTHS` were made very large. Nothing checks for it.

### 5. Running from the wrong folder gives a confusing error

**Where:** `momentum/momentum_bot.py` line 15, `prices.py` line 30.

`sys.path.append(".")` tells Python "also look for files in the folder I was started from". If you start it from inside `momentum`, you get:

```
ModuleNotFoundError: No module named 'prices'
```

That message does not tell you what you did wrong. The saved price files and `.env` are also looked for in whatever folder you started from. **Tested:** yes.

### 6. The download has no safety net

**Where:** `prices.py` lines 61 to 62.

If the internet is down, or the website sends back something that is not the expected reply, the program crashes with a long Python error instead of a plain message. There is also no time limit on the request, so it could wait a very long time. The case where Alpha Vantage answers with a message instead of prices **is** handled (lines 64 to 67).

### 7. Functions and settings that exist but are never used

- `take_profit_hit`, `policy.py` line 49: only called by `exit_reason`.
- `trailing_stop_hit`, `policy.py` line 57: only called by `exit_reason`.
- `exit_reason`, `policy.py` line 65: **never called by anything.** So all three are dead code for now.
- `MAX_TRADES_PER_RUN`, `policy.py` line 16: never read.
- `TAKE_PROFIT_PERCENT` and `TRAILING_STOP_PERCENT`, lines 14 and 15: only read by the functions above.
- `stop_loss_hit`, line 41: used by the crossover bot only.

These are waiting for steps 2c and 3, so they are not mistakes. But untested code that nothing calls is where surprises hide.

### 8. Things that break the rules in `CLAUDE.md`

- **"A one-sentence comment above every function"** (`CLAUDE.md` line 18). `get_prices` has two sentences over two lines (`prices.py` lines 16 to 17). So does the crossover's `run_backtest` (`crossover/trading_bot.py` lines 59 to 60).
- **`CLAUDE.md` describes a different project** (lines 29 to 30). It says daily prices, a crossover strategy and £1,000. The code uses weekly and monthly prices, has a momentum bot, and counts in dollars.
- **"Don't add files beyond the layout in `SPEC.md`"** (line 20). This report, `CODE_REPORT.md`, is not in that layout. It was asked for, but it is worth knowing it is an exception.
- No classes, no list comprehensions, no `lambda`, no `map` or `filter`, and no extra libraries anywhere. I searched all four files.

### 9. The notes are out of date

- `STATUS.md` line 9 says momentum is "not yet built", and lines 28 to 30 list steps 0, 1 and 2 as still to do. All three are done.
- `STATUS.md` does not mention `policy.py` being finished.
- The spec talks about £1,000. The code says dollars (`momentum_bot.py` line 28). The prices are in US dollars, so dollars is right, but the two should agree.

### 10. The ranking is worked out twice

**Where:** `momentum/momentum_bot.py` lines 80 to 81 and lines 99 to 100.

`print_ranking` and `choose_portfolio` each find the month and rank all 24 again. It gives the same answer both times and takes no noticeable time. It just means there are two places to change if the ranking ever changes.

### 11. Python a GCSE student may not have met

None of these are wrong. They are the lines most likely to need explaining.

| Where | What it looks like | What it means |
|---|---|---|
| `momentum_bot.py` line 15 | `sys.path.append(".")` | Adds the current folder to the places Python searches for files to import. |
| `momentum_bot.py` lines 38, 49 | `dates, prices = get_prices(...)` and `return all_prices, shared_dates` | A function handing back two things at once. |
| `momentum_bot.py` line 63 | `ranking.sort(reverse=True)` on a list of lists | Python compares the first item of each small list (the score). If two scores are exactly equal it compares the tickers, and with `reverse=True` the one later in the alphabet comes first. |
| `momentum_bot.py` lines 69, 73 and `prices.py` line 41 | `[:7]` | The first 7 characters. `"2026-11-28"[:7]` is `"2026-11"`. |
| `momentum_bot.py` lines 108 to 110 | `.rjust(2)`, `.ljust(6)` | Pads text with spaces so the columns line up. |
| `policy.py` lines 32 to 33 | `int(biggest_spend // price)` | `//` divides and drops the remainder. `int` turns `1.0` into `1`. |
| `policy.py` line 70 | `return None` | "Nothing": no reason to sell. |
| `prices.py` lines 35 to 36, 79 to 80 | `with open(...) as file:` and `json.load` / `json.dump` | Opens a file, closes it by itself afterwards, and turns saved text into Python lists and dictionaries (or back). |
| `prices.py` line 41 | `"2026-11" < "2026-12"` | Comparing dates as text. It works only because the year comes first and the numbers always have the same number of digits. |
| `prices.py` line 74 | `for date_text in sorted(series):` | Loops through the dictionary's keys in sorted order. |
| `momentum_bot.py` line 54 | "12 months ago to 1 month ago" | From position `month - 12` to `month - 1` is a gap of **11** months, not 12. This is the normal "12-1" way of doing it. The name is just confusing. |

---

## 9. Three questions to test your understanding

Try to answer from the code before you open the answers.

**Question 1.** `calculate_momentum(prices, month)` is called with `month = 20`. Which two positions in the `prices` list does it read? Is the price at position 20 used in the score? What is position 20 used for instead?

**Question 2.** You have $1,000 in cash and hold nothing. A share costs $90. How many shares does `shares_allowed(90, 1000, 1000, 0)` return, and which of the two limits decided it? Now suppose your cash is only $150, but everything you own is still worth $1,000. What does `shares_allowed(90, 150, 1000, 0)` return, and why?

**Question 3.** Today is 3 December 2026. The last three dates in the list are `"2026-10-30"`, `"2026-11-30"` and `"2026-12-02"`. Which date does `find_last_complete_month` choose, and why does it not choose the newest one? What would go wrong if it did?

<details>
<summary>Answers (click to open)</summary>

**Answer 1.** It reads positions 19 and 8: `prices[20 - 1] / prices[20 - 12] - 1`. Position 20 is not used in the score, because the most recent month is skipped on purpose (`SKIP_MONTHS = 1`). Position 20 is used in `choose_portfolio` on line 88 as the price to buy at.

**Answer 2.** First case: **2 shares**. The 20% limit is $200, and `200 // 90` is 2. The cash limit is $1,000 minus the $100 reserve, which is $900, and `900 // 90` is 10. The function returns the smaller, so the 20% limit decided it. Second case: **0 shares**. The 20% limit still says 2, but the cash you can spend is $150 minus the $100 reserve, which is $50, and `50 // 90` is 0. The cash reserve decided it.

**Answer 3.** It chooses `"2026-11-30"`. The newest date starts with `"2026-12"`, which is the month we are in now, so that month has not finished and the function returns the position before it (lines 73 to 74). If it used the December date, the bot would treat two days of December as if they were a whole month. The "1 month back" price would then be November instead of October, so the score would cover the wrong months, and the share counts would be worked out from a price that is still changing.

</details>
