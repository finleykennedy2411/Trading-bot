# ============================================================
#  PRICES  (shared by all the bots)
#
#  Downloads share prices from Alpha Vantage and saves them to
#  files, so each bot can get prices with one function call.
# ============================================================

import os
import json
import time
import datetime
import requests
from dotenv import load_dotenv


# Downloads weekly or monthly closing prices (adjusted for stock splits) from Alpha Vantage.
# Saves them to a file so we don't use up our 25 free calls a day.
def get_prices(ticker, interval):
    # Pick the right request and the right part of the reply for this interval.
    if interval == "weekly":
        api_function = "TIME_SERIES_WEEKLY_ADJUSTED"
        reply_name = "Weekly Adjusted Time Series"
    elif interval == "monthly":
        api_function = "TIME_SERIES_MONTHLY_ADJUSTED"
        reply_name = "Monthly Adjusted Time Series"
    else:
        print("ERROR: interval must be \"weekly\" or \"monthly\", not", interval)
        exit()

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
        print("ERROR: no API key found. Put ALPHA_VANTAGE_KEY=yourkey in a file called .env")
        exit()

    url = "https://www.alphavantage.co/query"
    parameters = {
        "function": api_function,
        "symbol": ticker,
        "apikey": api_key,
    }
    response = requests.get(url, params=parameters)
    data = response.json()

    if reply_name not in data:
        print("ERROR: the API did not return prices. It said:")
        print(data)
        exit()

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


# Removes the last month from the two lists if it is the month we are in now, because that month has not finished yet.
def remove_unfinished_month(dates, prices):
    this_month_text = datetime.date.today().isoformat()[:7]      # for example "2026-12"
    last_position = len(dates) - 1
    if dates[last_position][:7] == this_month_text:
        return dates[:last_position], prices[:last_position]     # everything except the last entry
    return dates, prices
