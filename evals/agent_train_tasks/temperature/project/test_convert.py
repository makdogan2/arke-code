import unittest

from convert import celsius_to_fahrenheit, describe, fahrenheit_to_celsius


class TestConvert(unittest.TestCase):
    def test_celsius_to_fahrenheit(self):
        self.assertAlmostEqual(celsius_to_fahrenheit(100), 212)
        self.assertAlmostEqual(celsius_to_fahrenheit(0), 32)

    def test_boiling_point(self):
        self.assertAlmostEqual(fahrenheit_to_celsius(212), 100)

    def test_freezing_point(self):
        self.assertAlmostEqual(fahrenheit_to_celsius(32), 0)

    def test_describe(self):
        self.assertEqual(describe(-3), "freezing")
        self.assertEqual(describe(20), "mild")
        self.assertEqual(describe(31), "hot")


if __name__ == "__main__":
    unittest.main()
