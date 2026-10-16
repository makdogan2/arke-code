"""Input checks shared by the whole service."""

import re

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")


def normalize_email(email):
    """Trimmed and lowercased, so 'Ada@Example.COM ' and 'ada@example.com' are the
    same account. Raises ValueError for something that is not an email address."""
    email = email.strip()
    if not EMAIL.match(email.lower()):
        raise ValueError(f"invalid email: {email!r}")
    return email


def normalize_name(name):
    """Collapse inner whitespace; empty names are not allowed."""
    name = " ".join(name.split())
    if not name:
        raise ValueError("name is required")
    return name
