"""Stock value for the shop."""

from pricing import discounted


class Inventory:
    def __init__(self):
        self.items = {}  # name -> (unit price, quantity, discount percent)

    def add(self, name, price, quantity, discount=0):
        self.items[name] = (price, quantity, discount)

    def total_value(self):
        """Value of everything in stock after discounts."""
        return sum(discounted(price, discount) * qty
                   for price, qty, discount in self.items.values())
