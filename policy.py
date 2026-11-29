# ============================================================
#  POLICY  (the rules that keep the bot safe)
#
#  The strategy decides WHAT to buy. This file decides HOW MANY
#  shares we are allowed to buy, and when we must sell, either to
#  limit a loss or to lock in a gain.
# ============================================================

# ---------- SETTINGS (change these to experiment) ----------
MAX_POSITION_PERCENT = 20    # never more than 20% of the total value in one share
CASH_RESERVE_PERCENT = 10    # always keep at least 10% of the total value as cash
MAX_POSITIONS = 5            # never hold more than 5 different shares
STOP_LOSS_PERCENT = 15       # crossover bot: sell a share that falls 15% below its buy price
TAKE_PROFIT_PERCENT = 50     # sell a share that rises 50% above its buy price (the ceiling)
TRAILING_STOP_PERCENT = 15   # sell a share that falls 15% below its highest price since buying (the floor)
MAX_TRADES_PER_RUN = 10      # one run may never send more than 10 orders (used by the live trader)
# -----------------------------------------------------------


# Returns how many whole shares the rules let us buy right now.
def shares_allowed(price, cash, portfolio_value, positions_held):
    if positions_held >= MAX_POSITIONS:
        return 0

    biggest_spend = portfolio_value * MAX_POSITION_PERCENT / 100
    reserve = portfolio_value * CASH_RESERVE_PERCENT / 100

    spendable_cash = cash - reserve
    if spendable_cash < 0:
        spendable_cash = 0

    shares_by_limit = int(biggest_spend // price)
    shares_by_cash = int(spendable_cash // price)

    if shares_by_limit < shares_by_cash:
        return shares_by_limit
    return shares_by_cash


# Returns True if the current price is STOP_LOSS_PERCENT or more below the buy price.
def stop_loss_hit(buy_price, current_price):
    stop_price = buy_price * (100 - STOP_LOSS_PERCENT) / 100
    if current_price <= stop_price:
        return True
    return False


# Returns True if the current price is TAKE_PROFIT_PERCENT or more above the buy price.
def take_profit_hit(buy_price, current_price):
    ceiling_price = buy_price * (100 + TAKE_PROFIT_PERCENT) / 100
    if current_price >= ceiling_price:
        return True
    return False


# Returns True if the current price is TRAILING_STOP_PERCENT or more below the highest price since buying.
def trailing_stop_hit(highest_price, current_price):
    floor_price = highest_price * (100 - TRAILING_STOP_PERCENT) / 100
    if current_price <= floor_price:
        return True
    return False


# Returns "TAKE PROFIT", "TRAILING STOP", or None if the share should be kept.
def exit_reason(buy_price, highest_price, current_price):
    if take_profit_hit(buy_price, current_price):
        return "TAKE PROFIT"
    if trailing_stop_hit(highest_price, current_price):
        return "TRAILING STOP"
    return None
