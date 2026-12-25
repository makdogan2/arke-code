import unittest
from convert import celsius_to_fahrenheit, fahrenheit_to_celsius

class Hidden(unittest.TestCase):
    def test_known_points(self):
        self.assertAlmostEqual(fahrenheit_to_celsius(50), 10)
        self.assertAlmostEqual(fahrenheit_to_celsius(-40), -40)
        self.assertAlmostEqual(fahrenheit_to_celsius(98.6), 37)

    def test_round_trip(self):
        for c in (-30, -1.5, 0, 12, 37, 100):
            self.assertAlmostEqual(fahrenheit_to_celsius(celsius_to_fahrenheit(c)), c)

    def test_other_direction_untouched(self):
        self.assertAlmostEqual(celsius_to_fahrenheit(-40), -40)
