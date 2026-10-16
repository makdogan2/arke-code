import unittest
from textstats import word_count

class Hidden(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(word_count(""), 0)
        self.assertEqual(word_count("   "), 0)

    def test_tabs_and_runs(self):
        self.assertEqual(word_count("  a\t\tb   c\n\n"), 3)
