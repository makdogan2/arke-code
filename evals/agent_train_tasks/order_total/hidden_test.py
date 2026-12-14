import unittest
from orders import total_value

def order(price, quantity, **extra):
    return dict({"item": "thing", "price": price, "quantity": quantity}, **extra)

class Hidden(unittest.TestCase):
    def test_every_order_counts(self):
        self.assertEqual(total_value([order(100, 1), order(200, 2), order(5, 10)]), 550)

    def test_cancelled_in_the_middle(self):
        orders = [order(100, 1), order(999, 9, cancelled=True), order(200, 2)]
        self.assertEqual(total_value(orders), 500)

    def test_all_cancelled(self):
        self.assertEqual(total_value([order(100, 1, cancelled=True)] * 3), 0)

    def test_cancelled_false_and_missing_are_the_same(self):
        self.assertEqual(total_value([order(100, 1, cancelled=False), order(100, 1)]), 200)

    def test_quantity_zero(self):
        self.assertEqual(total_value([order(100, 0), order(7, 3)]), 21)
