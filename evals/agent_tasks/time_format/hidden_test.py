import unittest
from timefmt import clock

class Hidden(unittest.TestCase):
    def test_edges(self):
        self.assertEqual(clock(0), "0:00")
        self.assertEqual(clock(59.9), "0:59")
        self.assertEqual(clock(600), "10:00")
        self.assertEqual(clock(3600), "1:00:00")

    def test_negative(self):
        with self.assertRaises(ValueError):
            clock(-1)
