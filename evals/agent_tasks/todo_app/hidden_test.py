import unittest
from datetime import date
from app import TodoApp
from dates import is_overdue, is_due_soon

TODAY = date(2026, 3, 10)

class Hidden(unittest.TestCase):
    def test_is_overdue(self):
        self.assertFalse(is_overdue(TODAY, TODAY))
        self.assertTrue(is_overdue(date(2026, 3, 9), TODAY))
        self.assertFalse(is_overdue(None, TODAY))

    def test_due_today_is_due_soon(self):
        self.assertTrue(is_due_soon(TODAY, TODAY, 3))
        self.assertFalse(is_due_soon(date(2026, 3, 9), TODAY, 3))

    def test_report(self):
        app = TodoApp()
        app.add("a", "2026-03-10")
        app.add("b", "2026-03-01", "high")
        self.assertEqual(app.daily_report(TODAY),
                         "Overdue:\n  [ ] b - due 2026-03-01 (9 days late) - high\n"
                         "Due soon:\n  [ ] a - due 2026-03-10 (today)")
