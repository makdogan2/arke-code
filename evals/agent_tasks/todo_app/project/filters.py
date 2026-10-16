"""Pick tasks out of a list."""

from config import DUE_SOON_DAYS
from dates import is_due_soon, is_overdue


def open_tasks(tasks):
    return [t for t in tasks if not t.done]


def overdue(tasks, today):
    return [t for t in open_tasks(tasks) if is_overdue(t.due, today)]


def due_soon(tasks, today, days=DUE_SOON_DAYS):
    return [t for t in open_tasks(tasks) if is_due_soon(t.due, today, days)]


def with_tag(tasks, tag):
    tag = tag.lower()
    return [t for t in tasks if tag in (x.lower() for x in t.tags)]
