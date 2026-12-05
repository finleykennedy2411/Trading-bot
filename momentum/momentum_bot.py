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

import sys

sys.path.append(".")      # run this from the main folder, so Python can find prices.py and policy.py there
from prices import get_prices, keep_prices_from, remove_unfinished_month
from policy import shares_allowed

# ---------- SETTINGS (change these to experiment) ----------
TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "INTC", "VZ",
    "JPM", "BAC", "GS", "JNJ", "PFE", "UNH", "XOM", "CVX",
    "WMT", "KO", "PG", "MCD", "DIS", "NKE", "BA", "CAT",
]
LOOKBACK_MONTHS = 12     # how far back the momentum score looks
SKIP_MONTHS = 1          # ignore the most recent month
TOP_N = 5                # how many shares to pick
STARTING_CASH = 10500    # dollars of pretend cash used to work out how many shares to buy
START_DATE = "2013-01-01"   # every company has prices from here, so the lists line up
# -----------------------------------------------------------


# Loads the monthly prices for every ticker into a dictionary, plus the list of dates they share.
def load_all_prices():
    all_prices = {}
    all_dates = {}
    for ticker in TICKERS:
        dates, prices = get_prices(ticker, "monthly")
        dates, prices = remove_unfinished_month(dates, prices)
        dates, prices = keep_prices_from(dates, prices, START_DATE)
        all_prices[ticker] = prices
        all_dates[ticker] = dates

    # The first company sets the dates. Every other company must match them exactly.
    shared_dates = all_dates[TICKERS[0]]
    for ticker in TICKERS:
        if all_dates[ticker] != shared_dates:
            print_date_mismatch(all_dates, shared_dates)
            exit()
    return all_prices, shared_dates


# Prints every company's number of months and last date, with an arrow next to the ones that do not match the first company.
def print_date_mismatch(all_dates, shared_dates):
    print()
    print("ERROR: the companies do not all have the same dates.")
    print("Each company is compared with " + TICKERS[0] + ", the first one in the list.")
    print()
    for ticker in TICKERS:
        dates = all_dates[ticker]
        last_date_text = "(no prices)"
        if len(dates) > 0:
            last_date_text = dates[len(dates) - 1]
        line = "  " + ticker.ljust(6) + str(len(dates)).rjust(4) + " months, last date " + last_date_text
        if dates != shared_dates:
            line = line + "   <-- does not match, delete prices_" + ticker + "_monthly.json"
        print(line)
    print()
    print("Delete the files with an arrow and run this again to download fresh ones.")
    print("If nearly every company has an arrow, " + TICKERS[0] + " is the odd one out: delete its file instead.")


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


# Ranks the shares on the last complete month and returns [ticker, shares_to_buy] for the top TOP_N.
def choose_portfolio(all_prices, dates, cash):
    month = len(dates) - 1        # the last month in the list (load_all_prices already removed the unfinished one)
    ranking = rank_shares(all_prices, month)

    portfolio_value = cash        # nothing is held yet, so the portfolio is just the cash
    positions_held = 0
    chosen = []
    for position in range(TOP_N):
        ticker = ranking[position][1]
        price = all_prices[ticker][month]
        shares_to_buy = shares_allowed(price, cash, portfolio_value, positions_held)
        cash = cash - shares_to_buy * price
        if shares_to_buy > 0:
            positions_held = positions_held + 1
        chosen.append([ticker, shares_to_buy])
    return chosen


# Prints every share's rank, ticker and score, with BUY next to the top TOP_N.
def print_ranking(all_prices, dates):
    month = len(dates) - 1        # the last month in the list (load_all_prices already removed the unfinished one)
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
    print("This month's picks, with $" + str(STARTING_CASH) + " and the policy limits:")
    picks = choose_portfolio(all_prices, dates, STARTING_CASH)
    for pick in picks:
        if pick[1] == 0:
            print("  ", pick[0].ljust(6), "0 shares (the policy does not allow any)")
        else:
            print("  ", pick[0].ljust(6), pick[1], "shares")


main()
