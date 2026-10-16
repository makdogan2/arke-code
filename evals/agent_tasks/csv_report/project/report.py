"""Sales report."""

from reader import rows


def total_sales(text):
    """Sum of the 'amount' column (the second column)."""
    return sum(float(r[1]) for r in rows(text))


def best_seller(text):
    data = rows(text)
    return max(data, key=lambda r: float(r[1]))[0] if data else None
