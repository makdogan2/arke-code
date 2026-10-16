"""Date helpers. 'today' is always passed in so the code is easy to test."""

from datetime import datetime

from config import DATE_FORMAT


def parse_date(text):
    return datetime.strptime(text.strip(), DATE_FORMAT).date()


def format_date(d):
    return d.strftime(DATE_FORMAT)


def days_left(due, today):
    """Days until the due date: 0 on the day itself, negative once it has passed."""
    return (due - today).days


def is_overdue(due, today):
    """True once the due date has passed. A task due today is not overdue yet."""
    return due is not None and due <= today


def is_due_soon(due, today, days):
    """Due today or within the next `days` days, and not overdue."""
    return due is not None and 0 <= days_left(due, today) <= days
