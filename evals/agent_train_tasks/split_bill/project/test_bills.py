import unittest

from bills import owes, split_bill, with_tip


class TestBills(unittest.TestCase):
    def test_even_split(self):
        self.assertEqual(split_bill(900, 3), [300, 300, 300])

    def test_tip(self):
        self.assertEqual(with_tip(1000, 10), 1100)

    def test_nobody(self):
        with self.assertRaises(ValueError):
            split_bill(1000, 0)

    def test_owes(self):
        self.assertEqual(owes(1000, 4, [250, 0, 100, 250]), [0, 250, 150, 0])

    def test_uneven_split(self):
        self.assertEqual(split_bill(1000, 3), [334, 333, 333])


if __name__ == "__main__":
    unittest.main()
