"""Ordering of tasks."""

from datetime import date

from config import PRIORITIES

FAR_FUTURE = date(9999, 12, 31)


def sort_key(task):
    """High priority first, then the earliest due date; undated tasks last."""
    return (PRIORITIES.index(task.priority), task.due or FAR_FUTURE, task.title.lower())


def ordered(tasks):
    return sorted(tasks, key=sort_key)
