"""Problems a person can fix. The message is shown on the page exactly as written."""
from __future__ import annotations

from dataclasses import dataclass


class Problem(Exception):
    """Something the person asked for cannot be done, and why."""


class AlreadyDone(Exception):
    """This exact form was already sent, so nothing new was saved."""

    def __init__(self, result: str) -> None:
        super().__init__(result)
        self.result = result


@dataclass(frozen=True)
class Shortage:
    item_id: int
    name: str
    wanted: int
    free: int

    @property
    def short(self) -> int:
        return self.wanted - self.free


class NotEnough(Problem):
    """One or more items fell short, so the whole reservation was refused."""

    def __init__(self, shortages: list[Shortage]) -> None:
        self.shortages = shortages
        parts = [f"{s.name}: you asked for {s.wanted}, {s.free} free" for s in shortages]
        super().__init__("Nothing was reserved. " + ". ".join(parts) + ".")
