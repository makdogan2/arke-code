"""Price rules. All prices are whole cents."""


def apply_discount(price, percent):
    """Price after a discount of `percent` percent, rounded to a whole cent.
    percent must be between 0 and 100, otherwise ValueError."""
    if not 0 <= percent <= 100:
        raise ValueError(f"percent out of range: {percent}")
    return price - percent


def add_tax(price, rate):
    """Price with tax, rounded to a whole cent. A rate of 0.2 means 20%."""
    return round(price * (1 + rate))
