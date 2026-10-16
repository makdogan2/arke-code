import unittest
from convert import celsius_to_fahrenheit, fahrenheit_to_celsius, describe

class Hidden(unittest.TestCase):
    def test_points(self):
        self.assertAlmostEqual(celsius_to_fahrenheit(0), 32)
        self.assertAlmostEqual(celsius_to_fahrenheit(-40), -40)
        self.assertAlmostEqual(celsius_to_fahrenheit(37), 98.6)

    def test_round_trip(self):
        for c in (-10, 0, 21.5, 100):
            self.assertAlmostEqual(fahrenheit_to_celsius(celsius_to_fahrenheit(c)), c)

    def test_describe(self):
        self.assertEqual(describe(21), "21.0 C = 69.8 F")
