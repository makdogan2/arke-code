import unittest

from grades import average, letter


class TestGrades(unittest.TestCase):
    def test_average_keeps_fractions(self):
        self.assertEqual(average([90, 85]), 87.5)

    def test_boundaries(self):
        self.assertEqual(letter(90), "A")
        self.assertEqual(letter(80), "B")
        self.assertEqual(letter(79.5), "C")


if __name__ == "__main__":
    unittest.main()
