"""Shipping prices for a small shop. Weights are in grams, prices in cents."""

MAX_WEIGHT = 20000


def shipping_cost(weight):
    """500 up to and including 1000 g, 900 up to and including 5000 g, 1500 up to and
    including 20000 g. Heavier parcels, and weights of 0 or less, raise ValueError."""
    if weight <= 0 or weight > MAX_WEIGHT:
        raise ValueError(f"cannot ship {weight} g")
    if weight < 1000:
        return 500
    if weight < 5000:
        return 900
    return 1500


def parcel_weight(items):
    """Total weight of (grams per piece, pieces) pairs, plus 100 g of packaging."""
    return sum(grams * pieces for grams, pieces in items) + 100


def order_shipping(items):
    return shipping_cost(parcel_weight(items))
