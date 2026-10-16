"""Load CSV text without the csv module (no quoting needed here)."""


def rows(text):
    """Data rows as lists of strings; the first line is the header."""
    lines = [line for line in text.strip().splitlines() if line.strip()]
    return [line.split(",") for line in lines[1:-1]]
