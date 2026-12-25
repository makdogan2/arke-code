import unittest
from wrap import wrap

TEXT = "the quick brown fox jumps over the lazy dog and keeps on running far away"

class Hidden(unittest.TestCase):
    def test_no_line_is_too_long(self):
        for width in range(7, 30):
            for line in wrap(TEXT, width):
                self.assertLessEqual(len(line), width, (width, line))

    def test_no_word_is_lost_or_moved(self):
        for width in (7, 12, 20):
            self.assertEqual(" ".join(wrap(TEXT, width)).split(), TEXT.split())

    def test_a_line_takes_as_many_words_as_fit(self):
        self.assertEqual(wrap("aaa bbb", 7), ["aaa bbb"])
        self.assertEqual(wrap("a b c d", 3), ["a b", "c d"])

    def test_one_char_short(self):
        self.assertEqual(wrap("aaa bbb", 6), ["aaa", "bbb"])

    def test_extra_spaces_collapse(self):
        self.assertEqual(wrap("a   b", 10), ["a b"])
