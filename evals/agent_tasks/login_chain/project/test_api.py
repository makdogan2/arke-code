import unittest

import api
from accounts import AccountStore


class TestApi(unittest.TestCase):
    def setUp(self):
        api.store = AccountStore()

    def test_register_then_login(self):
        self.assertEqual(api.handle({"action": "register", "email": "ada@example.com",
                                     "name": "Ada"}), (201, "created"))
        self.assertEqual(api.handle({"action": "login", "email": "ada@example.com"}),
                         (200, "welcome Ada"))

    def test_login_ignores_case_and_spaces(self):
        api.handle({"action": "register", "email": "Ada@Example.com", "name": "Ada"})
        self.assertEqual(api.handle({"action": "login", "email": " ada@EXAMPLE.com "}),
                         (200, "welcome Ada"))


if __name__ == "__main__":
    unittest.main()
