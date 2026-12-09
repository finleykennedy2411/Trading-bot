# ============================================================
#  BROKER  (Trading 212 PRACTICE account only)
#
#  The only file that talks to Trading 212. Small functions for:
#  the account's currency, its cash, what it holds, the list of
#  shares it can trade, and sending a market order.
#
#  Safety: the web address must contain "demo" (the practice
#  account). If it doesn't, this file stops the program at once.
#  The key and secret are read from .env and never printed.
# ============================================================

import os
import sys          # sys.exit(1) stops the program and tells the computer it failed
import requests
from dotenv import load_dotenv
from logger import log

# ---------- SETTINGS ----------
BASE_URL = "https://demo.trading212.com/api/v0"     # practice account. The live one is a different address.
REQUEST_TIMEOUT_SECONDS = 30
# ------------------------------

# This check runs the moment another file imports broker.py, before anything can be sent.
if "demo" not in BASE_URL:
    log("ERROR: broker.py only works with the Trading 212 practice account (the address must contain 'demo').")
    sys.exit(1)


# Sends one request to Trading 212 and returns the reply as Python lists and dictionaries, or stops with a message.
def send_request(method, path, body):
    load_dotenv()
    key = os.getenv("T212_KEY")           # never printed, never shared
    secret = os.getenv("T212_SECRET")     # never printed, never shared
    if key is None or secret is None:
        log("ERROR: no Trading 212 key found. Put T212_KEY=... and T212_SECRET=... in the .env file.")
        sys.exit(1)

    url = BASE_URL + path
    # auth=(key, secret) is HTTP Basic: requests puts them in a header, not in the web address.
    try:
        if method == "GET":
            response = requests.get(url, auth=(key, secret), timeout=REQUEST_TIMEOUT_SECONDS)
        else:
            response = requests.post(url, auth=(key, secret), json=body, timeout=REQUEST_TIMEOUT_SECONDS)
    except requests.exceptions.Timeout:
        log("ERROR: Trading 212 did not reply within " + str(REQUEST_TIMEOUT_SECONDS) + " seconds (" + path + ").")
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        log("ERROR: could not connect to Trading 212 (" + path + "). Check the internet connection.")
        sys.exit(1)
    except requests.exceptions.RequestException:
        log("ERROR: the request to Trading 212 went wrong in an unexpected way (" + path + ").")
        sys.exit(1)

    if response.status_code != 200:
        log("ERROR: Trading 212 replied with error code " + str(response.status_code) + " to " + method + " " + path
            + ". It said: " + response.text[:300])
        if response.status_code == 401:
            print("401 means the key or secret is wrong, or the key was made for the live account, not Practice.")
        if response.status_code == 429:
            print("429 means too many requests too quickly. Wait a minute and try again.")
        sys.exit(1)

    try:
        return response.json()
    except ValueError:
        log("ERROR: Trading 212's reply to " + path + " was not in the expected format.")
        sys.exit(1)


# Returns the account's currency code, for example "GBP" or "USD".
def get_account_currency():
    reply = send_request("GET", "/equity/account/info", None)
    return reply["currencyCode"]


# Returns two numbers in the account's currency: the free cash, and the total value (cash plus shares).
def get_cash():
    reply = send_request("GET", "/equity/account/cash", None)
    return reply["free"], reply["total"]


# Returns a dictionary of Trading 212 ticker -> [quantity, average buy price, current price] for every share held.
def get_holdings():
    reply = send_request("GET", "/equity/portfolio", None)
    holdings = {}
    for position in reply:
        holdings[position["ticker"]] = [position["quantity"], position["averagePrice"], position["currentPrice"]]
    return holdings


# Returns a dictionary that maps plain US tickers like "AAPL" to Trading 212 tickers like "AAPL_US_EQ".
def get_instruments():
    reply = send_request("GET", "/equity/metadata/instruments", None)
    instruments = {}
    for instrument in reply:
        ticker = instrument["ticker"]
        if ticker.endswith("_US_EQ"):
            plain_ticker = ticker[:len(ticker) - len("_US_EQ")]      # "AAPL_US_EQ" becomes "AAPL"
            instruments[plain_ticker] = ticker
    return instruments


# Sends one market order (a positive quantity buys, a negative one sells) and returns Trading 212's reply.
def place_market_order(ticker, quantity):
    # Never retried: the API is in beta and sending the same order twice can place two orders.
    return send_request("POST", "/equity/orders/market", {"ticker": ticker, "quantity": quantity})
