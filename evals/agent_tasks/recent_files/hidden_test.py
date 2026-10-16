import unittest
from recent import RecentFiles

class Hidden(unittest.TestCase):
    def test_limit(self):
        r = RecentFiles(limit=2)
        for p in ["a", "b", "c"]:
            r.open(p)
        self.assertEqual(r.items, ["c", "b"])

    def test_spelling_is_not_a_second_entry(self):
        r = RecentFiles(limit=3)
        r.open("X/a.py")
        r.open("x/b.py")
        r.open("x\\A.PY")
        self.assertEqual(r.items, ["x\\A.PY", "x/b.py"])

    def test_forget(self):
        r = RecentFiles()
        r.open("A")
        r.forget("a")
        self.assertEqual(r.items, [])
