import unittest
from cart import Cart

class Hidden(unittest.TestCase):
    def test_bad_quantity_changes_nothing(self):
        cart = Cart({"a": 1})
        cart.add("a", 2)
        with self.assertRaises(ValueError):
            cart.add("a", 0)
        self.assertEqual(cart.items, {"a": 2})

    def test_remove_then_add(self):
        cart = Cart({"a": 4})
        cart.add("a", 5)
        cart.remove("a")
        cart.add("a")
        self.assertEqual(cart.total(), 4)

    def test_unknown(self):
        with self.assertRaises(KeyError):
            Cart({}).add("x")
