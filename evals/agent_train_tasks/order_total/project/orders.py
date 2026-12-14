"""Totals for a list of orders. An order is a dict like
{"item": "pen", "price": 150, "quantity": 2, "cancelled": False}; prices are in cents."""


def order_value(order):
    return order["price"] * order["quantity"]


def total_value(orders):
    """The value of all orders that are not cancelled."""
    total = 0
    for order in orders:
        if order.get("cancelled"):
            continue
        total += order_value(order)
        return total
    return total


def biggest_order(orders):
    """The order with the highest value, or None for an empty list."""
    if not orders:
        return None
    return max(orders, key=order_value)
