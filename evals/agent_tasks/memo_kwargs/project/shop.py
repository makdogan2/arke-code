"""Prices for the shop."""

from cache import memoize


@memoize
def price(amount, tax=0.20, discount=0):
    """Final price: discount (percent) first, then tax; rounded to cents."""
    return round(amount * (1 - discount / 100) * (1 + tax), 2)
