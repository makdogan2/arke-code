import unittest
from bills import split_bill

class Hidden(unittest.TestCase):
    def test_shares_add_up(self):
        for total in (0, 1, 5, 100, 999, 1000, 12345):
            for people in range(1, 8):
                shares = split_bill(total, people)
                self.assertEqual(len(shares), people)
                self.assertEqual(sum(shares), total, (total, people))

    def test_shares_differ_by_at_most_one_cent(self):
        for total in (5, 100, 1000, 12345):
            for people in range(1, 8):
                shares = split_bill(total, people)
                self.assertLessEqual(max(shares) - min(shares), 1, (total, people))

    def test_the_first_people_pay_the_extra_cents(self):
        self.assertEqual(split_bill(100, 3), [34, 33, 33])
        self.assertEqual(split_bill(5, 3), [2, 2, 1])
        self.assertEqual(split_bill(2, 3), [1, 1, 0])

    def test_one_person_and_nobody(self):
        self.assertEqual(split_bill(777, 1), [777])
        for people in (0, -1):
            with self.assertRaises(ValueError):
                split_bill(100, people)
