import unittest

from orders import biggest_order, total_value

PEN = {"item": "pen", "price": 150, "quantity": 2}
BOOK = {"item": "book", "price": 1200, "quantity": 1}
LAMP = {"item": "lamp", "price": 4000, "quantity": 1, "cancelled": True}


class TestOrders(unittest.TestCase):
    def test_no_orders(self):
        self.assertEqual(total_value([]), 0)

    def test_one_order(self):
        self.assertEqual(total_value([PEN]), 300)

    def test_cancelled_orders_do_not_count(self):
        self.assertEqual(total_value([LAMP, PEN]), 300)

    def test_biggest(self):
        self.assertEqual(biggest_order([PEN, BOOK])["item"], "book")
        self.assertIsNone(biggest_order([]))

    def test_two_orders(self):
        self.assertEqual(total_value([PEN, BOOK]), 1500)


if __name__ == "__main__":
    unittest.main()
