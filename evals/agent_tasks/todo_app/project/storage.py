"""Save tasks as one tab-separated line each."""

from dates import format_date, parse_date
from models import Task


def dumps(tasks):
    lines = []
    for t in tasks:
        due = format_date(t.due) if t.due else ""
        lines.append("\t".join([t.title, due, t.priority, ",".join(t.tags), "1" if t.done else "0"]))
    return "\n".join(lines)


def loads(text):
    tasks = []
    for line in text.splitlines():
        if not line.strip():
            continue
        title, due, priority, tags, done = line.split("\t")
        tasks.append(Task(title, parse_date(due) if due else None, priority,
                          [x for x in tags.split(",") if x], done == "1"))
    return tasks
