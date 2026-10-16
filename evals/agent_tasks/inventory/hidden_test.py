import unittest
from inventory import Inventory
from pricing import discounted

class Hidden(unittest.TestCase):
    def test_discounted(self):
        self.assertEqual(discounted(200, 25), 150)
        self.assertEqual(discounted(80, 0), 80)
        self.assertEqual(discounted(80, 100), 0)

    def test_empty_inventory(self):
        self.assertEqual(Inventory().total_value(), 0)

    def test_no_discounts(self):
        inv = Inventory()
        inv.add("pen", 2, 10)
        self.assertEqual(inv.total_value(), 20)
