import unittest
from files import unique_name

class Hidden(unittest.TestCase):
    def test_next_counter(self):
        existing = ["report.txt", "report (1).txt"]
        self.assertEqual(unique_name("report.txt", existing), "report (2).txt")

    def test_lowest_free_counter(self):
        self.assertEqual(unique_name("a.txt", ["a.txt", "a (2).txt"]), "a (1).txt")

    def test_only_the_last_extension_moves(self):
        self.assertEqual(unique_name("archive.tar.gz", ["archive.tar.gz"]),
                         "archive.tar (1).gz")

    def test_dotfile(self):
        self.assertEqual(unique_name(".env", {".env"}), ".env (1)")

    def test_result_is_always_free(self):
        existing = set()
        for _ in range(5):
            name = unique_name("photo.jpg", existing)
            self.assertNotIn(name, existing)
            existing.add(name)
        self.assertEqual(existing, {"photo.jpg", "photo (1).jpg", "photo (2).jpg",
                                    "photo (3).jpg", "photo (4).jpg"})
