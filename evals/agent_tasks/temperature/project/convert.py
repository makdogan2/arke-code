"""Unit conversions."""


def celsius_to_fahrenheit(c):
    return c * 5 / 9 + 32


def fahrenheit_to_celsius(f):
    return (f - 32) * 5 / 9


def describe(c):
    """'21.0 C = 69.8 F' with one decimal."""
    return f"{c:.1f} C = {celsius_to_fahrenheit(c):.1f} F"
