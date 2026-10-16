import unittest
from accounts import AccountStore
from validators import normalize_email

class Hidden(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize_email(" A.B@Mail.CO "), "a.b@mail.co")
        with self.assertRaises(ValueError):
            normalize_email("not an email")

    def test_same_account_whatever_the_case(self):
        store = AccountStore()
        store.register("X@Y.COM", "X")
        with self.assertRaises(ValueError):
            store.register("x@y.com", "Other")
        self.assertEqual(len(store), 1)
        self.assertEqual(store.find("x@Y.com"), "X")
