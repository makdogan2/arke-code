import unittest
from config import parse

class Hidden(unittest.TestCase):
    def test_empty_value(self):
        self.assertEqual(parse("token ="), {"token": ""})

    def test_many_equals(self):
        self.assertEqual(parse("expr = a==b"), {"expr": "a==b"})

    def test_later_line_wins(self):
        self.assertEqual(parse("a=1\na=2"), {"a": "2"})
