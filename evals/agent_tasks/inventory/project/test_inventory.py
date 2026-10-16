import unittest

from inventory import Inventory


class TestInventory(unittest.TestCase):
    def test_total_with_discount(self):
        inv = Inventory()
        inv.add("lamp", 40, 2)
        inv.add("desk", 200, 1, discount=25)
        self.assertEqual(inv.total_value(), 230)


if __name__ == "__main__":
    unittest.main()
