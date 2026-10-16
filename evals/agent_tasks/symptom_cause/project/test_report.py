import unittest

from report import mean, summary

EXPORT = """sensor,value
# morning
kitchen,20.5
kitchen,21.5

kitchen,22
"""


class TestReport(unittest.TestCase):
    def test_mean(self):
        self.assertAlmostEqual(mean(EXPORT), 21.333, places=3)

    def test_summary(self):
        self.assertEqual(summary(EXPORT), "mean 21.3, spread 1.5")


if __name__ == "__main__":
    unittest.main()
