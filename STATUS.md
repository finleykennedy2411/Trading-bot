# Project status — Simple trading bot

_Last updated 28 Nov 2026 (evening)_

## Decisions made

- **Language: Python.** Chosen over the mentors' Node/Next.js suggestion so Finley (15, GCSE Python) can read every line. Next.js can come later.
- **Data: Alpha Vantage, free key.** Free tier gives only 100 days of daily prices, so the bots use **weekly adjusted** (crossover) and **monthly adjusted** (momentum) data — free for 25+ years and split-corrected. 25 calls/day; downloads cached to `prices_*.json`.
- **Strategies:** v2 = moving-average crossover (10/40 weeks), done — see `crossover/trading_bot.py`. v3 = cross-sectional momentum, long-only, spec written in `SPEC.md`, not yet built.
- **Build order (changed 28 Nov):** ranking first → **live on a Trading 212 practice account** → backtest and scorecard after. Finley found the backtest unmotivating (13 trades in 16 years, replaying known prices) and wants something that acts. Momentum rebalances monthly, so it will.
- **Security:** keys in `.env`, read via `os.getenv`, excluded by `.gitignore`. Confirmed not in the GitHub repo. Trading 212 keys will go in the same file. Demo URL hard-coded; refuse to run otherwise.
- **Trading 212 account is 18+**, so the practice account will be John's (Finley's dad).

## Where things live

- **PC (finleys-pc1):** `C:\Users\Finley Kennedy\Documents\trading-bot` — working copy, runs the bot, has the key.
- **GitHub:** `finleykennedy2411/Trading-bot` (public). Finley also has an older account `Finleyk1124` — use the new one.
- **iPad:** Claude Code connected to the repo. Read/edit only; cannot run the bot.
- **Rules for Claude Code:** `CLAUDE.md`. **Plan:** `SPEC.md`.
- **Layout (29 Nov):** shared files (`prices.py`, `policy.py`, saved prices) in the main folder; `crossover/` and `momentum/` hold one bot each. Always run from the main folder: `python crossover/trading_bot.py`, `python momentum/momentum_bot.py`. After this change the iPad needs a "pull the latest from GitHub".

## Results so far

Crossover on AAPL, Jan 2010 – Nov 2026, weekly, 13 trades: strategy ≈ $9,300 vs buy-and-hold ≈ $37,700 from $1,000. Bot sat in cash until Sept 2013 (no cross to trigger a buy) and is late to every turn — both good discussion points.

## Next steps (SPEC.md section 7 has a prompt for each)

0. Split `get_prices`/`keep_prices_from` into `prices.py` with an `interval` parameter and a download-date check
1. Download the 24 companies monthly (~24 of the day's 25 API calls — test with one first)
2. Ranking + `choose_portfolio` → prints this month's top 5
3. **Live:** John opens a Trading 212 practice account + API key (`orders:execute` scope); build `broker.py` + `live_trader.py` with the safety flow (demo-only, once-per-month check, print the plan, type YES, sells then buys, log everything)
4. Backtest vs equal-weight benchmark, chart
5. `stats.py` scorecard (annual return, volatility, Sharpe, max drawdown)
6. Out-of-sample test (2014–2020 vs 2021+)
- Extras: `market_compare.py` (vs SPY), shorting (backtest only)

## Workflow habits

- After editing on the PC: "commit and push to GitHub". Before running on the PC after iPad edits: "pull the latest from GitHub".
- Manual mode, not Auto — Finley reviews every change.
- Explain before changing; one idea per change; simple over clever (see `CLAUDE.md`).
