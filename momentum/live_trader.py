# ============================================================
#  LIVE TRADER  (step G: the monthly rebalance, Alpaca PAPER account)
#
#  Once a month: rank the 24 companies, compare the top 5 with what
#  the Alpaca paper account holds, and print every sell and buy.
#  Only if the market is open and you type YES are the orders sent:
#  sells first, then buys. Every order and Alpaca's reply go into
#  momentum/live_log.csv (kept off GitHub).
#
#  Run from the main trading-bot folder, while the US market is open
#  (14:30 to 21:00 UK time), once a month:
#      python momentum/live_trader.py
#  Or let Windows Task Scheduler run it every weekday with
#      python momentum/live_trader.py --auto
#  which sends the orders without asking for YES. Every other safety
#  check still applies, and it only trades once a month.
#  No exits: step D showed they didn't help. No real money, ever.
# ============================================================

import os
import sys          # sys.exit(1) stops the program and tells the computer it failed
import csv
import time
import datetime

sys.path.append(".")      # run this from the main folder, so Python can find prices.py, policy.py and broker.py
from momentum_bot import TICKERS, LOOKBACK_MONTHS, TOP_N, load_all_prices, top_tickers
from policy import shares_allowed, MAX_TRADES_PER_RUN
from broker import get_cash, get_holdings, is_tradable, is_market_open, place_market_order
from logger import log

# ---------- SETTINGS ----------
LIVE_LOG_FILE = "momentum/live_log.csv"
SECONDS_TO_WAIT_AFTER_SELLS = 10    # give the sells time to go through before the cash is checked again
# ------------------------------

# True when the scheduled task started this file with "--auto" at the end of the command.
# sys.argv is the list of words typed after "python": ["momentum/live_trader.py", "--auto"].
AUTO_MODE = "--auto" in sys.argv


# Returns True if live_log.csv already has an order from this calendar month.
def already_rebalanced_this_month():
    if not os.path.exists(LIVE_LOG_FILE):
        return False
    this_month_text = datetime.date.today().isoformat()[:7]       # for example "2026-12"
    with open(LIVE_LOG_FILE, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if row["date"][:7] == this_month_text:
                return True
    return False


# Adds one order, and Alpaca's reply, as a new row at the end of live_log.csv.
def write_log_row(ticker, side, quantity, reply_text):
    is_new_file = not os.path.exists(LIVE_LOG_FILE)
    now = datetime.datetime.now()
    with open(LIVE_LOG_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if is_new_file:
            writer.writerow(["date", "time", "ticker", "side", "quantity", "reply"])
        writer.writerow([now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S"), ticker, side, quantity, reply_text])


# Sends one order, writes it to live_log.csv and prints what happened.
def send_order(ticker, side, quantity):
    reply = place_market_order(ticker, side, quantity)
    write_log_row(ticker, side, quantity, str(reply))
    print("  sent:", side, quantity, ticker)


# Works out the plan, prints it, waits for YES, then sends the sells and the buys.
def main():
    if already_rebalanced_this_month():
        if AUTO_MODE:
            # The normal case on most weekdays: this month's trades are already done.
            print("Already rebalanced this month. Nothing to do.")
            return
        log("ERROR: live_log.csv shows orders were already sent this month. Check the Alpaca dashboard; nothing sent.")
        sys.exit(1)

    # ---- 1. What to hold: the same ranking as momentum_bot.py ----
    all_prices, dates = load_all_prices()
    month = len(dates) - 1                    # the last finished month
    targets = top_tickers(all_prices, month, LOOKBACK_MONTHS, TOP_N)

    # ---- 2. What the paper account has (reading only: nothing is sent yet) ----
    for ticker in targets:
        if not is_tradable(ticker):
            log("ERROR: Alpaca says " + ticker + " can't be traded right now. Nothing sent.")
            sys.exit(1)
    holdings = get_holdings()
    free_cash, total_value = get_cash()

    held = {}                                 # ticker -> [quantity, current price], for our 24 companies only
    left_alone = []                           # anything else in the account is never touched
    for ticker in holdings:
        if ticker in TICKERS:
            held[ticker] = [holdings[ticker][0], holdings[ticker][2]]
        else:
            left_alone.append(ticker)

    # ---- 3. The plan ----
    sells = []                                # each item is [ticker, quantity]
    cash_after_sells = free_cash
    for ticker in held:
        if ticker not in targets:
            sells.append([ticker, held[ticker][0]])
            cash_after_sells = cash_after_sells + held[ticker][0] * held[ticker][1]

    buys = []                                 # each item is [ticker, quantity, price]
    not_affordable = []                       # top picks the policy allows 0 shares of
    planned_cash = cash_after_sells
    positions = len(held) - len(sells)
    for ticker in targets:
        if ticker not in held:
            # Last month's closing price: the live price may be a little different.
            price = all_prices[ticker][month]
            quantity = shares_allowed(price, planned_cash, total_value, positions)
            if quantity > 0:
                buys.append([ticker, quantity, price])
                planned_cash = planned_cash - quantity * price
                positions = positions + 1
            else:
                not_affordable.append(ticker)

    # ---- 4. Print the plan ----
    print()
    print("PLAN for the Alpaca PAPER account, ranked on the month ending", dates[month])
    print("Cash: $" + format(free_cash, ",.2f"), "  Total value: $" + format(total_value, ",.2f"))
    print("Top", TOP_N, "(" + str(LOOKBACK_MONTHS) + "-month score):", ", ".join(targets))
    for ticker in not_affordable:
        print("  " + ticker + ": 0 shares (the policy does not allow any)")
    if len(left_alone) > 0:
        print("Not one of the 24, left alone:", ", ".join(left_alone))
    print()
    if len(sells) == 0 and len(buys) == 0:
        print("Nothing to do: the account already holds the top " + str(TOP_N) + ".")
        return
    for sell in sells:
        print("  SELL", str(sell[1]).rjust(6), sell[0])
    for buy in buys:
        print("  BUY ", str(buy[1]).rjust(6), buy[0].ljust(6), "about $" + format(buy[1] * buy[2], ",.2f"))
    number_of_orders = len(sells) + len(buys)
    print()
    if number_of_orders > MAX_TRADES_PER_RUN:
        log("ERROR: the plan has " + str(number_of_orders) + " orders, more than the limit of "
            + str(MAX_TRADES_PER_RUN) + ". Nothing sent.")
        sys.exit(1)

    # ---- 5. Only while the market is open, so the sells go through before the buys ----
    if not is_market_open():
        print("The US market is closed, so nothing was sent. Run this again between 14:30 and 21:00 UK time.")
        return

    # ---- 6. Wait for YES (skipped when the scheduled task runs it with --auto) ----
    if AUTO_MODE:
        print("Automatic run: sending these", number_of_orders, "orders to the PAPER account without asking.")
    else:
        answer = input("Type YES to send these " + str(number_of_orders) + " orders to the PAPER account: ")
        if answer != "YES":
            print("Nothing sent.")
            return

    # ---- 7. Sells first, so the money is there for the buys ----
    for sell in sells:
        send_order(sell[0], "sell", sell[1])
    if len(sells) > 0:
        print("Waiting", SECONDS_TO_WAIT_AFTER_SELLS, "seconds for the sells to go through...")
        time.sleep(SECONDS_TO_WAIT_AFTER_SELLS)
        free_cash, total_value = get_cash()

    # ---- 8. Then the buys. Never more than planned; fewer if the real cash is lower ----
    positions = len(held) - len(sells)
    for buy in buys:
        quantity = shares_allowed(buy[2], free_cash, total_value, positions)
        if quantity > buy[1]:
            quantity = buy[1]
        if quantity == 0:
            print("  skipped:", buy[0], "(not enough cash after the sells)")
        else:
            send_order(buy[0], "buy", quantity)
            free_cash = free_cash - quantity * buy[2]
            positions = positions + 1

    print()
    print("Done. Every order is in", LIVE_LOG_FILE + ". Check them on the Alpaca paper dashboard.")


main()
