import unittest
from readings import read_values
from report import spread

class Hidden(unittest.TestCase):
    def test_values(self):
        self.assertEqual(read_values("sensor,value\na,1\nb,2.5\n"), [1.0, 2.5])

    def test_malformed_skipped(self):
        self.assertEqual(read_values("a,1\nbroken\nc,x\nd,4"), [1.0, 4.0])

    def test_spread(self):
        self.assertEqual(spread("s,v\na,-2\nb,3"), 5)
