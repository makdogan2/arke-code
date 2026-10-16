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

    def test_quantities_add_up(self):
        cart = Cart({"a": 2, "b": 1})
        for qty in (4, 1, 2):
            cart.add("a", qty)
        cart.add("b", 3)
        self.assertEqual(cart.items, {"a": 7, "b": 3})
        self.assertEqual(cart.total(), 17)
