import unittest

from convert import describe


class TestConvert(unittest.TestCase):
    def test_boiling(self):
        self.assertEqual(describe(100), "100.0 C = 212.0 F")


if __name__ == "__main__":
    unittest.main()
