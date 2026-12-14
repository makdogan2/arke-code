import unittest
from cart import cart_total
from pricing import apply_discount

class Hidden(unittest.TestCase):
    def test_percent_of_the_price(self):
        self.assertEqual(apply_discount(2000, 25), 1500)
        self.assertEqual(apply_discount(100, 100), 0)
        self.assertEqual(apply_discount(100, 0), 100)

    def test_rounded_to_whole_cents(self):
        self.assertEqual(apply_discount(999, 10), 899)
        self.assertIsInstance(apply_discount(999, 10), int)

    def test_range_is_still_checked(self):
        for percent in (-1, 101):
            with self.assertRaises(ValueError):
                apply_discount(1000, percent)

    def test_discount_then_tax(self):
        self.assertEqual(cart_total([(1000, 2)], discount_percent=50, tax_rate=0.1), 1100)
