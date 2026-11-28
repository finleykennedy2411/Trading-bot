# ============================================================
#  MOMENTUM BOT  (step 2: scores and ranking)
#
#  The idea: every month, rank 24 companies by how much their
#  share price has gone up over the past year, and pick the top 5.
#
#  So far this file downloads the monthly prices, works out a
#  momentum score for each company, and prints the ranking.
#  It does not trade yet.
# ============================================================

import datetime
from prices import get_prices, keep_prices_from

# ---------- SETTINGS (change these to experiment) ----------
TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "INTC", "VZ",
    "JPM", "BAC", "GS", "JNJ", "PFE", "UNH", "XOM", "CVX",
    "WMT", "KO", "PG", "MCD", "DIS", "NKE", "BA", "CAT",
]
LOOKBACK_MONTHS = 12     # how far back the momentum score looks
SKIP_MONTHS = 1          # ignore the most recent month
TOP_N = 5                # how many shares to pick
START_DATE = "2013-01-01"   # every company has prices from here, so the lists line up
# -----------------------------------------------------------


# Loads the monthly prices for every ticker into a dictionary, plus the list of dates they share.
def load_all_prices():
    all_prices = {}
    shared_dates = []
    for ticker in TICKERS:
        dates, prices = get_prices(ticker, "monthly")
        dates, prices = keep_prices_from(dates, prices, START_DATE)

        # The first company sets the dates. Every other company must match them exactly.
        if len(shared_dates) == 0:
            shared_dates = dates
        if dates != shared_dates:
            print("ERROR: the dates for", ticker, "do not match the other companies.")
            exit()

        all_prices[ticker] = prices
    return all_prices, shared_dates


# Returns one share's momentum score: its change from 12 months back to 1 month back.
def calculate_momentum(prices, month):
    return prices[month - SKIP_MONTHS] / prices[month - LOOKBACK_MONTHS] - 1


# Returns a list of [score, ticker] pairs for the given month, highest score first.
def rank_shares(all_prices, month):
    ranking = []
    for ticker in all_prices:
        score = calculate_momentum(all_prices[ticker], month)
        ranking.append([score, ticker])
    ranking.sort(reverse=True)
    return ranking


# Returns the position of the last month that has completely finished.
def find_last_complete_month(dates):
    this_month_text = datetime.date.today().isoformat()[:7]     # for example "2026-11"
    last_position = len(dates) - 1

    # If the newest price is from the month we are in now, that month is not finished yet.
    if dates[last_position][:7] == this_month_text:
        return last_position - 1
    return last_position


# Ranks the shares on the last complete month and returns the top TOP_N tickers.
def choose_portfolio(all_prices, dates):
    month = find_last_complete_month(dates)
    ranking = rank_shares(all_prices, month)
    chosen_tickers = []
    for position in range(TOP_N):
        chosen_tickers.append(ranking[position][1])
    return chosen_tickers


# Prints every share's rank, ticker and score, with BUY next to the top TOP_N.
def print_ranking(all_prices, dates):
    month = find_last_complete_month(dates)
    ranking = rank_shares(all_prices, month)

    print("Ranking for the month ending", dates[month])
    print("Score = change from", dates[month - LOOKBACK_MONTHS], "to", dates[month - SKIP_MONTHS])
    print()
    for position in range(len(ranking)):
        score = ranking[position][0]
        ticker = ranking[position][1]
        rank_text = str(position + 1).rjust(2)
        score_text = (str(round(score * 100, 1)) + "%").rjust(8)
        line = rank_text + "  " + ticker.ljust(6) + score_text
        if position < TOP_N:
            line = line + "   BUY"
        print(line)


# Loads the prices, prints the ranking, and prints this month's picks.
def main():
    all_prices, dates = load_all_prices()
    print()
    print_ranking(all_prices, dates)
    print()
    print("This month's picks:", choose_portfolio(all_prices, dates))


main()
