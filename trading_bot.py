# ============================================================
#  SIMPLE TRADING BOT  (paper trading / backtest only)
#
#  What it does:
#    1. Downloads real weekly share prices for one company.
#    2. Works out two moving averages (10-week and 40-week).
#    3. Pretends to trade $1,000 using the "crossover" rule.
#    4. Compares the result to just buying and holding.
#    5. Draws a chart and saves it as chart.png.
#
#  No real money is used anywhere in this program.
# ============================================================

import os
import json
import csv
import datetime
import requests
import matplotlib
matplotlib.use("Agg")          # draw charts to a file, not a window
import matplotlib.pyplot as plt
from dotenv import load_dotenv

# ---------- SETTINGS (change these to experiment) ----------
TICKER = "AAPL"          # the company to trade
STARTING_CASH = 1000     # dollars of pretend money (Apple's prices are in US dollars)
SHORT_WEEKS = 10         # the "fast" moving average
LONG_WEEKS = 40          # the "slow" moving average
START_DATE = "2010-01-01"   # ignore prices before this date
# -----------------------------------------------------------


# Downloads weekly closing prices (adjusted for stock splits) from Alpha Vantage.
# Saves them to a file so we don't use up our 25 free calls a day.
def get_prices(ticker):
    cache_file = "prices_" + ticker + ".json"

    # If there is a saved file, reuse it. Delete the file to download fresh prices.
    if os.path.exists(cache_file):
        print("Using saved prices from", cache_file)
        with open(cache_file) as file:
            saved = json.load(file)
        return saved["dates"], saved["prices"]

    print("Downloading prices for", ticker, "...")
    load_dotenv()                                # reads the .env file
    api_key = os.getenv("ALPHA_VANTAGE_KEY")     # never printed, never shared
    if api_key is None:
        print("ERROR: no API key found. Put ALPHA_VANTAGE_KEY=yourkey in a file called .env")
        exit()

    url = "https://www.alphavantage.co/query"
    parameters = {
        "function": "TIME_SERIES_WEEKLY_ADJUSTED",
        "symbol": ticker,
        "apikey": api_key,
    }
    response = requests.get(url, params=parameters)
    data = response.json()

    if "Weekly Adjusted Time Series" not in data:
        print("ERROR: the API did not return prices. It said:")
        print(data)
        exit()

    weekly = data["Weekly Adjusted Time Series"]

    # The API gives newest first. We want oldest first, so sort the dates.
    dates = []
    prices = []
    for date_text in sorted(weekly):
        dates.append(date_text)
        prices.append(float(weekly[date_text]["5. adjusted close"]))

    # Save for next time.
    with open(cache_file, "w") as file:
        json.dump({"dates": dates, "prices": prices}, file)

    return dates, prices


# Returns only the dates and prices that are on or after start_date.
def keep_prices_from(dates, prices, start_date):
    kept_dates = []
    kept_prices = []
    for position in range(len(dates)):
        if dates[position] >= start_date:
            kept_dates.append(dates[position])
            kept_prices.append(prices[position])
    return kept_dates, kept_prices


# Removes the last week if it has not finished yet (a finished week ends on a Friday).
def remove_unfinished_week(dates, prices):
    last_date = datetime.date.fromisoformat(dates[-1])
    if last_date.weekday() != 4:      # weekday() gives Monday as 0 and Friday as 4
        return dates[:-1], prices[:-1]
    return dates, prices


# Returns the average of the last number_of_weeks prices in the list.
def calculate_average(prices, number_of_weeks):
    recent_prices = prices[-number_of_weeks:]
    total = 0
    for price in recent_prices:
        total = total + price
    return total / len(recent_prices)


# Decides BUY, SELL or HOLD by checking if the averages crossed over.
def decide_action(short_last_week, long_last_week, short_this_week, long_this_week):
    if short_last_week <= long_last_week and short_this_week > long_this_week:
        return "BUY"
    if short_last_week >= long_last_week and short_this_week < long_this_week:
        return "SELL"
    return "HOLD"


# Runs the strategy over every week of price history with pretend money.
# Returns the trades made, the final value, and the buy-and-hold value.
def run_backtest(dates, prices):
    cash = STARTING_CASH
    shares = 0
    trades = []

    # We need LONG_WEEKS of history before the first decision,
    # and one extra week so we have a "last week" to compare with.
    first_week = LONG_WEEKS

    for week in range(first_week, len(prices)):
        prices_up_to_last_week = prices[:week]
        prices_up_to_this_week = prices[:week + 1]

        short_last_week = calculate_average(prices_up_to_last_week, SHORT_WEEKS)
        long_last_week = calculate_average(prices_up_to_last_week, LONG_WEEKS)
        short_this_week = calculate_average(prices_up_to_this_week, SHORT_WEEKS)
        long_this_week = calculate_average(prices_up_to_this_week, LONG_WEEKS)

        action = decide_action(short_last_week, long_last_week, short_this_week, long_this_week)
        price_this_week = prices[week]

        if action == "BUY" and cash >= price_this_week:
            shares_to_buy = int(cash // price_this_week)      # whole shares only
            cash = cash - shares_to_buy * price_this_week
            shares = shares + shares_to_buy
            trades.append([dates[week], "BUY", shares_to_buy, price_this_week, round(cash, 2)])

        if action == "SELL" and shares > 0:
            cash = cash + shares * price_this_week
            trades.append([dates[week], "SELL", shares, price_this_week, round(cash, 2)])
            shares = 0

    final_price = prices[-1]
    strategy_value = cash + shares * final_price

    # Buy and hold: buy on the first trading week and never sell.
    start_price = prices[first_week]
    hold_shares = int(STARTING_CASH // start_price)
    hold_leftover = STARTING_CASH - hold_shares * start_price
    hold_value = hold_leftover + hold_shares * final_price

    return trades, strategy_value, hold_value


# Writes every trade to trades.csv so you can open it in Excel.
def save_trades(trades):
    with open("trades.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["date", "action", "shares", "price", "cash_after"])
        for trade in trades:
            writer.writerow(trade)


# Draws the price, both averages, and a triangle for each buy and sell.
def draw_chart(dates, prices, trades):
    # Turn the date text into real dates so the x-axis looks right.
    real_dates = []
    for date_text in dates:
        real_dates.append(datetime.date.fromisoformat(date_text))

    # Work out the averages for every week (None where there isn't enough history).
    short_averages = []
    long_averages = []
    for week in range(len(prices)):
        if week + 1 >= LONG_WEEKS:
            short_averages.append(calculate_average(prices[:week + 1], SHORT_WEEKS))
            long_averages.append(calculate_average(prices[:week + 1], LONG_WEEKS))
        else:
            short_averages.append(None)
            long_averages.append(None)

    plt.figure(figsize=(12, 6))
    plt.plot(real_dates, prices, label="Price", color="black", linewidth=1)
    plt.plot(real_dates, short_averages, label=str(SHORT_WEEKS) + "-week average", color="blue")
    plt.plot(real_dates, long_averages, label=str(LONG_WEEKS) + "-week average", color="orange")

    # One triangle for each trade: green pointing up for BUY, red pointing down for SELL.
    for trade in trades:
        trade_date = datetime.date.fromisoformat(trade[0])
        if trade[1] == "BUY":
            plt.plot(trade_date, trade[3], "g^", markersize=10)
        else:
            plt.plot(trade_date, trade[3], "rv", markersize=10)

    plt.title(TICKER + " — moving average crossover strategy")
    plt.xlabel("Date")
    plt.ylabel("Price ($)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("chart.png")
    print("Chart saved as chart.png")


# Ties everything together and prints the results.
def main():
    dates, prices = get_prices(TICKER)
    dates, prices = keep_prices_from(dates, prices, START_DATE)
    dates, prices = remove_unfinished_week(dates, prices)
    print("Using", len(prices), "weeks of prices from", dates[0], "to", dates[-1])
    print()

    trades, strategy_value, hold_value = run_backtest(dates, prices)
    save_trades(trades)
    draw_chart(dates, prices, trades)

    strategy_profit = strategy_value - STARTING_CASH
    hold_profit = hold_value - STARTING_CASH
    strategy_percent = strategy_profit / STARTING_CASH * 100
    hold_percent = hold_profit / STARTING_CASH * 100

    print()
    print("=== RESULTS for", TICKER, "===")
    print("Starting money:      $" + str(STARTING_CASH))
    print("Number of trades:   ", len(trades))
    print()
    print("Crossover strategy:  $" + str(round(strategy_value, 2)) + "   (" + str(round(strategy_percent, 1)) + "%)")
    print("Buy and hold:        $" + str(round(hold_value, 2)) + "   (" + str(round(hold_percent, 1)) + "%)")
    print()
    if strategy_value > hold_value:
        print("The strategy BEAT buy-and-hold.")
    else:
        print("The strategy LOST to buy-and-hold. (This is normal — most simple strategies do.)")


main()
