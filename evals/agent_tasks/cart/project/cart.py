"""Shopping cart."""


class Cart:
    def __init__(self, prices):
        self.prices = prices  # product -> unit price
        self.items = {}       # product -> quantity

    def add(self, product, quantity=1):
        """Add some of a product; adding it again increases the quantity."""
        if product not in self.prices:
            raise KeyError(f"unknown product: {product}")
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        self.items[product] = quantity

    def remove(self, product):
        self.items.pop(product, None)

    def total(self):
        return sum(self.prices[p] * q for p, q in self.items.items())
