import unittest

from recent import RecentFiles


class TestRecent(unittest.TestCase):
    def test_most_recent_first(self):
        r = RecentFiles()
        for p in ["a.txt", "b.txt", "a.txt"]:
            r.open(p)
        self.assertEqual(r.items, ["a.txt", "b.txt"])

    def test_same_file_other_spelling(self):
        r = RecentFiles()
        r.open("C:/Work/Notes.txt")
        r.open("d.txt")
        r.open("c:\\work\\notes.TXT")
        self.assertEqual(r.items, ["c:\\work\\notes.TXT", "d.txt"])


if __name__ == "__main__":
    unittest.main()
