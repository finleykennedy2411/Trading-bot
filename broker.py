# ============================================================
#  BROKER  (Alpaca PAPER account only)
#
#  The only file that talks to the broker. Small functions for:
#  the account's cash and value, what it holds, whether a share
#  can be traded, whether the market is open, and sending a
#  market order.
#
#  Safety: the web address must contain "paper" (pretend money).
#  If it doesn't, this file stops the program at once.
#  The key and secret are read from .env and never printed.
# ============================================================

import os
import sys          # sys.exit(1) stops the program and tells the computer it failed
import requests
from dotenv import load_dotenv
from logger import log

# ---------- SETTINGS ----------
BASE_URL = "https://paper-api.alpaca.markets/v2"     # paper (pretend money). The live one is a different address.
REQUEST_TIMEOUT_SECONDS = 30
# ------------------------------

# This check runs the moment another file imports broker.py, before anything can be sent.
if "paper" not in BASE_URL:
    log("ERROR: broker.py only works with the Alpaca paper account (the address must contain 'paper').")
    sys.exit(1)


# Sends one request to Alpaca and returns the reply as Python lists and dictionaries, or stops with a message.
def send_request(method, path, body):
    load_dotenv()
    key = os.getenv("ALPACA_KEY")           # never printed, never shared
    secret = os.getenv("ALPACA_SECRET")     # never printed, never shared
    if key is None or secret is None:
        log("ERROR: no Alpaca key found. Put ALPACA_KEY=... and ALPACA_SECRET=... in the .env file.")
        sys.exit(1)

    url = BASE_URL + path
    # Alpaca reads the key and secret from these two headers, not from the web address.
    headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}
    try:
        if method == "GET":
            response = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT_SECONDS)
        else:
            response = requests.post(url, headers=headers, json=body, timeout=REQUEST_TIMEOUT_SECONDS)
    except requests.exceptions.Timeout:
        log("ERROR: Alpaca did not reply within " + str(REQUEST_TIMEOUT_SECONDS) + " seconds (" + path + ").")
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        log("ERROR: could not connect to Alpaca (" + path + "). Check the internet connection.")
        sys.exit(1)
    except requests.exceptions.RequestException:
        log("ERROR: the request to Alpaca went wrong in an unexpected way (" + path + ").")
        sys.exit(1)

    if response.status_code != 200:
        log("ERROR: Alpaca replied with error code " + str(response.status_code) + " to " + method + " " + path
            + ". It said: " + response.text[:300])
        if response.status_code == 401 or response.status_code == 403:
            print("401 or 403 usually means the key or secret is wrong, or the key is for live trading, not paper.")
        if response.status_code == 429:
            print("429 means too many requests too quickly. Wait a minute and try again.")
        sys.exit(1)

    try:
        return response.json()
    except ValueError:
        log("ERROR: Alpaca's reply to " + path + " was not in the expected format.")
        sys.exit(1)


# Returns two numbers in US dollars: the cash, and the total value (cash plus shares).
def get_cash():
    reply = send_request("GET", "/account", None)
    # Alpaca sends numbers as text, like "10000.5", so float() turns them into numbers.
    return float(reply["cash"]), float(reply["equity"])


# Returns a dictionary of ticker -> [quantity, average buy price, current price] for every share held.
def get_holdings():
    reply = send_request("GET", "/positions", None)
    holdings = {}
    for position in reply:
        quantity = float(position["qty"])
        if quantity == int(quantity):
            quantity = int(quantity)          # 10.0 becomes 10, so whole shares look whole
        holdings[position["symbol"]] = [quantity, float(position["avg_entry_price"]), float(position["current_price"])]
    return holdings


# Returns True if Alpaca says this share can be traded.
def is_tradable(ticker):
    reply = send_request("GET", "/assets/" + ticker, None)
    return reply["tradable"] == True


# Returns True if the US stock market is open right now.
def is_market_open():
    reply = send_request("GET", "/clock", None)
    return reply["is_open"] == True


# Sends one market order ("buy" or "sell", a whole number of shares) and returns Alpaca's reply.
def place_market_order(ticker, side, quantity):
    # Never retried: sending the same order twice would place two orders.
    body = {"symbol": ticker, "qty": str(quantity), "side": side, "type": "market", "time_in_force": "day"}
    return send_request("POST", "/orders", body)
