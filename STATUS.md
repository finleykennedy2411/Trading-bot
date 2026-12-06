# Project status — Momentum bot

_Last updated 6 Dec 2026_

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
- **GitHub:** `finleykennedy2411/Trading-bot` (public). Finley also has an older account `Finleyk1124`; use the new one.
- **iPad:** Claude Code connected to the repo. Read, review, edit and run tests; can't run the bot.

## Done

- `prices.py`, `policy.py` (sizing + exits), 24 companies' monthly prices, ranking and this month's top 5.
- **A** Backtest with 0.1% costs vs equal-weight benchmark, and **B** scorecard (`stats.py`, with an S&P 500 column). Built on the iPad on branch `claude/affectionate-fermi-r4p2wr`, plus `CODE_REPORT.md` and the date-mismatch fix (`remove_unfinished_month`). Starting cash is now $10,500 so the 20% cap can afford a share of every company. Merged into `main` on 6 Dec. **Needs running on the PC.**

## Next (SPEC.md has a prompt for each)

- **C** Tests for `policy.py` (iPad or PC)
- **D** Weekly data, backtest the exit rules three ways (PC, 24 API calls)
- **E** Out-of-sample test: 2014–2020 vs 2021+ (PC)
- **F** Timeouts, error handling, logging (iPad or PC)
- **G** Live on Trading 212 practice (PC; needs John's account and key)
- **H** Daily exit check (PC; only if D shows exits help)

## Habits

- After PC work: "commit and push to GitHub". Before running on the PC after iPad work: "pull the latest from GitHub".
- Review iPad changes as a pull request on GitHub before merging.
- Manual mode, not Auto.
