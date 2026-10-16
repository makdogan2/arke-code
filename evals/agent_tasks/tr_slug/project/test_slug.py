import unittest

from slug import slugify, unique_slug


class TestSlug(unittest.TestCase):
    def test_ascii(self):
        self.assertEqual(slugify("Hello, World!"), "hello-world")

    def test_turkish_lowercase(self):
        self.assertEqual(slugify("çay ve şeker"), "cay-ve-seker")

    def test_unique(self):
        self.assertEqual(unique_slug("a b", {"a-b", "a-b-2"}), "a-b-3")


if __name__ == "__main__":
    unittest.main()
