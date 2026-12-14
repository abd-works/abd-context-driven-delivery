"""MeasuredFact: one figure of one measure type for one node on one commit, a PerformanceMeasurement for speed and
memory, a CleanCodeMeasurement for the code's own shape."""
from __future__ import annotations

from dataclasses import dataclass

from harness.metrics.measure_types import MeasureType


@dataclass(frozen=True)
class MeasuredFact:
    """The figure of type measured for the node of node_path on commit. target_limit is the limit of the target it was
    measured against, if any, and raised_by the person's word when that limit was loosened. product and dataset are kept
    by speed and memory facts alone."""

    node_path: str
    type: MeasureType
    figure: float
    commit: str
    target_limit: float | None = None
    raised_by: str = ""

    def record(self) -> dict[str, str | float | None]:
        """The fact as one line of the log writes it."""
        return {"node": self.node_path, "type": self.type.name, "figure": self.figure, "unit": self.type.unit,
                "commit": self.commit, "target_limit": self.target_limit, "raised_by": self.raised_by or None}


@dataclass(frozen=True)
class PerformanceMeasurement(MeasuredFact):
    """A speed or memory fact, which also names what was measured, by its product's generic name and never a computer's,
    and the dataset it was measured on."""

    product: str = ""
    dataset: str = ""

    def record(self) -> dict[str, str | float | None]:
        return {**super().record(), "product": self.product, "dataset": self.dataset}


class CleanCodeMeasurement(MeasuredFact):
    """A figure of the code's own shape: complexity, size, coupling, cohesion, duplication, maintainability or reuse,
    which is the same wherever it is taken and on every dataset."""
