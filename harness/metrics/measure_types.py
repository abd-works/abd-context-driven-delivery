"""MeasureType: what a target limits and a measured fact records, with its unit and which way is better."""
from __future__ import annotations

from dataclasses import dataclass


class UnknownMeasureType(Exception):
    """A measure type no target or fact can have, such as one misspelt in a target's notation."""

    def __init__(self, name: str) -> None:
        super().__init__(f"no measure type is called {name!r}: choose one of {', '.join(each.name for each in _EVERY)}")
        self.name = name


@dataclass(frozen=True)
class MeasureType:
    """One kind of figure a node is measured by: speed, memory, complexity, size, coupling, cohesion, duplication,
    maintainability or reuse. Its unit is the one every figure of it is kept in, and ``is_lower_better`` says whether a
    target is an upper limit (speed, memory, complexity) or a lower one (maintainability, reuse)."""

    name: str
    unit: str
    is_lower_better: bool = True
    needs_dataset: bool = False

    @classmethod
    def from_name(cls, name: str) -> MeasureType:
        """The measure type called name; UnknownMeasureType for any other."""
        found = next((type for type in _EVERY if type.name == name), None)
        if found is None:
            raise UnknownMeasureType(name)
        return found


SPEED = MeasureType("speed", "s", needs_dataset=True)
MEMORY = MeasureType("memory", "MB", needs_dataset=True)
COMPLEXITY = MeasureType("complexity", "paths")
SIZE = MeasureType("size", "lines")
COUPLING = MeasureType("coupling", "classes")
COHESION = MeasureType("cohesion", "groups")
DUPLICATION = MeasureType("duplication", "blocks")
MAINTAINABILITY = MeasureType("maintainability", "index", is_lower_better=False)
REUSE = MeasureType("reuse", "stories per thousand lines", is_lower_better=False)

_EVERY = (SPEED, MEMORY, COMPLEXITY, SIZE, COUPLING, COHESION, DUPLICATION, MAINTAINABILITY, REUSE)
