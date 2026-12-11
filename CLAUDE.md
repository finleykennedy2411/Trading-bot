# Trading bot — notes for Claude

This is a learning project. The person working on it is a 15-year-old who knows GCSE-level Python.
The goal is understanding every line, not finishing fast.

## Current focus: the momentum bot

All new work is on the momentum bot (`momentum/`, plus the shared files in the main folder).
The crossover bot in `crossover/` is finished (v1, a backtester). Don't change it unless asked.
The plan, with one prompt per step, is in `SPEC.md`. Progress is in `STATUS.md`.

## How to work on this project

- Explain what you're doing and why, in plain English, before and after each change.
- When asked a question, answer it before suggesting any code change.
- Keep changes small. One idea per change.
- If something could be done a "clever" way or a "simple" way, do it the simple way.
- Show each change before applying it.

## Code style (strict)

- Functions only. No classes.
- `for` loops and `if` statements. No list comprehensions, no `lambda`, no `map`/`filter`.
- Full-word variable names: `short_average`, not `sma`.
- A one-sentence comment above every function.
- Only these libraries: `requests`, `python-dotenv`, `matplotlib`, and Python's built-ins.
- Each file does one job: `prices.py` (data), `policy.py` (risk rules), `stats.py` (maths), `broker.py` (Alpaca paper account only), `logger.py` (logging). Don't add files beyond the layout in `SPEC.md`.
- Run everything from the main `trading-bot` folder.

## Fairness in backtests

- The momentum score must only use earlier months' prices (`prices[month - 1]` and older). Trades happen at `prices[month]`.
- Charge 0.1% of the trade value on every buy and sell.

## Security

- API keys live in `.env` and are read with `os.getenv`. Never print them, never put them in code, never suggest committing them.
- `.env` is in `.gitignore`. Keep it there.
- Alpaca: paper account only. `broker.py` must refuse to run unless the base URL contains `paper`.
- Never place an order without printing the plan and waiting for the user to type YES. The one exception is the
  scheduled run (`run_bot.bat`, which uses `--auto`): it may skip YES, but every other check must stay (paper only,
  at most `MAX_TRADES_PER_RUN` orders, once a month, market open).

## What the project does

Ranks 24 large US companies every month by 6-1 momentum (6 months chosen in step E) and holds the top 5,
with a separate risk policy (position caps, cash reserve). The take-profit ceiling and trailing stop were tested
in step D and are not used, because they didn't help. Backtested with costs against benchmarks,
then run on an Alpaca paper account. No real money, ever.
