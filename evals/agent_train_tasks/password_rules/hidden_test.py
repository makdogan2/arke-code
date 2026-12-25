import unittest
from validators import is_strong_password, signup_errors

class Hidden(unittest.TestCase):
    def test_each_missing_kind_makes_it_weak(self):
        self.assertFalse(is_strong_password("Abcdefgh"))   # no digit
        self.assertFalse(is_strong_password("abcdefg1"))   # no uppercase
        self.assertFalse(is_strong_password("ABCDEFG1"))   # no lowercase
        self.assertFalse(is_strong_password("12345678"))   # digits only

    def test_all_three_kinds(self):
        self.assertTrue(is_strong_password("aB3aB3aB"))
        self.assertTrue(is_strong_password("1234567aB"))

    def test_length_still_counts(self):
        self.assertFalse(is_strong_password("aB3aB3a"))

    def test_signup(self):
        self.assertEqual(signup_errors("ok_name", "abcdefgh"), ["weak password"])
