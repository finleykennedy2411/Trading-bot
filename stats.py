# ============================================================
#  STATS  (the maths for the scorecard)
#
#  Small functions that turn a list of numbers into one number:
#  the average, how spread out they are, the return for the risk
#  taken, and the worst fall. Each one is a plain for loop.
# ============================================================

import math


# Returns the mean of a list of numbers.
def average(values):
    # Formula: add them all up, then divide by how many there are.
    total = 0
    for value in values:
        total = total + value
    return total / len(values)


# Returns how spread out a list of numbers is (0 means they are all the same).
def standard_deviation(values):
    # Formula: for each value, find how far it is from the average and square it.
    # Take the average of those squares, then the square root.
    # Squaring makes every distance positive, so falls and rises both count.
    mean = average(values)
    total_of_squares = 0
    for value in values:
        difference = value - mean
        total_of_squares = total_of_squares + difference * difference
    return math.sqrt(total_of_squares / len(values))


# Returns the return per unit of risk, scaled up from months to a year.
def sharpe_ratio(monthly_returns):
    # Formula: (average monthly return x 12) / (standard deviation x square root of 12).
    # The x 12 turns a monthly return into a yearly one. Risk grows more slowly than
    # return over time, which is why the bottom is multiplied by the square root of 12.
    # Under 0.5 is weak, around 1 is good, above 2 is suspicious (probably a bug).
    spread = standard_deviation(monthly_returns)
    if spread == 0:
        return 0
    return (average(monthly_returns) * 12) / (spread * math.sqrt(12))


# Returns the biggest fall from any high point to a later low, as a fraction (0.25 means a 25% fall).
def max_drawdown(values):
    # Formula: walk through the values remembering the highest one so far.
    # At each step, the fall is (highest so far - value now) / highest so far.
    # Keep the biggest fall seen.
    highest_so_far = values[0]
    biggest_fall = 0
    for value in values:
        if value > highest_so_far:
            highest_so_far = value
        fall = (highest_so_far - value) / highest_so_far
        if fall > biggest_fall:
            biggest_fall = fall
    return biggest_fall


# Returns the change from each month to the next, as fractions (0.02 means up 2%).
def monthly_returns(values):
    # Formula: this month's value / last month's value - 1.
    # The list that comes back is one shorter, because the first month has nothing before it.
    returns = []
    for month in range(1, len(values)):
        returns.append(values[month] / values[month - 1] - 1)
    return returns


# Returns the steady yearly growth that would turn the first value into the last one (0.08 means 8% a year).
def annual_return(values):
    # Formula: (last value / first value) to the power of (12 / number of months), minus 1.
    # This is "compound" growth: each year's gain is added to the money before the next year starts.
    number_of_months = len(values) - 1
    growth = values[len(values) - 1] / values[0]
    return growth ** (12 / number_of_months) - 1
