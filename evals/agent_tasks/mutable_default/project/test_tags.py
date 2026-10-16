import unittest

from tags import add_tag


class TestTags(unittest.TestCase):
    def test_new_lists_are_independent(self):
        first = add_tag("Python")
        second = add_tag("Rust")
        self.assertEqual(first, ["python"])
        self.assertEqual(second, ["rust"])


if __name__ == "__main__":
    unittest.main()
