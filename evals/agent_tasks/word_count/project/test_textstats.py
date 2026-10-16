import unittest

from textstats import word_count


class TestWordCount(unittest.TestCase):
    def test_single_spaces(self):
        self.assertEqual(word_count("the quick brown fox"), 4)

    def test_line_breaks(self):
        self.assertEqual(word_count("one\ntwo three"), 3)


if __name__ == "__main__":
    unittest.main()
