import unittest
from datetime import date

from app import TodoApp

TODAY = date(2026, 3, 10)


class TestTodoApp(unittest.TestCase):
    def setUp(self):
        self.app = TodoApp()
        self.app.add("pay rent", "2026-03-08", "high")
        self.app.add("call mum", "2026-03-10")
        self.app.add("dentist", "2026-03-12", tags=["health"])
        self.app.add("someday", None, "low")

    def test_overdue(self):
        self.assertEqual(self.app.overdue_titles(TODAY), ["pay rent"])

    def test_completed_tasks_are_not_overdue(self):
        self.app.complete("pay rent")
        self.assertEqual(self.app.overdue_titles(TODAY), [])


if __name__ == "__main__":
    unittest.main()
