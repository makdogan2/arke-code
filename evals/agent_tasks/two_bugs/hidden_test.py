import unittest
from grades import average, letter, report

class Hidden(unittest.TestCase):
    def test_report(self):
        self.assertEqual(report("Ada", [90, 90]), "Ada: 90.0 (A)")
        self.assertEqual(report("Bo", [59, 62]), "Bo: 60.5 (D)")

    def test_more_boundaries(self):
        self.assertEqual(letter(60), "D")
        self.assertEqual(letter(70), "C")
        self.assertEqual(letter(59.9), "F")
        self.assertEqual(letter(100), "A")

    def test_average(self):
        self.assertEqual(average([]), 0.0)
        self.assertEqual(average([1, 2]), 1.5)
