import unittest
from colors import from_hex, to_hex

class Hidden(unittest.TestCase):
    def test_padding(self):
        self.assertEqual(to_hex((0, 0, 0)), "#000000")
        self.assertEqual(to_hex((1, 2, 3)), "#010203")
        self.assertEqual(to_hex((15, 16, 255)), "#0f10ff")

    def test_always_seven_characters_and_lowercase(self):
        for color in [(0, 0, 0), (9, 99, 199), (171, 205, 239), (255, 255, 255)]:
            text = to_hex(color)
            self.assertEqual(len(text), 7, text)
            self.assertEqual(text, text.lower())
        self.assertEqual(to_hex((171, 205, 239)), "#abcdef")

    def test_round_trip(self):
        for color in [(0, 0, 0), (1, 16, 17), (200, 3, 77), (255, 254, 0)]:
            self.assertEqual(from_hex(to_hex(color)), color)

    def test_range_is_still_checked(self):
        for color in [(256, 0, 0), (0, -1, 0)]:
            with self.assertRaises(ValueError):
                to_hex(color)
