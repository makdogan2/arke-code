import unittest

from validators import is_strong_password, is_valid_username, signup_errors


class TestValidators(unittest.TestCase):
    def test_usernames(self):
        self.assertTrue(is_valid_username("ada_1"))
        self.assertFalse(is_valid_username("1ada"))
        self.assertFalse(is_valid_username("ab"))

    def test_strong_password(self):
        self.assertTrue(is_strong_password("Abcdef12"))

    def test_too_short(self):
        self.assertFalse(is_strong_password("Ab1"))

    def test_good_signup(self):
        self.assertEqual(signup_errors("ada_1", "Abcdef12"), [])

    def test_only_lowercase_is_weak(self):
        self.assertFalse(is_strong_password("abcdefgh"))

    def test_bad_signup(self):
        self.assertEqual(signup_errors("1ada", "password"),
                         ["invalid username", "weak password"])


if __name__ == "__main__":
    unittest.main()
