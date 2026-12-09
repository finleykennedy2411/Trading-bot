# ============================================================
#  MOMENTUM BOT  (ranking, backtests and experiments)
#
#  The idea: every month, rank 24 companies by how much their
#  share price has gone up over the past year, and pick the top 5.
#
#  This file downloads the prices, works out a momentum score for
#  each company, and prints the ranking and this month's picks.
#  Then it runs the honest test (step E part 2): the chosen setting
#  (6-month score, top 5) with pretend money on 2014 to 2020, and
#  once more on 2021 onwards, compared with buying all 24 and
#  waiting, and with the S&P 500. Chart saved as
#  momentum/momentum_chart.png. No real orders are sent.
#
#  The step E and step D experiments are kept in this file as the
#  record of how the settings were chosen, but no longer run.
# ============================================================

import sys          # sys.exit(1) stops the program and tells the computer it failed (0 would mean it worked)
import math
import datetime
import matplotlib
matplotlib.use("Agg")          # draw charts to a file, not a window
import matplotlib.pyplot as plt

sys.path.append(".")      # run this from the main folder, so Python can find prices.py and policy.py there
from prices import get_prices, keep_prices_from, keep_prices_until, remove_unfinished_month
from policy import shares_allowed, trailing_stop_hit, exit_reason
from stats import average, standard_deviation, sharpe_ratio, max_drawdown, monthly_returns, annual_return
from logger import log

# ---------- SETTINGS (change these to experiment) ----------
TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "INTC", "VZ",
    "JPM", "BAC", "GS", "JNJ", "PFE", "UNH", "XOM", "CVX",
    "WMT", "KO", "PG", "MCD", "DIS", "NKE", "BA", "CAT",
]
LOOKBACK_MONTHS = 6      # how far back the momentum score looks (6 chosen in step E; see STATUS.md)
SKIP_MONTHS = 1          # ignore the most recent month
TOP_N = 5                # how many shares to pick
STARTING_CASH = 10500    # dollars of pretend cash used to work out how many shares to buy
START_DATE = "2013-01-01"   # every company has prices from here, so the lists line up
BACKTEST_START_DATE = "2014-01-01"   # the backtest's first trade (the scores need a year of prices before it)
TRADE_COST_PERCENT = 0.1    # every buy and every sell costs 0.1% of the money that changed hands

# The honest test (step E): settings are tried on 2014 to 2020 only. 2021 onwards stays hidden
# until one setting has been chosen, so the final result cannot have been tuned to fit it.
EXPERIMENT_END_DATE = "2020-12-31"
EXPERIMENT_LOOKBACKS = [6, 12]      # months of history in the momentum score
EXPERIMENT_TOP_COUNTS = [5]         # how many shares to hold (top 5 chosen; top 3 left out)
HIDDEN_START_DATE = "2021-01-01"    # step E part 2: the chosen setting is run once from here to now

# Step D: do the exit rules help? Tested on weekly prices, 2014 to 2020 only (like step E),
# because monthly prices cannot see a share falling 20% in the middle of a month.
LOOKBACK_WEEKS = 52     # the weekly score looks 52 weeks back...
SKIP_WEEKS = 4          # ...to 4 weeks back (the weekly version of the 12-1 score)
REBALANCE_WEEKS = 4     # re-rank and rebalance every 4 weeks; the exits are checked every week
EXIT_RULES = ["no exits", "floor only", "floor + ceiling"]   # the three versions to compare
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
            print_date_mismatch(all_dates, shared_dates, "monthly")
            sys.exit(1)
    return all_prices, shared_dates


# Loads the weekly prices for every ticker from START_DATE to EXPERIMENT_END_DATE, plus the list of dates they share.
def load_all_weekly_prices():
    all_prices = {}
    all_dates = {}
    for ticker in TICKERS:
        dates, prices = get_prices(ticker, "weekly")
        dates, prices = keep_prices_from(dates, prices, START_DATE)
        # Cutting at the end date also removes this week, which has not finished yet,
        # so files downloaded on different days still have the same dates.
        dates, prices = keep_prices_until(dates, prices, EXPERIMENT_END_DATE)
        all_prices[ticker] = prices
        all_dates[ticker] = dates

    # The first company sets the dates. Every other company must match them exactly.
    shared_dates = all_dates[TICKERS[0]]
    for ticker in TICKERS:
        if all_dates[ticker] != shared_dates:
            print_date_mismatch(all_dates, shared_dates, "weekly")
            sys.exit(1)
    return all_prices, shared_dates


# Prints every company's number of months and last date, with an arrow next to the ones that do not match the first company.
def print_date_mismatch(all_dates, shared_dates, interval):
    print()
    log("ERROR: the companies do not all have the same dates.")
    print("Each company is compared with " + TICKERS[0] + ", the first one in the list.")
    print()
    for ticker in TICKERS:
        dates = all_dates[ticker]
        last_date_text = "(no prices)"
        if len(dates) > 0:
            last_date_text = dates[len(dates) - 1]
        line = "  " + ticker.ljust(6) + str(len(dates)).rjust(4) + " prices, last date " + last_date_text
        # Only the companies that do not match go into the log; the full table is just printed.
        if dates != shared_dates:
            line = line + "   <-- does not match, delete prices_" + ticker + "_" + interval + ".json"
            log(line)
        else:
            print(line)
    print()
    print("Delete the files with an arrow and run this again to download fresh ones.")
    print("If nearly every company has an arrow, " + TICKERS[0] + " is the odd one out: delete its file instead.")


# Returns one share's momentum score: its change from lookback_months back to 1 month back.
def calculate_momentum(prices, month, lookback_months):
    return prices[month - SKIP_MONTHS] / prices[month - lookback_months] - 1


# Returns a list of [score, ticker] pairs for the given month, highest score first.
def rank_shares(all_prices, month, lookback_months):
    ranking = []
    for ticker in all_prices:
        score = calculate_momentum(all_prices[ticker], month, lookback_months)
        ranking.append([score, ticker])
    ranking.sort(reverse=True)
    return ranking


# Ranks the shares on the last complete month and returns [ticker, shares_to_buy] for the top TOP_N.
def choose_portfolio(all_prices, dates, cash):
    month = len(dates) - 1        # the last month in the list (load_all_prices already removed the unfinished one)
    ranking = rank_shares(all_prices, month, LOOKBACK_MONTHS)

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
    ranking = rank_shares(all_prices, month, LOOKBACK_MONTHS)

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


# Returns the position of the first month on or after start_date.
def find_first_backtest_month(dates, lookback_months, start_date):
    for month in range(len(dates)):
        if dates[month] >= start_date:
            # The score looks lookback_months back. Without this check Python would
            # quietly count backwards from the END of the list and give a wrong score.
            if month < lookback_months:
                log("ERROR: not enough prices before " + start_date + " to work out a score.")
                sys.exit(1)
            return month
    log("ERROR: there are no prices on or after " + start_date)
    sys.exit(1)


# Returns the position of the last month on or before end_date.
def find_last_backtest_month(dates, end_date):
    last_month = -1
    for month in range(len(dates)):
        if dates[month] <= end_date:
            last_month = month
    if last_month == -1:
        log("ERROR: there are no prices on or before " + end_date)
        sys.exit(1)
    return last_month


# Returns the cost of one trade: TRADE_COST_PERCENT of the money that changed hands.
def trade_cost(trade_value):
    return trade_value * TRADE_COST_PERCENT / 100


# Returns what the cash plus every share held is worth at the given month's prices.
def portfolio_worth(cash, holdings, all_prices, month):
    worth = cash
    for ticker in holdings:
        worth = worth + holdings[ticker] * all_prices[ticker][month]
    return worth


# Returns the top_count tickers with the highest momentum scores for the given month.
def top_tickers(all_prices, month, lookback_months, top_count):
    ranking = rank_shares(all_prices, month, lookback_months)
    targets = []
    for position in range(top_count):
        targets.append(ranking[position][1])
    return targets


# Replays the strategy month by month from start_date to end_date and returns the dates, values, trades and costs.
def run_backtest(all_prices, dates, lookback_months, top_count, start_date, end_date):
    first_month = find_first_backtest_month(dates, lookback_months, start_date)
    last_month = find_last_backtest_month(dates, end_date)

    cash = STARTING_CASH
    holdings = {}            # ticker -> number of shares held
    number_of_trades = 0
    total_costs = 0
    value_dates = []
    values = []

    for month in range(first_month, last_month + 1):
        # The ranking only uses prices from BEFORE this month, so it cannot see the future.
        targets = top_tickers(all_prices, month, lookback_months, top_count)

        # Make the list of what to sell first, because Python does not let us
        # remove things from a dictionary while we are looping through it.
        tickers_to_sell = []
        for ticker in holdings:
            if ticker not in targets:
                tickers_to_sell.append(ticker)

        # Sells first, so the money is there for the buys.
        for ticker in tickers_to_sell:
            sale_value = holdings[ticker] * all_prices[ticker][month]
            cost = trade_cost(sale_value)
            cash = cash + sale_value - cost
            total_costs = total_costs + cost
            number_of_trades = number_of_trades + 1
            del holdings[ticker]

        # Then buy the targets we do not hold, best score first.
        for ticker in targets:
            if ticker not in holdings:
                price = all_prices[ticker][month]
                worth = portfolio_worth(cash, holdings, all_prices, month)
                shares_to_buy = shares_allowed(price, cash, worth, len(holdings))
                if shares_to_buy > 0:
                    buy_value = shares_to_buy * price
                    cost = trade_cost(buy_value)
                    cash = cash - buy_value - cost
                    total_costs = total_costs + cost
                    number_of_trades = number_of_trades + 1
                    holdings[ticker] = shares_to_buy

        value_dates.append(dates[month])
        values.append(portfolio_worth(cash, holdings, all_prices, month))

    return value_dates, values, number_of_trades, total_costs


# Buys an equal amount of every ticker on start_date, never trades again, and returns the same four things.
def run_benchmark(all_prices, dates, start_date, end_date):
    first_month = find_first_backtest_month(dates, LOOKBACK_MONTHS, start_date)
    last_month = find_last_backtest_month(dates, end_date)

    money_per_ticker = STARTING_CASH / len(all_prices)
    holdings = {}            # ticker -> number of shares held (parts of a share are allowed here)
    number_of_trades = 0
    total_costs = 0

    for ticker in all_prices:
        cost = trade_cost(money_per_ticker)
        holdings[ticker] = (money_per_ticker - cost) / all_prices[ticker][first_month]
        total_costs = total_costs + cost
        number_of_trades = number_of_trades + 1

    value_dates = []
    values = []
    for month in range(first_month, last_month + 1):
        value_dates.append(dates[month])
        values.append(portfolio_worth(0, holdings, all_prices, month))

    return value_dates, values, number_of_trades, total_costs


# Prints one line of the results table.
def print_result_line(name, final_value, number_of_trades, total_costs):
    value_text = ("$" + format(final_value, ",.2f")).rjust(14)
    trades_text = str(number_of_trades).rjust(8)
    costs_text = ("$" + format(total_costs, ",.2f")).rjust(12)
    print(name.ljust(22) + value_text + trades_text + costs_text)


# Draws the strategy and the benchmark as two lines and saves the chart to a file.
def draw_chart(value_dates, strategy_values, benchmark_values):
    # Turn the date text into real dates so the x-axis looks right.
    real_dates = []
    for date_text in value_dates:
        real_dates.append(datetime.date.fromisoformat(date_text))

    plt.figure(figsize=(12, 6))
    plt.plot(real_dates, strategy_values, label="Momentum, top " + str(TOP_N), color="blue")
    plt.plot(real_dates, benchmark_values, label="Buy and hold all " + str(len(TICKERS)), color="orange")
    plt.title("Momentum strategy against buy and hold, starting with $" + format(STARTING_CASH, ","))
    plt.xlabel("Date")
    plt.ylabel("Portfolio value ($)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("momentum/momentum_chart.png")
    print("Chart saved as momentum/momentum_chart.png")


# Returns SPY's price on each of the backtest dates (SPY is a fund that follows the S&P 500).
def load_market_values(value_dates, interval):
    market_dates, market_prices = get_prices("SPY", interval)
    market_dates, market_prices = remove_unfinished_month(market_dates, market_prices)

    # Put SPY's prices in a dictionary so we can look one up by its date.
    market_price_on = {}
    for position in range(len(market_dates)):
        market_price_on[market_dates[position]] = market_prices[position]

    # Get SPY's price on exactly the same months as the backtest.
    market_values = []
    for date_text in value_dates:
        if date_text not in market_price_on:
            log("ERROR: no S&P 500 (SPY) price for " + date_text + " - delete prices_SPY_" + interval + ".json and run again.")
            sys.exit(1)
        market_values.append(market_price_on[date_text])
    return market_values


# Prints annual return, volatility, Sharpe ratio and max drawdown for each list of monthly values, side by side.
def print_scorecard(value_dates, names, all_values):
    # Work out the four numbers for each column first.
    annual_returns = []
    volatilities = []
    sharpe_ratios = []
    drawdowns = []
    for values in all_values:
        returns = monthly_returns(values)
        annual_returns.append(annual_return(values))
        volatilities.append(standard_deviation(returns) * math.sqrt(12))   # monthly spread scaled up to a year
        sharpe_ratios.append(sharpe_ratio(returns))
        drawdowns.append(max_drawdown(values))

    print()
    print("Scorecard, monthly, from", value_dates[0], "to", value_dates[len(value_dates) - 1])
    header = "".ljust(20)
    for name in names:
        header = header + name.rjust(16)
    print(header)
    print_scorecard_row("Annual return", annual_returns, True)
    print_scorecard_row("Volatility", volatilities, True)
    print_scorecard_row("Sharpe ratio", sharpe_ratios, False)
    print_scorecard_row("Max drawdown", drawdowns, True)


# Prints one row of the scorecard, as percentages or as plain numbers.
def print_scorecard_row(label, numbers, as_percent):
    line = label.ljust(20)
    for number in numbers:
        if as_percent:
            text = format(number * 100, ".1f") + "%"      # always 1 decimal place, like 12.0%
        else:
            text = format(number, ".2f")                  # always 2 decimal places, like 1.80
        line = line + text.rjust(16)
    print(line)


# Runs every lookback and top count on 2014 to 2020 only, and prints the results and one scorecard for them all.
def run_experiments(all_prices, dates):
    names = []
    all_values = []
    results = []             # each item is [name, final value, trades, costs]
    chart_values = []        # the current setting's values, for the chart

    for lookback_months in EXPERIMENT_LOOKBACKS:
        for top_count in EXPERIMENT_TOP_COUNTS:
            value_dates, values, trades, costs = run_backtest(all_prices, dates, lookback_months, top_count,
                                                              BACKTEST_START_DATE, EXPERIMENT_END_DATE)
            name = str(lookback_months) + "m, top " + str(top_count)
            names.append(name)
            all_values.append(values)
            results.append([name, values[len(values) - 1], trades, costs])
            if lookback_months == LOOKBACK_MONTHS and top_count == TOP_N:
                chart_values = values

    # The two benchmarks, over exactly the same months.
    value_dates, benchmark_values, benchmark_trades, benchmark_costs = run_benchmark(
        all_prices, dates, BACKTEST_START_DATE, EXPERIMENT_END_DATE)
    names.append("Equal-weight " + str(len(TICKERS)))
    all_values.append(benchmark_values)
    results.append([names[len(names) - 1], benchmark_values[len(benchmark_values) - 1], benchmark_trades, benchmark_costs])

    market_values = load_market_values(value_dates, "monthly")
    names.append("S&P 500")
    all_values.append(market_values)

    print()
    print("EXPERIMENT: 2014 to 2020 only. 2021 onwards is not used here.")
    print("\"6m, top 5\" means a 6-month lookback, holding the top 5.")
    print()
    print("Backtest from", value_dates[0], "to", value_dates[len(value_dates) - 1], "starting with $" + format(STARTING_CASH, ","))
    print("".ljust(22) + "Final value".rjust(14) + "Trades".rjust(8) + "Costs paid".rjust(12))
    for result in results:
        print_result_line(result[0], result[1], result[2], result[3])

    print_scorecard(value_dates, names, all_values)
    print()
    draw_chart(value_dates, chart_values, benchmark_values)


# Returns one share's weekly momentum score: its change from LOOKBACK_WEEKS back to SKIP_WEEKS back.
def calculate_weekly_momentum(prices, week):
    return prices[week - SKIP_WEEKS] / prices[week - LOOKBACK_WEEKS] - 1


# Returns the TOP_N tickers with the highest weekly momentum scores for the given week.
def top_weekly_tickers(all_prices, week):
    ranking = []
    for ticker in all_prices:
        ranking.append([calculate_weekly_momentum(all_prices[ticker], week), ticker])
    ranking.sort(reverse=True)
    targets = []
    for position in range(TOP_N):
        targets.append(ranking[position][1])
    return targets


# Replays the strategy week by week with the given exit rule and returns the dates, values, trades, costs and sales caused by each rule.
def run_weekly_backtest(all_prices, dates, exit_rule):
    # These two functions count positions in a list, so they work for weeks as well as months.
    first_week = find_first_backtest_month(dates, LOOKBACK_WEEKS, BACKTEST_START_DATE)
    last_week = find_last_backtest_month(dates, EXPERIMENT_END_DATE)

    cash = STARTING_CASH
    holdings = {}            # ticker -> number of shares held
    buy_prices = {}          # ticker -> the price we paid (for the ceiling)
    highest_prices = {}      # ticker -> the highest price since we bought it (for the floor)
    number_of_trades = 0
    total_costs = 0
    exit_sales = {"TRAILING STOP": 0, "TAKE PROFIT": 0}
    value_dates = []
    values = []

    for week in range(first_week, last_week + 1):
        # ---- every REBALANCE_WEEKS weeks: re-rank, sell the drop-outs, buy the new entries ----
        if (week - first_week) % REBALANCE_WEEKS == 0:
            # The ranking only uses prices from SKIP_WEEKS or more weeks ago, so it cannot see the future.
            targets = top_weekly_tickers(all_prices, week)

            tickers_to_sell = []
            for ticker in holdings:
                if ticker not in targets:
                    tickers_to_sell.append(ticker)
            for ticker in tickers_to_sell:
                sale_value = holdings[ticker] * all_prices[ticker][week]
                cost = trade_cost(sale_value)
                cash = cash + sale_value - cost
                total_costs = total_costs + cost
                number_of_trades = number_of_trades + 1
                del holdings[ticker]

            for ticker in targets:
                if ticker not in holdings:
                    price = all_prices[ticker][week]
                    worth = portfolio_worth(cash, holdings, all_prices, week)
                    shares_to_buy = shares_allowed(price, cash, worth, len(holdings))
                    if shares_to_buy > 0:
                        buy_value = shares_to_buy * price
                        cost = trade_cost(buy_value)
                        cash = cash - buy_value - cost
                        total_costs = total_costs + cost
                        number_of_trades = number_of_trades + 1
                        holdings[ticker] = shares_to_buy
                        buy_prices[ticker] = price
                        highest_prices[ticker] = price      # a new buy starts with a fresh peak

        # ---- every week: check the exit rule for each holding ----
        # Done after the rebalance, so a share is never sold and bought back in the same week.
        # After an exit the money stays as cash until the next rebalance.
        if exit_rule != "no exits":
            tickers_to_exit = []
            for ticker in holdings:
                price = all_prices[ticker][week]
                if price > highest_prices[ticker]:
                    highest_prices[ticker] = price
                reason = None
                if exit_rule == "floor only":
                    if trailing_stop_hit(highest_prices[ticker], price):
                        reason = "TRAILING STOP"
                if exit_rule == "floor + ceiling":
                    reason = exit_reason(buy_prices[ticker], highest_prices[ticker], price)
                if reason != None:
                    tickers_to_exit.append([ticker, reason])

            for item in tickers_to_exit:
                ticker = item[0]
                sale_value = holdings[ticker] * all_prices[ticker][week]
                cost = trade_cost(sale_value)
                cash = cash + sale_value - cost
                total_costs = total_costs + cost
                number_of_trades = number_of_trades + 1
                exit_sales[item[1]] = exit_sales[item[1]] + 1
                del holdings[ticker]

        value_dates.append(dates[week])
        values.append(portfolio_worth(cash, holdings, all_prices, week))

    return value_dates, values, number_of_trades, total_costs, exit_sales


# Keeps only the last value of each calendar month, so weekly results can use the monthly scorecard maths.
def month_end_values(value_dates, values):
    kept_dates = []
    kept_values = []
    for position in range(len(value_dates)):
        is_last = position == len(value_dates) - 1
        # The last week of a month is the one where the next week's date is in a different month.
        if is_last or value_dates[position + 1][:7] != value_dates[position][:7]:
            kept_dates.append(value_dates[position])
            kept_values.append(values[position])
    return kept_dates, kept_values


# Runs the weekly backtest three ways (no exits, floor only, floor + ceiling) on 2014 to 2020 and prints the results and one scorecard.
def run_exit_experiment():
    all_prices, dates = load_all_weekly_prices()

    names = []
    all_values = []
    results = []             # each item is [name, final value, trades, costs]
    exit_counts = []         # each item is [name, trailing-stop sales, take-profit sales]

    for exit_rule in EXIT_RULES:
        value_dates, values, trades, costs, exit_sales = run_weekly_backtest(all_prices, dates, exit_rule)
        names.append(exit_rule)
        month_dates, month_values = month_end_values(value_dates, values)
        all_values.append(month_values)
        results.append([exit_rule, values[len(values) - 1], trades, costs])
        exit_counts.append([exit_rule, exit_sales["TRAILING STOP"], exit_sales["TAKE PROFIT"]])

    # The two benchmarks, over exactly the same weeks.
    value_dates, benchmark_values, benchmark_trades, benchmark_costs = run_benchmark(
        all_prices, dates, BACKTEST_START_DATE, EXPERIMENT_END_DATE)
    names.append("Equal-weight " + str(len(TICKERS)))
    month_dates, month_values = month_end_values(value_dates, benchmark_values)
    all_values.append(month_values)
    results.append([names[len(names) - 1], benchmark_values[len(benchmark_values) - 1], benchmark_trades, benchmark_costs])

    names.append("S&P 500")
    all_values.append(load_market_values(month_dates, "weekly"))

    print()
    print("EXIT RULES (step D): weekly prices, 2014 to 2020 only. 2021 onwards is not used here.")
    print("Re-ranked every " + str(REBALANCE_WEEKS) + " weeks, exits checked every week, top " + str(TOP_N) + ".")
    print()
    print("Backtest from", value_dates[0], "to", value_dates[len(value_dates) - 1], "starting with $" + format(STARTING_CASH, ","))
    print("".ljust(22) + "Final value".rjust(14) + "Trades".rjust(8) + "Costs paid".rjust(12))
    for result in results:
        print_result_line(result[0], result[1], result[2], result[3])

    print()
    print("Sales caused by the exit rules".ljust(34) + "Floor".rjust(8) + "Ceiling".rjust(10))
    for item in exit_counts:
        print(item[0].ljust(34) + str(item[1]).rjust(8) + str(item[2]).rjust(10))

    # The scorecard uses the last week of each month, so it matches the monthly scorecards.
    print_scorecard(month_dates, names, all_values)


# Runs the chosen setting and the benchmarks over one period, prints the results and scorecard, and returns them.
def run_one_period(all_prices, dates, start_date, end_date):
    name = str(LOOKBACK_MONTHS) + "m, top " + str(TOP_N)
    value_dates, values, trades, costs = run_backtest(all_prices, dates, LOOKBACK_MONTHS, TOP_N, start_date, end_date)
    value_dates, benchmark_values, benchmark_trades, benchmark_costs = run_benchmark(
        all_prices, dates, start_date, end_date)
    market_values = load_market_values(value_dates, "monthly")

    print()
    print("Backtest from", value_dates[0], "to", value_dates[len(value_dates) - 1],
          "starting with $" + format(STARTING_CASH, ","))
    print("".ljust(22) + "Final value".rjust(14) + "Trades".rjust(8) + "Costs paid".rjust(12))
    print_result_line(name, values[len(values) - 1], trades, costs)
    print_result_line("Equal-weight " + str(len(TICKERS)), benchmark_values[len(benchmark_values) - 1],
                      benchmark_trades, benchmark_costs)

    names = [name, "Equal-weight " + str(len(TICKERS)), "S&P 500"]
    print_scorecard(value_dates, names, [values, benchmark_values, market_values])
    return value_dates, values, benchmark_values


# Step E part 2: runs the chosen setting on 2014 to 2020 (where it was chosen) and on 2021 onwards (kept hidden).
def run_hidden_test(all_prices, dates):
    last_date = dates[len(dates) - 1]       # the last finished month (load_all_prices removed the unfinished one)

    print()
    setting_text = str(LOOKBACK_MONTHS) + "-month score, top " + str(TOP_N)
    print("THE HONEST TEST (step E part 2): the chosen setting, " + setting_text + ".")
    print()
    print("1. The years it was chosen on, 2014 to 2020:")
    run_one_period(all_prices, dates, BACKTEST_START_DATE, EXPERIMENT_END_DATE)

    # A fresh start with STARTING_CASH. The first score uses only prices up to December 2020.
    print()
    print("2. The hidden years, 2021 onwards:")
    value_dates, values, benchmark_values = run_one_period(all_prices, dates, HIDDEN_START_DATE, last_date)

    print()
    draw_chart(value_dates, values, benchmark_values)
    print()
    print("This is the honest result. Don't change any setting because of it: that would turn 2021 onwards")
    print("into more tuning, and there would be no hidden years left to check against.")


# Loads the prices, prints the ranking and this month's picks, then runs the honest test.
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

    # Steps E (part 1) and D are decided (see STATUS.md), so their experiments no longer run.
    # run_experiments and run_exit_experiment are kept as the record of how the decisions were made.
    run_hidden_test(all_prices, dates)


# Run main() only when this file is run directly (python momentum/momentum_bot.py).
# When live_trader.py imports this file to use its functions, __name__ is "momentum_bot", so nothing runs.
if __name__ == "__main__":
    main()
