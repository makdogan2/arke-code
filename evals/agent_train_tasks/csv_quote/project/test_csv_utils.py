import unittest

from csv_utils import table, to_csv_line


class TestCsv(unittest.TestCase):
    def test_plain_fields(self):
        self.assertEqual(to_csv_line(["a", "b", "c"]), "a,b,c")

    def test_numbers(self):
        self.assertEqual(to_csv_line([1, 2.5]), "1,2.5")

    def test_comma_in_a_field(self):
        self.assertEqual(to_csv_line(["Smith, John", 42]), '"Smith, John",42')

    def test_quote_in_a_field(self):
        self.assertEqual(to_csv_line(['say "hi"', "x"]), '"say ""hi""",x')

    def test_table(self):
        self.assertEqual(table(["name", "age"], [["ada", 36]]), "name,age\nada,36\n")


if __name__ == "__main__":
    unittest.main()
