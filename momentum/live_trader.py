# ============================================================
#  LIVE TRADER  (step G: the monthly rebalance, PRACTICE account)
#
#  Once a month: rank the 24 companies, compare the top 5 with what
#  the Trading 212 practice account holds, and print every sell and
#  buy. Only if you type YES are the orders sent: sells first, then
#  buys. Every order and Trading 212's reply go into
#  momentum/live_log.csv (kept off GitHub).
#
#  Run from the main trading-bot folder, while the US market is open
#  (14:30 to 21:00 UK time), once a month:
#      python momentum/live_trader.py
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
from prices import get_exchange_rate
from broker import get_account_currency, get_cash, get_holdings, get_instruments, place_market_order
from logger import log

# ---------- SETTINGS ----------
LIVE_LOG_FILE = "momentum/live_log.csv"
SECONDS_TO_WAIT_AFTER_SELLS = 10    # give the sells time to go through before the cash is checked again
# ------------------------------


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


# Adds one order, and Trading 212's reply, as a new row at the end of live_log.csv.
def write_log_row(ticker, side, quantity, reply_text):
    is_new_file = not os.path.exists(LIVE_LOG_FILE)
    now = datetime.datetime.now()
    with open(LIVE_LOG_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if is_new_file:
            writer.writerow(["date", "time", "ticker", "side", "quantity", "reply"])
        writer.writerow([now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S"), ticker, side, quantity, reply_text])


# Sends one order, writes it to live_log.csv and prints what happened.
def send_order(t212_ticker, side, quantity):
    signed_quantity = quantity
    if side == "SELL":
        signed_quantity = -quantity           # Trading 212: a negative quantity means sell
    reply = place_market_order(t212_ticker, signed_quantity)
    write_log_row(t212_ticker, side, quantity, str(reply))
    print("  sent:", side, quantity, t212_ticker)


# Works out the plan, prints it, waits for YES, then sends the sells and the buys.
def main():
    if already_rebalanced_this_month():
        log("ERROR: live_log.csv shows orders were already sent this month. Check the Trading 212 app; nothing sent.")
        sys.exit(1)

    # ---- 1. What to hold: the same ranking as momentum_bot.py ----
    all_prices, dates = load_all_prices()
    month = len(dates) - 1                    # the last finished month
    targets = top_tickers(all_prices, month, LOOKBACK_MONTHS, TOP_N)

    # ---- 2. What the practice account has (reading only: nothing is sent yet) ----
    currency = get_account_currency()
    rate = 1.0                                # Alpha Vantage prices are in US dollars
    if currency != "USD":
        rate = get_exchange_rate("USD", currency)
    instruments = get_instruments()
    for ticker in TICKERS:
        if ticker not in instruments:
            log("ERROR: Trading 212 has no instrument " + ticker + "_US_EQ. Nothing sent.")
            sys.exit(1)
    holdings = get_holdings()
    free_cash, total_value = get_cash()

    # Which of our 24 companies are held. Anything else in the account is left alone.
    held = {}                                 # plain ticker -> [quantity, current price in dollars]
    for ticker in TICKERS:
        if instruments[ticker] in holdings:
            position = holdings[instruments[ticker]]
            held[ticker] = [position[0], position[2]]

    # ---- 3. The plan ----
    sells = []                                # each item is [ticker, quantity]
    cash_after_sells = free_cash
    for ticker in held:
        if ticker not in targets:
            sells.append([ticker, held[ticker][0]])
            cash_after_sells = cash_after_sells + held[ticker][0] * held[ticker][1] * rate

    buys = []                                 # each item is [ticker, quantity, price in the account's currency]
    not_affordable = []                       # top picks the policy allows 0 shares of
    planned_cash = cash_after_sells
    positions = len(held) - len(sells)
    for ticker in targets:
        if ticker not in held:
            # Last month's closing price: the live price may be a little different.
            price = all_prices[ticker][month] * rate
            quantity = shares_allowed(price, planned_cash, total_value, positions)
            if quantity > 0:
                buys.append([ticker, quantity, price])
                planned_cash = planned_cash - quantity * price
                positions = positions + 1
            else:
                not_affordable.append(ticker)

    # Shares in the account that are not one of our 24 companies are never touched.
    left_alone = []
    for t212_ticker in holdings:
        is_ours = False
        for ticker in TICKERS:
            if instruments[ticker] == t212_ticker:
                is_ours = True
        if not is_ours:
            left_alone.append(t212_ticker)

    # ---- 4. Print the plan ----
    print()
    print("PLAN for the Trading 212 PRACTICE account, ranked on the month ending", dates[month])
    print("Account currency:", currency, "  1 USD =", round(rate, 4), currency)
    print("Free cash:", format(free_cash, ",.2f"), currency, "  Total value:", format(total_value, ",.2f"), currency)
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
        cost_text = format(buy[1] * buy[2], ",.2f") + " " + currency
        print("  BUY ", str(buy[1]).rjust(6), buy[0].ljust(6), "about", cost_text)
    number_of_orders = len(sells) + len(buys)
    print()
    if number_of_orders > MAX_TRADES_PER_RUN:
        log("ERROR: the plan has " + str(number_of_orders) + " orders, more than the limit of "
            + str(MAX_TRADES_PER_RUN) + ". Nothing sent.")
        sys.exit(1)

    # ---- 5. Wait for YES ----
    answer = input("Type YES to send these " + str(number_of_orders) + " orders to the PRACTICE account: ")
    if answer != "YES":
        print("Nothing sent.")
        return

    # ---- 6. Sells first, so the money is there for the buys ----
    for sell in sells:
        send_order(instruments[sell[0]], "SELL", sell[1])
    if len(sells) > 0:
        print("Waiting", SECONDS_TO_WAIT_AFTER_SELLS, "seconds for the sells to go through...")
        time.sleep(SECONDS_TO_WAIT_AFTER_SELLS)
        free_cash, total_value = get_cash()

    # ---- 7. Then the buys. Never more than planned; fewer if the real cash is lower ----
    positions = len(held) - len(sells)
    for buy in buys:
        quantity = shares_allowed(buy[2], free_cash, total_value, positions)
        if quantity > buy[1]:
            quantity = buy[1]
        if quantity == 0:
            print("  skipped:", buy[0], "(not enough cash after the sells)")
        else:
            send_order(instruments[buy[0]], "BUY", quantity)
            free_cash = free_cash - quantity * buy[2]
            positions = positions + 1

    print()
    print("Done. Every order is in", LIVE_LOG_FILE + ". Check them in the Trading 212 app (Practice).")


main()
