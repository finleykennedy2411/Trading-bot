# ============================================================
#  PRICES  (shared by all the bots)
#
#  Downloads share prices from Alpha Vantage and saves them to
#  files, so each bot can get prices with one function call.
# ============================================================

import os
import sys          # sys.exit(1) stops the program and tells the computer it failed (0 would mean it worked)
import json
import time
import datetime
import requests
from dotenv import load_dotenv
from logger import log

# ---------- SETTINGS ----------
DOWNLOAD_TIMEOUT_SECONDS = 30    # give up on a download that has not replied after this long
# ------------------------------


# Prints a plain-English message saying which company's download failed and why.
def print_download_failure(ticker, reason):
    # Never print the error text that the requests library makes: it contains the
    # full web address, and the web address contains the API key.
    print()
    log("ERROR: could not download prices for " + ticker + ": " + reason)
    print("Prices already saved are kept. Run this again later and it will carry on where it stopped.")


# Downloads weekly or monthly closing prices (adjusted for stock splits and dividends) from Alpha Vantage
# and saves them to a file, so we don't use up our 25 free calls a day.
def get_prices(ticker, interval):
    # Pick the right request and the right part of the reply for this interval.
    if interval == "weekly":
        api_function = "TIME_SERIES_WEEKLY_ADJUSTED"
        reply_name = "Weekly Adjusted Time Series"
    elif interval == "monthly":
        api_function = "TIME_SERIES_MONTHLY_ADJUSTED"
        reply_name = "Monthly Adjusted Time Series"
    else:
        log("ERROR: interval must be \"weekly\" or \"monthly\", not " + str(interval))
        sys.exit(1)

    cache_file = "prices_" + ticker + "_" + interval + ".json"
    today_text = datetime.date.today().isoformat()      # for example "2026-11-28"

    # If there is a saved file, reuse it, unless it is a monthly file from an earlier month.
    if os.path.exists(cache_file):
        with open(cache_file) as file:
            saved = json.load(file)

        saved_is_fresh = True
        if interval == "monthly":
            # The first 7 characters of a date are the year and month, like "2026-11".
            if saved["downloaded"][:7] < today_text[:7]:
                saved_is_fresh = False

        if saved_is_fresh:
            print("Using saved prices from", cache_file)
            return saved["dates"], saved["prices"]

    print("Downloading", interval, "prices for", ticker, "...")
    load_dotenv()                                # reads the .env file
    api_key = os.getenv("ALPHA_VANTAGE_KEY")     # never printed, never shared
    if api_key is None:
        log("ERROR: no API key found. Put ALPHA_VANTAGE_KEY=yourkey in a file called .env")
        sys.exit(1)

    url = "https://www.alphavantage.co/query"
    parameters = {
        "function": api_function,
        "symbol": ticker,
        "apikey": api_key,
    }
    # Ask Alpha Vantage for the prices. Each "except" below catches one kind of failure,
    # so the bot prints a clear message instead of crashing with a long Python error.
    try:
        response = requests.get(url, params=parameters, timeout=DOWNLOAD_TIMEOUT_SECONDS)
    except requests.exceptions.Timeout:
        reason = "Alpha Vantage did not reply within " + str(DOWNLOAD_TIMEOUT_SECONDS) + " seconds."
        print_download_failure(ticker, reason)
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        print_download_failure(ticker, "could not connect to Alpha Vantage. Check the internet connection.")
        sys.exit(1)
    except requests.exceptions.RequestException:
        print_download_failure(ticker, "the download went wrong in an unexpected way.")
        sys.exit(1)

    # 200 is the code a website sends back when everything went well.
    if response.status_code != 200:
        print_download_failure(ticker, "Alpha Vantage replied with error code " + str(response.status_code) + ".")
        sys.exit(1)

    # The reply should be JSON (text laid out like Python dictionaries and lists).
    try:
        data = response.json()
    except ValueError:
        print_download_failure(ticker, "the reply was not in the expected format.")
        sys.exit(1)

    if reply_name not in data:
        log("ERROR: the API did not return prices for " + ticker + ". It said: " + str(data))
        sys.exit(1)

    series = data[reply_name]

    # The API gives newest first. We want oldest first, so sort the dates.
    dates = []
    prices = []
    for date_text in sorted(series):
        dates.append(date_text)
        prices.append(float(series[date_text]["5. adjusted close"]))

    # Save for next time, with the date we downloaded them.
    with open(cache_file, "w") as file:
        json.dump({"downloaded": today_text, "dates": dates, "prices": prices}, file)

    # Wait before the next download so we stay under Alpha Vantage's per-minute limit.
    print("Saved. Waiting 15 seconds before any more downloads...")
    time.sleep(15)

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


# Returns only the dates and prices that are on or before end_date.
def keep_prices_until(dates, prices, end_date):
    kept_dates = []
    kept_prices = []
    for position in range(len(dates)):
        if dates[position] <= end_date:
            kept_dates.append(dates[position])
            kept_prices.append(prices[position])
    return kept_dates, kept_prices


# Removes the last month from the two lists if it is the month we are in now, because that month has not finished yet.
def remove_unfinished_month(dates, prices):
    this_month_text = datetime.date.today().isoformat()[:7]      # for example "2026-12"
    last_position = len(dates) - 1
    if dates[last_position][:7] == this_month_text:
        return dates[:last_position], prices[:last_position]     # everything except the last entry
    return dates, prices


# Returns how much one unit of from_currency is worth in to_currency today (for example 1 USD = 0.79 GBP).
def get_exchange_rate(from_currency, to_currency):
    name = from_currency + " to " + to_currency
    print("Downloading the exchange rate", name, "...")
    load_dotenv()
    api_key = os.getenv("ALPHA_VANTAGE_KEY")     # never printed, never shared
    if api_key is None:
        log("ERROR: no API key found. Put ALPHA_VANTAGE_KEY=yourkey in a file called .env")
        sys.exit(1)

    url = "https://www.alphavantage.co/query"
    parameters = {
        "function": "CURRENCY_EXCHANGE_RATE",
        "from_currency": from_currency,
        "to_currency": to_currency,
        "apikey": api_key,
    }
    # The same checks as get_prices: a clear message instead of a crash.
    try:
        response = requests.get(url, params=parameters, timeout=DOWNLOAD_TIMEOUT_SECONDS)
    except requests.exceptions.Timeout:
        reason = "Alpha Vantage did not reply within " + str(DOWNLOAD_TIMEOUT_SECONDS) + " seconds."
        print_download_failure(name, reason)
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        print_download_failure(name, "could not connect to Alpha Vantage. Check the internet connection.")
        sys.exit(1)
    except requests.exceptions.RequestException:
        print_download_failure(name, "the download went wrong in an unexpected way.")
        sys.exit(1)

    if response.status_code != 200:
        print_download_failure(name, "Alpha Vantage replied with error code " + str(response.status_code) + ".")
        sys.exit(1)
    try:
        data = response.json()
    except ValueError:
        print_download_failure(name, "the reply was not in the expected format.")
        sys.exit(1)

    if "Realtime Currency Exchange Rate" not in data:
        log("ERROR: the API did not return the exchange rate " + name + ". It said: " + str(data))
        sys.exit(1)
    return float(data["Realtime Currency Exchange Rate"]["5. Exchange Rate"])
