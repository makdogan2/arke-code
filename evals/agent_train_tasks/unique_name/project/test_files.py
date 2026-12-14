import unittest

from files import is_hidden, split_extension, unique_name


class TestFiles(unittest.TestCase):
    def test_split_extension(self):
        self.assertEqual(split_extension("report.txt"), ("report", ".txt"))
        self.assertEqual(split_extension("notes"), ("notes", ""))
        self.assertEqual(split_extension(".gitignore"), (".gitignore", ""))

    def test_free_name_is_kept(self):
        self.assertEqual(unique_name("report.txt", ["other.txt"]), "report.txt")

    def test_name_without_extension(self):
        self.assertEqual(unique_name("notes", ["notes"]), "notes (1)")

    def test_hidden(self):
        self.assertTrue(is_hidden(".env"))
        self.assertFalse(is_hidden("env.txt"))

    def test_counter_goes_before_the_extension(self):
        self.assertEqual(unique_name("report.txt", ["report.txt"]), "report (1).txt")


if __name__ == "__main__":
    unittest.main()
