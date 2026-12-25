import unittest
from csv_utils import quote_field, to_csv_line

class Hidden(unittest.TestCase):
    def test_quotes_are_doubled(self):
        self.assertEqual(quote_field('5" disk'), '"5"" disk"')
        self.assertEqual(quote_field('"'), '""""')

    def test_comma_and_quote_together(self):
        self.assertEqual(quote_field('a,"b"'), '"a,""b"""')

    def test_line_break(self):
        self.assertEqual(quote_field("two\nlines"), '"two\nlines"')

    def test_plain_fields_stay_bare(self):
        self.assertEqual(quote_field("plain text"), "plain text")
        self.assertEqual(quote_field(""), "")

    def test_whole_line(self):
        self.assertEqual(to_csv_line(["a", 'b"c', "d,e"]), 'a,"b""c","d,e"')
