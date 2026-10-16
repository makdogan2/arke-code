"""Daily sensor report."""

from readings import read_values


def mean(text):
    values = read_values(text)
    return sum(values) / len(values)


def spread(text):
    values = read_values(text)
    return max(values) - min(values)


def summary(text):
    return f"mean {mean(text):.1f}, spread {spread(text):.1f}"
