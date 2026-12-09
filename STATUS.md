# Project status — Momentum bot

_Last updated 9 Dec 2026_

## Focus

The **momentum bot** is the project now. The crossover bot (`crossover/`) is finished as v1, a backtester, and isn't changed any more. Its result: AAPL 2010–2026, 13 trades, strategy ≈ $9,300 vs buy-and-hold ≈ $37,700 from $1,000.

## Decisions

- **Python**, not Node/Next.js, so Finley (15, GCSE Python) can read every line.
- **Data:** Alpha Vantage free key, monthly adjusted prices (weekly for step D), 25 calls/day, cached.
- **Strategy:** 12-1 momentum, 24 US large caps, top 5, monthly rebalance, long-only.
- **Policy:** max 20% per share, 10% cash reserve, max 5 positions, 50% take-profit ceiling, 15% trailing stop, max 10 orders per run.
- **Live:** Trading 212 practice account in John's name (18+), only after the backtest, scorecard and tests.
- **Security:** keys in `.env`, never committed; practice URL only; type YES before any order.

## Where things live

- **PC (finleys-pc1):** `C:\Users\Finley Kennedy\Documents\trading-bot`. Runs the bot; has the key and price files.
- **GitHub:** `finleykennedy2411/Trading-bot` (public). Finley also has an older account `Finleyk1124`; use the new one. Only `main` is left: the 10 old branches were deleted on 9 Dec after their work was merged. Each one's changes can still be seen, and the branch restored, from its pull request.
- **iPad:** Claude Code connected to the repo. Read, review, edit and run tests; can't run the bot.

## Done

- `prices.py`, `policy.py` (sizing + exits), 24 companies' monthly prices, ranking and this month's top 5.
- **A** Backtest with 0.1% costs vs equal-weight benchmark, and **B** scorecard (`stats.py`, with an S&P 500 column). Built on the iPad on branch `claude/affectionate-fermi-r4p2wr` (since deleted), plus `CODE_REPORT.md` and the date-mismatch fix (`remove_unfinished_month`). Starting cash is now $10,500 so the 20% cap can afford a share of every company. Merged into `main` on 6 Dec. Run on the PC: full backtest and scorecard, 2014 to November 2026, 12-month top 5.
- **C** Tests for `policy.py`: `tests/test_policy.py`, 21 tests, all pass. Merged into `main` on 6 Dec.
- **F** Safe to run on its own: 30-second download timeout, a plain message when a download fails (never showing the API key), exit code 1 on any error (bot and tests), and every error logged with the date and time to `momentum/bot_log.txt` (kept off GitHub). Merged into `main` on 7 Dec.
- **E** part 1, the honest test on 2014–2020: run on the PC 9 Dec. **6 months chosen** by the rule below. Results below.
- **E** part 2: 6 months, top 5, run once on the hidden years (Jan 2021 to Nov 2026) on the PC 9 Dec. Results below. **Step E is done.** The bot now uses the 6-month score for this month's picks.
- **D** Exit rules on weekly prices, 2014–2020: run on the PC 9 Dec. **No exits** chosen by the rule below, so **step H is skipped**. Results below.

## Step E: decision rule (fixed before seeing the 2014–2020 results)

- **Top 5 chosen.** Top 3 dropped: the 20% cap means it can only ever have about 60% of the money invested.
- **6 vs 12 months:** choose using only the 2014–2020 scorecard. Higher Sharpe ratio wins; if the two are within 0.1, keep 12 months.
- **Disclosure for the write-up:** before choosing, I had already seen the full 2014 to November 2026 backtest and scorecard for 12-month, top 5. So if 12 months is chosen, its 2021-onwards result is not truly hidden; if 6 months is chosen, its 2021-onwards result is.

## Step D: decision rule (fixed before seeing the results)

Compare "floor only" and "floor + ceiling" against "no exits", on 2014–2020.

- **An exit version passes** only if its Sharpe ratio is at least 0.1 higher than "no exits" **and** its max drawdown is smaller.
- **Neither passes:** keep no exits. Step H is skipped.
- **Both pass:** keep floor only, unless floor + ceiling beats it by the same test (Sharpe at least 0.1 higher and a smaller max drawdown).
- **Disclosure:** no step D results had been seen when this rule was written (9 Dec 2026).

## Results (run on the PC, 9 Dec)

All four step E checks passed. Check (d): this month's ranking is unchanged (XOM 64.7%, INTC 62.1%, CVX 60.2%, JNJ 34.2%, KO 32.1%).

**Step E part 1: 6 vs 12 months, top 5, monthly, Jan 2014 to Dec 2020, from $10,500**

|  | 6m, top 5 | 12m, top 5 | Equal-weight 24 | S&P 500 |
|---|---|---|---|---|
| Final value | $51,876 | $55,022 | $47,489 | |
| Trades / costs | 261 / $918 | 179 / $708 | 24 / $11 | |
| Annual return | 26.0% | 27.1% | 24.4% | 13.5% |
| Volatility | 17.0% | 21.4% | 16.5% | 14.0% |
| Sharpe ratio | **1.45** | 1.24 | 1.42 | 0.98 |
| Max drawdown | 21.0% | 31.5% | 22.4% | 19.4% |

- **Decision: 6 months.** Sharpe 1.45 vs 1.24, a gap of 0.21, more than the 0.1 margin.
- 12 months made more money, but with more ups and downs and a much bigger worst fall. The rule judges return for the risk taken.
- Because 6 months was chosen, its 2021-onwards result has not been seen: part 2 is a truly hidden test.
- Worth saying in the write-up: equal-weight 24 (do nothing) had a Sharpe of 1.42, almost as good, for $11 of costs instead of $918.

**Step D: exit rules, weekly, top 5, re-ranked every 4 weeks, Jan 2014 to Dec 2020, from $10,500**

|  | No exits | Floor only | Floor + ceiling | Equal-weight 24 | S&P 500 |
|---|---|---|---|---|---|
| Final value | $72,041 | $54,621 | $44,580 | $46,588 | |
| Trades / costs | 192 / $716 | 239 / $793 | 267 / $957 | 24 / $11 | |
| Sales by floor / ceiling | 0 / 0 | 20 / 0 | 22 / 10 | | |
| Annual return | 32.5% | 27.3% | 23.6% | 24.6% | 13.5% |
| Volatility | 21.2% | 17.6% | 15.9% | 17.9% | 15.1% |
| Sharpe ratio | 1.45 | 1.47 | 1.42 | 1.33 | 0.92 |
| Max drawdown | 23.8% | 21.8% | 24.0% | 23.3% | 21.0% |

- **Decision: no exits. Step H is skipped.** Floor only: Sharpe only 0.02 higher (needed 0.1). Floor + ceiling: lower Sharpe and a bigger drawdown.
- The ceiling sold winners at +50% and finished below equal-weight 24, as SPEC.md warned it might.
- **Not a decision:** weekly no-exits returned more than the monthly versions. It was not one of the options the step E rule compared, so switching to it now would be choosing after seeing results. Noted as an idea to test properly another time.
- `SPEC.md` and `CLAUDE.md` still describe the take-profit ceiling and trailing stop as part of the plan. To update later.

**Step E part 2: the hidden years. 6m, top 5, monthly, from $10,500 each time**

|  | 6m, top 5, 2014–2020 | 6m, top 5, 2021–Nov 2026 | Equal-weight 24, 2021+ | S&P 500, 2021+ |
|---|---|---|---|---|
| Final value | $51,876 | $27,319 | $26,485 | |
| Trades / costs | 261 / $918 | 257 / $897 | 24 / $11 | |
| Annual return | 26.0% | 17.8% | 17.2% | 13.9% |
| Volatility | 17.0% | 22.4% | 16.1% | 14.9% |
| Sharpe ratio | 1.45 | **0.84** | 1.07 | 0.95 |
| Max drawdown | 21.0% | 20.9% | 22.7% | 23.9% |

- **The honest result:** on the hidden years the Sharpe ratio fell from 1.45 to 0.84, the lowest of the three. Momentum made slightly more than doing nothing (17.8% vs 17.2% a year) but with much bigger ups and downs, and $897 of costs against $11.
- This is what SPEC.md predicted: a setting chosen on one period usually does worse on the next. Showing it is the point of step E.
- **Not changed because of this result.** Changing a setting now would make 2021 onwards part of the tuning, with no hidden years left to check against.
- This month's picks on the 6-month score: CVX, XOM, JNJ, KO, PFE.

## Next (SPEC.md has a prompt for each)

- Update `CODE_REPORT.md` (what `main` runs now), and `SPEC.md` / `CLAUDE.md` (no exits; 6-month score).
- **G** Live on Trading 212 practice (PC; needs John's account and key)
- ~~**H** Daily exit check~~ Skipped: step D showed the exits don't help.

## Habits

- After PC work: "commit and push to GitHub". Before running on the PC after iPad work: "pull the latest from GitHub".
- Review iPad changes as a pull request on GitHub before merging.
- Manual mode, not Auto.
