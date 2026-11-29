# ============================================================
#  SIMPLE TRADING BOT  (paper trading / backtest only)
#
#  What it does:
#    1. Downloads real weekly share prices for one company.
#    2. Works out two moving averages (10-week and 40-week).
#    3. Pretends to trade $1,000 using the "crossover" rule.
#    4. Compares the result to just buying and holding.
#    5. Draws a chart and saves it as crossover/chart.png.
#
#  No real money is used anywhere in this program.
# ============================================================

import csv
import sys
import datetime
import matplotlib
matplotlib.use("Agg")          # draw charts to a file, not a window
import matplotlib.pyplot as plt
sys.path.append(".")      # run this from the main folder, so Python can find prices.py and policy.py there
from prices import get_prices, keep_prices_from
from policy import shares_allowed, stop_loss_hit

# ---------- SETTINGS (change these to experiment) ----------
TICKER = "AAPL"          # the company to trade
STARTING_CASH = 1000     # dollars of pretend money (Apple's prices are in US dollars)
SHORT_WEEKS = 10         # the "fast" moving average
LONG_WEEKS = 40          # the "slow" moving average
START_DATE = "2010-01-01"   # ignore prices before this date
# -----------------------------------------------------------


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
# Returns the trades made, the final value, the buy-and-hold value, and the value at the end of every week.
def run_backtest(dates, prices):
    cash = STARTING_CASH
    shares = 0
    buy_price = 0            # the price we paid for the shares we hold (used by the stop-loss)
    trades = []
    value_dates = []         # the date of each week the strategy ran
    weekly_values = []       # what the cash and shares were worth at the end of that week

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

        # Safety rule: sell if the price has fallen too far below what we paid.
        if shares > 0 and stop_loss_hit(buy_price, price_this_week):
            cash = cash + shares * price_this_week
            trades.append([dates[week], "STOP", shares, price_this_week, round(cash, 2)])
            shares = 0
            action = "HOLD"          # no other trade this week

        if action == "BUY":
            portfolio_value = cash + shares * price_this_week
            positions_held = 0
            if shares > 0:
                positions_held = 1
            shares_to_buy = shares_allowed(price_this_week, cash, portfolio_value, positions_held)
            if shares_to_buy > 0:
                cash = cash - shares_to_buy * price_this_week
                shares = shares + shares_to_buy
                buy_price = price_this_week
                trades.append([dates[week], "BUY", shares_to_buy, price_this_week, round(cash, 2)])

        if action == "SELL" and shares > 0:
            cash = cash + shares * price_this_week
            trades.append([dates[week], "SELL", shares, price_this_week, round(cash, 2)])
            shares = 0

        # Record what everything is worth at the end of this week.
        value_dates.append(dates[week])
        weekly_values.append(cash + shares * price_this_week)

    final_price = prices[-1]
    strategy_value = cash + shares * final_price

    # Buy and hold: buy on the first trading week and never sell.
    start_price = prices[first_week]
    hold_shares = int(STARTING_CASH // start_price)
    hold_leftover = STARTING_CASH - hold_shares * start_price
    hold_value = hold_leftover + hold_shares * final_price

    return trades, strategy_value, hold_value, value_dates, weekly_values


# Returns the percentage change from weeks_back weeks ago to the newest value in the list.
def percent_change(values, weeks_back):
    newest = values[-1]
    older = values[-1 - weeks_back]
    return (newest / older - 1) * 100


# Prints the strategy's % change next to the S&P 500's for the last week, month, year and the whole test.
def compare_with_market(value_dates, weekly_values):
    # SPY is a fund that copies the S&P 500, so its price moves with the index.
    market_dates, market_prices = get_prices("SPY", "weekly")

    # Put SPY's prices in a dictionary so we can look one up by its date.
    market_price_on = {}
    for position in range(len(market_dates)):
        market_price_on[market_dates[position]] = market_prices[position]

    # Get SPY's price on exactly the same weeks as the strategy.
    market_values = []
    for date_text in value_dates:
        if date_text not in market_price_on:
            print("ERROR: no S&P 500 price for", date_text)
            exit()
        market_values.append(market_price_on[date_text])

    # Each period is [name, how many weeks back].
    periods = [
        ["Last week", 1],
        ["Last month (4 weeks)", 4],
        ["Last year (52 weeks)", 52],
        ["Whole test", len(weekly_values) - 1],
    ]

    print()
    print("=== STRATEGY vs S&P 500, up to", value_dates[-1], "===")
    print("Period".ljust(22) + "Strategy".rjust(10) + "S&P 500".rjust(10) + "Difference".rjust(12))
    for period in periods:
        name = period[0]
        weeks_back = period[1]
        strategy_percent = percent_change(weekly_values, weeks_back)
        market_percent = percent_change(market_values, weeks_back)
        difference = strategy_percent - market_percent

        line = name.ljust(22)
        line = line + (str(round(strategy_percent, 1)) + "%").rjust(10)
        line = line + (str(round(market_percent, 1)) + "%").rjust(10)
        line = line + (str(round(difference, 1)) + "%").rjust(12)
        print(line)
    print("(Whole test starts on " + value_dates[0] + ".)")


# Writes every trade to crossover/trades.csv so you can open it in Excel.
def save_trades(trades):
    with open("crossover/trades.csv", "w", newline="") as file:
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

    # One triangle for each trade: green pointing up for BUY, red pointing down for SELL or STOP.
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
    plt.savefig("crossover/chart.png")
    print("Chart saved as crossover/chart.png")


# Ties everything together and prints the results.
def main():
    dates, prices = get_prices(TICKER, "weekly")
    dates, prices = keep_prices_from(dates, prices, START_DATE)
    dates, prices = remove_unfinished_week(dates, prices)
    print("Using", len(prices), "weeks of prices from", dates[0], "to", dates[-1])
    print()

    trades, strategy_value, hold_value, value_dates, weekly_values = run_backtest(dates, prices)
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

    compare_with_market(value_dates, weekly_values)


main()
