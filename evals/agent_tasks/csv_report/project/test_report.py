import unittest

from report import total_sales

CSV = """product,amount
tea,12.5
coffee,30
cake,7.5
"""


class TestReport(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total_sales(CSV), 50.0)


if __name__ == "__main__":
    unittest.main()
