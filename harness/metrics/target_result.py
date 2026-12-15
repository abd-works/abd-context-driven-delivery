"""TargetResult: what the measured facts say of one target: its latest fact, whether that fact meets the target, and
whether a later commit changed the node since it was measured."""
from __future__ import annotations

from dataclasses import dataclass

from harness.metrics.measured_fact import MeasuredFact
from harness.metrics.target import Target


@dataclass(frozen=True)
class TargetResult:
    """What a check of target found: its latest fact, if any, and the first later commit that changed the node's files
    (stale_after), if any."""

    target: Target
    fact: MeasuredFact | None
    stale_after: str | None = None

    @property
    def is_measured(self) -> bool:
        return self.fact is not None

    @property
    def is_met(self) -> bool:
        return self.fact is not None and self.target.met_by(self.fact.figure)

    @property
    def is_current(self) -> bool:
        return self.fact is not None and self.stale_after is None

    def summary(self) -> str:
        """The result in one sentence: met, missed by how much, or not measured, and stale when it is."""
        target = self.target
        if not self.is_measured:
            return f"{target.node_path}: {target.wording()} is not measured"
        figure = f"{self.fact.figure:g} {target.type.unit} on {self.fact.commit}"
        verdict = "meets" if self.is_met else f"misses by {target.missed_by(self.fact.figure):g} {target.type.unit}"
        stale = f"; commit {self.stale_after} changed it since" if self.stale_after else ""
        return f"{target.node_path}: {figure} {verdict} {target.wording()}{stale}"
