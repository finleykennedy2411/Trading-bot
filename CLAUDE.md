# Trading bot — notes for Claude

This is a learning project. The person working on it is a 15-year-old who knows GCSE-level Python.
The goal is understanding every line, not finishing fast.

## How to work on this project

- Explain what you're doing and why, in plain English, before and after each change.
- When asked a question, answer it before suggesting any code change.
- Keep changes small. One idea per change.
- If something could be done a "clever" way or a "simple" way, do it the simple way.

## Code style (strict)

- Functions only. No classes.
- `for` loops and `if` statements. No list comprehensions, no `lambda`, no `map`/`filter`.
- Full-word variable names: `short_average`, not `sma`.
- A one-sentence comment above every function.
- Only these libraries: `requests`, `python-dotenv`, `matplotlib`, and Python's built-ins.
- Each file does one job: `prices.py` (data), `broker.py` (Trading 212 only), `stats.py` (maths), and one file per strategy. Don't add files beyond the layout in `SPEC.md`.

## Security

- The API key lives in `.env` and is read with `os.getenv`. Never print it, never put it in code, never suggest committing it.
- `.env` is in `.gitignore`. Keep it there.

## What the project does

Downloads daily share prices from Alpha Vantage, runs a moving-average crossover strategy
over them with £1,000 of pretend money, compares the result to buy-and-hold, and draws a chart.
Paper trading only — no real money, ever.
