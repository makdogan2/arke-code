"""The Task record."""

from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from config import DEFAULT_PRIORITY, PRIORITIES


@dataclass
class Task:
    title: str
    due: Optional[date] = None
    priority: str = DEFAULT_PRIORITY
    tags: list = field(default_factory=list)
    done: bool = False

    def __post_init__(self):
        if self.priority not in PRIORITIES:
            raise ValueError(f"unknown priority: {self.priority}")
        self.title = self.title.strip()
        if not self.title:
            raise ValueError("a task needs a title")
