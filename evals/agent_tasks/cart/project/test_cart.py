import unittest

from cart import Cart


class TestCart(unittest.TestCase):
    def test_adding_twice(self):
        cart = Cart({"apple": 3, "pear": 5})
        cart.add("apple", 2)
        cart.add("pear")
        cart.add("apple", 1)
        self.assertEqual(cart.items["apple"], 3)
        self.assertEqual(cart.total(), 14)


if __name__ == "__main__":
    unittest.main()
