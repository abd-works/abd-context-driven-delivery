"""Target and its pairs: a limit of one measure type on one node, set by the person in the node's own source."""
from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from harness.metrics.measure_types import (
    COHESION,
    COMPLEXITY,
    COUPLING,
    DUPLICATION,
    MAINTAINABILITY,
    MEMORY,
    REUSE,
    SIZE,
    SPEED,
    MeasureType,
)


@dataclass(frozen=True)
class Target:
    """A limit of one measure type on the node of node_path, read from where it is written (source, such as
    ``story.test.md:52``), and measured on dataset when its type needs one. The latest measured fact of its type meets
    it when ``met_by`` that fact's figure."""

    node_path: str
    type: MeasureType
    limit: float
    dataset: str = ""
    source: str = ""

    measure_types: ClassVar[tuple[MeasureType, ...]] = ()
    """The measure types a target of this class may limit."""

    @classmethod
    def from_type(cls, node_path: str, type: MeasureType, limit: float, dataset: str = "", source: str = "") -> Target:
        """The target of the pair class whose measure types hold type, such as a PerformanceTarget for speed."""
        pair = next(target_class for target_class in Target.__subclasses__() if type in target_class.measure_types)
        return pair(node_path, type, limit, dataset, source)

    @property
    def names_its_dataset(self) -> bool:
        """Whether the target names the data it is measured on, or needs none: only speed and memory do."""
        return bool(self.dataset) or self.type not in PerformanceTarget.measure_types

    def met_by(self, figure: float) -> bool:
        """Whether figure keeps to the limit, by which way the type is better."""
        return self.type.is_within(figure, self.limit)

    def missed_by(self, figure: float) -> float:
        """How far figure is past the limit; 0 when it keeps to it."""
        return 0.0 if self.met_by(figure) else abs(figure - self.limit)

    def is_looser_than(self, limit: float) -> bool:
        """Whether this target allows more than limit, by which way the type is better: a raised budget."""
        return self.limit > limit if self.type.is_lower_better else self.limit < limit

    def wording(self) -> str:
        """The target as a person reads it, such as ``speed at most 0.3 s on dataset cdd-story-map``."""
        bound = "at most" if self.type.is_lower_better else "at least"
        on = f" on dataset {self.dataset}" if self.dataset else ""
        return f"{self.type.name} {bound} {self.limit:g} {self.type.unit}{on}"


class PerformanceTarget(Target):
    """A speed or memory target, which names the dataset it is measured on."""

    measure_types = (SPEED, MEMORY)


class ComplexityTarget(Target):
    """A limit on the paths through a function or a class's total complexity."""

    measure_types = (COMPLEXITY,)


class SizeTarget(Target):
    """A limit on the lines of a function, a class or a module's longest file."""

    measure_types = (SIZE,)


class CouplingTarget(Target):
    """A limit on the classes a class depends on, or the modules that import a module."""

    measure_types = (COUPLING,)


class CohesionTarget(Target):
    """A limit on the groups of methods of a class that share no data."""

    measure_types = (COHESION,)


class DuplicationTarget(Target):
    """A limit on the blocks of code a module repeats from another file."""

    measure_types = (DUPLICATION,)


class MaintainabilityTarget(Target):
    """A lower limit on a file's maintainability index."""

    measure_types = (MAINTAINABILITY,)


class ReuseTarget(Target):
    """A lower limit on the stories delivered for each thousand lines of production code."""

    measure_types = (REUSE,)
