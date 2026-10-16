"""The todo app: keeps tasks and builds the daily report."""

import filters
import formatting
from dates import parse_date
from models import Task
from priorities import ordered


class TodoApp:
    def __init__(self):
        self.tasks = []

    def add(self, title, due=None, priority="normal", tags=()):
        task = Task(title, parse_date(due) if due else None, priority, list(tags))
        self.tasks.append(task)
        return task

    def complete(self, title):
        for t in self.tasks:
            if t.title == title and not t.done:
                t.done = True
                return t
        raise KeyError(title)

    def overdue_titles(self, today):
        return [t.title for t in ordered(filters.overdue(self.tasks, today))]

    def daily_report(self, today):
        return "\n".join([
            formatting.listing("Overdue", ordered(filters.overdue(self.tasks, today)), today),
            formatting.listing("Due soon", ordered(filters.due_soon(self.tasks, today)), today),
        ])
