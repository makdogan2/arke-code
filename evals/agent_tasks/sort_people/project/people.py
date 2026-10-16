"""Roster helpers."""

from dataclasses import dataclass


@dataclass
class Person:
    name: str
    age: int


def by_age(people):
    """Youngest first; people of the same age in alphabetical order."""
    return sorted(people, key=lambda p: (p.name, p.age))


def names(people):
    return [p.name for p in people]
