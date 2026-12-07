# ============================================================
#  TESTS FOR policy.py
#
#  Each test feeds made-up numbers into one function in policy.py
#  and uses "assert" to check the answer is what we expect.
#  If the answer is wrong, assert stops that test with an error.
#
#  Run from the main trading-bot folder:
#      python tests/test_policy.py
# ============================================================

import sys

sys.path.append(".")      # run this from the main folder, so Python can find policy.py there
from policy import shares_allowed, stop_loss_hit, take_profit_hit, trailing_stop_hit, exit_reason


# ---------- shares_allowed ----------

# Checks a normal buy where the 20% cap is the limit: $200 buys 2 shares at $90.
def test_cap_decides():
    assert shares_allowed(90, 1000, 1000, 0) == 2


# Checks a buy where the cash above the 10% reserve is the limit: $100 spare buys 3 shares at $30.
def test_cash_decides():
    assert shares_allowed(30, 200, 1000, 0) == 3


# Checks that a share costing exactly 20% of the portfolio is allowed.
def test_exactly_twenty_percent():
    assert shares_allowed(200, 1000, 1000, 0) == 1


# Checks that holding 4 shares still leaves room for a 5th.
def test_four_held_can_buy_one_more():
    assert shares_allowed(100, 1000, 1000, 4) == 2


# Checks that nothing can be bought when 5 different shares are already held.
def test_five_held_buys_nothing():
    assert shares_allowed(10, 1000, 1000, 5) == 0


# Checks that nothing can be bought when the cash is already below the 10% reserve.
def test_cash_below_reserve_buys_nothing():
    assert shares_allowed(10, 50, 1000, 0) == 0


# Checks that nothing can be bought when one share costs more than all the cash.
def test_price_above_all_cash_buys_nothing():
    assert shares_allowed(1200, 1000, 1000, 0) == 0


# Checks that the answer is a whole number, because the plan never buys part of a share.
def test_answer_is_whole_number():
    assert type(shares_allowed(90, 1000, 1000, 0)) == int


# ---------- stop_loss_hit (the crossover bot's fixed floor) ----------

# Checks that a price exactly 15% below the buy price triggers the stop-loss.
def test_stop_loss_exactly_on_floor():
    assert stop_loss_hit(100, 85) == True


# Checks that a price one cent above the floor does not trigger the stop-loss.
def test_stop_loss_just_above_floor():
    assert stop_loss_hit(100, 85.01) == False


# Checks the stop-loss exactly on the floor with real-looking prices that have pence in them.
def test_stop_loss_exactly_on_floor_real_prices():
    assert stop_loss_hit(57.80, 49.13) == True


# ---------- take_profit_hit (the ceiling) ----------

# Checks that a price exactly 50% above the buy price triggers the take-profit.
def test_take_profit_exactly_on_ceiling():
    assert take_profit_hit(100, 150) == True


# Checks that a price one cent below the ceiling does not trigger the take-profit.
def test_take_profit_just_below_ceiling():
    assert take_profit_hit(100, 149.99) == False


# Checks the take-profit exactly on the ceiling with real-looking prices that have pence in them.
def test_take_profit_exactly_on_ceiling_real_prices():
    assert take_profit_hit(184.60, 276.90) == True


# ---------- trailing_stop_hit (the floor that moves up) ----------

# Checks that a price exactly 15% below the highest price triggers the trailing stop (the SPEC.md example).
def test_trailing_stop_exactly_on_floor():
    assert trailing_stop_hit(140, 119) == True


# Checks that a price one cent above the trailing floor does not trigger it.
def test_trailing_stop_just_above_floor():
    assert trailing_stop_hit(140, 119.01) == False


# Checks that on the day of buying (price equals the highest price) the trailing stop does not trigger.
def test_trailing_stop_on_day_of_buying():
    assert trailing_stop_hit(100, 100) == False


# ---------- exit_reason (the table in SPEC.md) ----------

# Checks that a share that keeps rising and stays between the floor and ceiling is kept.
def test_exit_reason_rising_share_is_kept():
    assert exit_reason(100, 100, 100) == None
    assert exit_reason(100, 120, 120) == None
    assert exit_reason(100, 140, 140) == None


# Checks the SPEC.md example: bought at 100, peaked at 140, fell to 118, so the trailing stop sells it.
def test_exit_reason_trailing_stop():
    assert exit_reason(100, 140, 118) == "TRAILING STOP"


# Checks that a share exactly on the ceiling is sold for take-profit.
def test_exit_reason_take_profit():
    assert exit_reason(100, 150, 150) == "TAKE PROFIT"


# Checks that when both rules are hit at once, take-profit wins because it is checked first.
def test_exit_reason_both_hit_take_profit_wins():
    assert exit_reason(100, 200, 160) == "TAKE PROFIT"


# ---------- running the tests ----------

# Runs one test function and prints PASS or FAIL next to its description, returning True if it passed.
def run_test(description, test_function):
    # test_function is a function passed in like any other value. Adding () calls it.
    # If an assert inside it is wrong, Python raises an AssertionError, which we catch here
    # so that one failing test does not stop all the others from running.
    try:
        test_function()
        print("PASS  " + description)
        return True
    except AssertionError:
        print("FAIL  " + description)
        return False


# Runs every test and prints how many passed.
def main():
    # Each item is [description, the test function]. Note: no () after the function names,
    # because we are handing the functions over to run_test, not calling them yet.
    tests = [
        ["shares_allowed: 20% cap decides", test_cap_decides],
        ["shares_allowed: cash above the reserve decides", test_cash_decides],
        ["shares_allowed: exactly 20% is allowed", test_exactly_twenty_percent],
        ["shares_allowed: 4 held, room for one more", test_four_held_can_buy_one_more],
        ["shares_allowed: 5 held, buys nothing", test_five_held_buys_nothing],
        ["shares_allowed: cash below the reserve, buys nothing", test_cash_below_reserve_buys_nothing],
        ["shares_allowed: price above all the cash, buys nothing", test_price_above_all_cash_buys_nothing],
        ["shares_allowed: answer is a whole number", test_answer_is_whole_number],
        ["stop_loss_hit: exactly on the floor", test_stop_loss_exactly_on_floor],
        ["stop_loss_hit: one cent above the floor", test_stop_loss_just_above_floor],
        ["stop_loss_hit: exactly on the floor, real prices", test_stop_loss_exactly_on_floor_real_prices],
        ["take_profit_hit: exactly on the ceiling", test_take_profit_exactly_on_ceiling],
        ["take_profit_hit: one cent below the ceiling", test_take_profit_just_below_ceiling],
        ["take_profit_hit: exactly on the ceiling, real prices", test_take_profit_exactly_on_ceiling_real_prices],
        ["trailing_stop_hit: exactly on the floor", test_trailing_stop_exactly_on_floor],
        ["trailing_stop_hit: one cent above the floor", test_trailing_stop_just_above_floor],
        ["trailing_stop_hit: day of buying", test_trailing_stop_on_day_of_buying],
        ["exit_reason: rising share is kept", test_exit_reason_rising_share_is_kept],
        ["exit_reason: SPEC.md trailing stop example", test_exit_reason_trailing_stop],
        ["exit_reason: exactly on the ceiling", test_exit_reason_take_profit],
        ["exit_reason: both hit, take-profit wins", test_exit_reason_both_hit_take_profit_wins],
    ]

    number_passed = 0
    for test in tests:
        if run_test(test[0], test[1]):
            number_passed = number_passed + 1

    print()
    print(str(number_passed) + " of " + str(len(tests)) + " tests passed.")

    # Tell the computer the tests failed, so a scheduled job notices (0 would mean they all passed).
    if number_passed < len(tests):
        sys.exit(1)


main()
