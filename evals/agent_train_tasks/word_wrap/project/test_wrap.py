import unittest

from wrap import indent, wrap, wrap_paragraph


class TestWrap(unittest.TestCase):
    def test_short_text_is_one_line(self):
        self.assertEqual(wrap("a bb ccc", 100), ["a bb ccc"])

    def test_empty_text(self):
        self.assertEqual(wrap("", 10), [])

    def test_long_word_gets_its_own_line(self):
        self.assertEqual(wrap("a incomprehensible b", 5), ["a", "incomprehensible", "b"])

    def test_indent(self):
        self.assertEqual(indent(["a", "b"], "> "), ["> a", "> b"])

    def test_lines_fit_the_width(self):
        self.assertEqual(wrap("aaa bbb", 6), ["aaa", "bbb"])

    def test_paragraph_with_prefix(self):
        self.assertEqual(wrap_paragraph("aaa bbb ccc", 8, "> "), "> aaa\n> bbb\n> ccc")


if __name__ == "__main__":
    unittest.main()
