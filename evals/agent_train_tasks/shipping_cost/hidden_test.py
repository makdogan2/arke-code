import unittest
from shipping import order_shipping, shipping_cost

class Hidden(unittest.TestCase):
    def test_both_limits_are_included(self):
        self.assertEqual(shipping_cost(1000), 500)
        self.assertEqual(shipping_cost(5000), 900)

    def test_just_above_the_limits(self):
        self.assertEqual(shipping_cost(1001), 900)
        self.assertEqual(shipping_cost(5001), 1500)

    def test_ends_of_the_range(self):
        self.assertEqual(shipping_cost(1), 500)
        self.assertEqual(shipping_cost(20000), 1500)
        for weight in (-5, 0, 20001):
            with self.assertRaises(ValueError):
                shipping_cost(weight)

    def test_order_at_the_second_limit(self):
        self.assertEqual(order_shipping([(4900, 1)]), 900)
