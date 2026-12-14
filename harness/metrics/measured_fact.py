"""MeasuredFact and its pairs: one figure of one measure type for one node on one commit."""
from __future__ import annotations

from collections.abc import Mapping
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

# What one line of the log holds: each field by its name.
FactRecord = Mapping[str, "str | float | None"]


@dataclass(frozen=True)
class MeasuredFact:
    """The figure of type measured for the node of node_path on commit. target_limit is the limit of the target it was
    measured against, if any, and raised_by the person's word when that limit was loosened. machine and dataset are kept
    by speed and memory facts alone."""

    node_path: str
    type: MeasureType
    figure: float
    commit: str
    target_limit: float | None = None
    raised_by: str = ""

    measure_types: ClassVar[tuple[MeasureType, ...]] = ()
    """The measure types a fact of this class records."""

    @classmethod
    def from_record(cls, record: FactRecord) -> MeasuredFact:
        """The fact a line of the log holds, of the pair class its type belongs to; KeyError for a field it lacks."""
        type = MeasureType.from_name(str(record["type"]))
        pair = next(fact_class for fact_class in MeasuredFact.__subclasses__() if type in fact_class.measure_types)
        limit = record.get("target_limit")
        fields = dict(node_path=str(record["node"]), type=type, figure=float(record["figure"]), commit=str(record["commit"]),
                      target_limit=None if limit is None else float(limit), raised_by=str(record.get("raised_by") or ""))
        return pair(**fields, **pair.own_fields(record))

    @classmethod
    def own_fields(cls, record: FactRecord) -> dict[str, str]:
        """The fields only this pair class keeps, read from record: none for most."""
        return {}

    @property
    def key(self) -> tuple[str, ...]:
        """What makes the fact one of a kind on its commit: one figure per node and type."""
        return (self.node_path, self.type.name)

    def record(self) -> dict[str, str | float | None]:
        """The fact as one line of the log writes it."""
        return {"node": self.node_path, "type": self.type.name, "figure": self.figure, "unit": self.type.unit,
                "commit": self.commit, "target_limit": self.target_limit, "raised_by": self.raised_by or None}


@dataclass(frozen=True)
class PerformanceMeasurement(MeasuredFact):
    """A speed or memory fact, which also names the machine and the dataset it was taken on."""

    machine: str = ""
    dataset: str = ""

    measure_types = (SPEED, MEMORY)

    @classmethod
    def own_fields(cls, record: FactRecord) -> dict[str, str]:
        return {"machine": str(record.get("machine") or ""), "dataset": str(record.get("dataset") or "")}

    @property
    def key(self) -> tuple[str, ...]:
        """One figure per node, type, machine and dataset on a commit."""
        return (self.node_path, self.type.name, self.machine, self.dataset)

    def record(self) -> dict[str, str | float | None]:
        return {**super().record(), "machine": self.machine, "dataset": self.dataset}


class ComplexityMeasurement(MeasuredFact):
    """A measured complexity figure."""

    measure_types = (COMPLEXITY,)


class SizeMeasurement(MeasuredFact):
    """A measured size figure."""

    measure_types = (SIZE,)


class CouplingMeasurement(MeasuredFact):
    """A measured coupling figure."""

    measure_types = (COUPLING,)


class CohesionMeasurement(MeasuredFact):
    """A measured cohesion figure."""

    measure_types = (COHESION,)


class DuplicationMeasurement(MeasuredFact):
    """A measured duplication figure."""

    measure_types = (DUPLICATION,)


class MaintainabilityMeasurement(MeasuredFact):
    """A measured maintainability figure."""

    measure_types = (MAINTAINABILITY,)


class ReuseMeasurement(MeasuredFact):
    """A measured reuse figure."""

    measure_types = (REUSE,)
