import unittest

from config import parse


class TestParse(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(parse("name = arke\n# comment\n\nport=8080"),
                         {"name": "arke", "port": "8080"})

    def test_value_with_equals(self):
        self.assertEqual(parse("url = https://x.dev/?a=1&b=2"),
                         {"url": "https://x.dev/?a=1&b=2"})


if __name__ == "__main__":
    unittest.main()
