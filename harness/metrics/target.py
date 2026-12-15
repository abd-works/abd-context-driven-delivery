"""Target: a limit of one measure type on one node, set by the person in the node's own source."""
from __future__ import annotations

from dataclasses import dataclass

from harness.metrics.measure_types import MeasureType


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

    @property
    def names_its_dataset(self) -> bool:
        """Whether the target names the data it is measured on, or its type needs none: only speed and memory do."""
        return bool(self.dataset) or not self.type.needs_dataset

    def met_by(self, figure: float) -> bool:
        """Whether figure keeps to the limit, by which way the type is better."""
        return figure <= self.limit if self.type.is_lower_better else figure >= self.limit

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

