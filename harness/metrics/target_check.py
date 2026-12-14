"""TargetCheck: whether the latest measured fact of a target's type meets it, and whether that fact is current."""
from __future__ import annotations

from dataclasses import dataclass

from harness.metrics.commit_history import CommitHistory
from harness.metrics.measured_fact import MeasuredFact
from harness.metrics.measured_fact_log import MeasuredFactLog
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


class TargetCheck:
    """Checks targets against the facts log keeps, with history to tell a stale fact."""

    def __init__(self, log: MeasuredFactLog, history: CommitHistory) -> None:
        self._log = log
        self._history = history

    def checked(self, target: Target, files: list[str] | None = None) -> TargetResult:
        """The result for target: its latest fact and, when files are given, the first commit after it that changed
        them."""
        fact = self._log.latest(target.node_path, target.type)
        stale_after = self._history.changed_after(fact.commit, files) if fact is not None and files else None
        return TargetResult(target, fact, stale_after)
