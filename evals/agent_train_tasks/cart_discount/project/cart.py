"""A shopping cart that totals its items."""
from pricing import add_tax, apply_discount


def cart_total(items, discount_percent=0, tax_rate=0.0):
    """items is a list of (unit price in cents, quantity). The discount applies to the
    subtotal, the tax to the discounted amount."""
    subtotal = sum(price * quantity for price, quantity in items)
    return add_tax(apply_discount(subtotal, discount_percent), tax_rate)
