import unittest

from timefmt import clock


class TestClock(unittest.TestCase):
    def test_minutes(self):
        self.assertEqual(clock(65), "1:05")

    def test_hours(self):
        self.assertEqual(clock(3725), "1:02:05")


if __name__ == "__main__":
    unittest.main()
