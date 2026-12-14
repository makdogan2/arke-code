import unittest

from cart import cart_total


class TestCart(unittest.TestCase):
    def test_plain_total(self):
        self.assertEqual(cart_total([(250, 2), (100, 1)]), 600)

    def test_empty_cart(self):
        self.assertEqual(cart_total([]), 0)

    def test_tax(self):
        self.assertEqual(cart_total([(1000, 1)], tax_rate=0.2), 1200)

    def test_ten_percent_off(self):
        self.assertEqual(cart_total([(250, 2), (100, 1)], discount_percent=10), 540)


if __name__ == "__main__":
    unittest.main()
