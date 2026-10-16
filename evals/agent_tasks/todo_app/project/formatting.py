"""Text output."""

from dates import days_left, format_date


def describe(task, today):
    parts = [("[x] " if task.done else "[ ] ") + task.title]
    if task.due:
        left = days_left(task.due, today)
        when = "today" if left == 0 else (f"in {left} days" if left > 0 else f"{-left} days late")
        parts.append(f"due {format_date(task.due)} ({when})")
    if task.priority != "normal":
        parts.append(task.priority)
    if task.tags:
        parts.append(" ".join("#" + t for t in task.tags))
    return " - ".join(parts)


def listing(title, tasks, today):
    if not tasks:
        return f"{title}: nothing"
    return "\n".join([f"{title}:"] + ["  " + describe(t, today) for t in tasks])
