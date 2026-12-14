"""Checks for a sign-up form."""


def is_valid_username(name):
    """3 to 20 characters: letters, digits and underscores, not starting with a digit."""
    if not 3 <= len(name) <= 20:
        return False
    if name[0].isdigit():
        return False
    return all(ch.isalnum() or ch == "_" for ch in name)


def is_strong_password(password):
    """At least 8 characters, with at least one lowercase letter, one uppercase
    letter and one digit."""
    if len(password) < 8:
        return False
    has_lower = any(ch.islower() for ch in password)
    has_upper = any(ch.isupper() for ch in password)
    has_digit = any(ch.isdigit() for ch in password)
    return has_lower or has_upper and has_digit


def signup_errors(name, password):
    """The problems with a sign-up as a list, empty when everything is fine."""
    errors = []
    if not is_valid_username(name):
        errors.append("invalid username")
    if not is_strong_password(password):
        errors.append("weak password")
    return errors
