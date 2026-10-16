import unittest
from report import total_sales, best_seller

class Hidden(unittest.TestCase):
    def test_last_row_counts(self):
        self.assertEqual(best_seller("product,amount\na,1\nb,9"), "b")

    def test_header_only(self):
        self.assertEqual(total_sales("product,amount\n"), 0)
        self.assertIsNone(best_seller("product,amount"))

    def test_blank_lines(self):
        self.assertEqual(total_sales("product,amount\n\na,2\n\nb,3\n"), 5)
