import unittest

from colors import from_hex, mix, to_hex


class TestColors(unittest.TestCase):
    def test_white(self):
        self.assertEqual(to_hex((255, 255, 255)), "#ffffff")

    def test_two_digit_parts(self):
        self.assertEqual(to_hex((18, 52, 86)), "#123456")

    def test_from_hex(self):
        self.assertEqual(from_hex("#ff000a"), (255, 0, 10))
        self.assertEqual(from_hex("123456"), (18, 52, 86))

    def test_mix(self):
        self.assertEqual(mix((0, 0, 0), (255, 100, 1)), (127, 50, 0))

    def test_small_parts(self):
        self.assertEqual(to_hex((255, 0, 10)), "#ff000a")

    def test_round_trip(self):
        self.assertEqual(from_hex(to_hex((0, 128, 5))), (0, 128, 5))


if __name__ == "__main__":
    unittest.main()
