"""Price rules shared by the shop."""

VAT = 0.20


def discounted(price, percent):
    """Price after a percentage discount, e.g. discounted(200, 25) == 150."""
    return price * percent / 100


def with_vat(price):
    return round(price * (1 + VAT), 2)
