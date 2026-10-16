import unittest

from shop import price


class TestPrice(unittest.TestCase):
    def setUp(self):
        price.cache.clear()

    def test_default_tax(self):
        self.assertEqual(price(100), 120.0)

    def test_keyword_arguments_matter(self):
        self.assertEqual(price(100), 120.0)
        self.assertEqual(price(100, tax=0), 100.0)
        self.assertEqual(price(100, discount=50), 60.0)


if __name__ == "__main__":
    unittest.main()
