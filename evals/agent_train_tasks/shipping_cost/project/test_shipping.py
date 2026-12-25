import unittest

from shipping import order_shipping, parcel_weight, shipping_cost


class TestShipping(unittest.TestCase):
    def test_tiers(self):
        self.assertEqual(shipping_cost(500), 500)
        self.assertEqual(shipping_cost(3000), 900)
        self.assertEqual(shipping_cost(12000), 1500)

    def test_heaviest_parcel(self):
        self.assertEqual(shipping_cost(20000), 1500)

    def test_cannot_ship(self):
        for weight in (0, 20001):
            with self.assertRaises(ValueError):
                shipping_cost(weight)

    def test_parcel_weight(self):
        self.assertEqual(parcel_weight([(450, 2), (30, 1)]), 1030)

    def test_exactly_one_kilo(self):
        self.assertEqual(shipping_cost(1000), 500)

    def test_order(self):
        self.assertEqual(order_shipping([(450, 2)]), 500)


if __name__ == "__main__":
    unittest.main()
