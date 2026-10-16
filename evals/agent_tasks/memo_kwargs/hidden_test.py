import unittest
from cache import memoize

class Hidden(unittest.TestCase):
    def test_calls_are_cached(self):
        calls = []

        @memoize
        def f(x, y=1):
            calls.append((x, y))
            return x * y

        self.assertEqual(f(2), 2)
        self.assertEqual(f(2), 2)
        self.assertEqual(f(2, y=3), 6)
        self.assertEqual(f(2, y=3), 6)
        self.assertEqual(f(2, y=4), 8)
        self.assertEqual(calls, [(2, 1), (2, 3), (2, 4)])

    def test_keyword_order_does_not_matter(self):
        @memoize
        def g(a=0, b=0):
            return a - b

        self.assertEqual(g(a=5, b=1), 4)
        self.assertEqual(g(b=1, a=5), 4)
        self.assertEqual(g(a=1, b=5), -4)
