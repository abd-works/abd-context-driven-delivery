"""Measurements: a checkout's measured facts, the one way in to them. A caller records a figure against a target, reads
the latest fact of a node, or checks a target, and never builds the log, the commit history or the check behind it."""
from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from harness.metrics.commit_history import CommitHistory, GitCommitHistory
from harness.metrics.measure_types import MeasureType
from harness.metrics.measured_fact import CleanCodeMeasurement, MeasuredFact, PerformanceMeasurement
from harness.metrics.measured_fact_log import FACTS_FOLDER, MeasuredFactLog
from harness.metrics.target import Target
from harness.metrics.target_result import TargetResult


# What a fact says was measured when the product recording it gives no name of its own.
KNOWLEDGE_GRAPH = "cdd-knowledge-graph"


class TargetNamesNoDataset(Exception):
    """A speed or memory target asked to be measured that names no dataset to measure on."""

    def __init__(self, target: Target) -> None:
        super().__init__(f"the {target.type.name} target of {target.node_path} names no dataset to measure on")
        self.target = target


class Measurements:
    """The measured facts of the checkout at root, kept in its ``.context/measured-facts``, in the order its commits
    run. A fact is recorded on the head commit, as one of product: the generic name of what is measured, by default
    CDD's knowledge graph. It never names a computer, since facts are committed for good and may be public. history is
    git's by default; a unit spec hands a fake. Make one for each read: the commit order is asked of git once and kept."""

    def __init__(self, root: Path | str, history: CommitHistory | None = None, product: str = KNOWLEDGE_GRAPH) -> None:
        self._history = history or GitCommitHistory(root)
        self._log = MeasuredFactLog(Path(root) / FACTS_FOLDER, self._history)
        self._product = product

    def record(self, target: Target, figure: float, raised_by: str = "") -> TargetResult:
        """Record figure as the target's node's fact on the head commit, against the target's limit, and answer whether
        it meets the target; TargetNamesNoDataset for a speed or memory target with no dataset, FactAlreadyRecorded when
        the head commit already holds one for the node."""
        if not target.names_its_dataset:
            raise TargetNamesNoDataset(target)
        return TargetResult(target, self._log.record(self._fact(target, figure, raised_by)))

    def timed(self, target: Target, action: Callable[[], object]) -> TargetResult:
        """Time action once, in seconds, and record the time as ``record`` does."""
        started = time.perf_counter()
        action()
        return self.record(target, time.perf_counter() - started)

    def facts_of(self, node_path: str, type: MeasureType) -> list[MeasuredFact]:
        """The node's facts of type, oldest commit first; MeasuredFactLogUnreadable for a line that is no fact."""
        return self._log.facts_of(node_path, type)

    def latest(self, node_path: str, type: MeasureType) -> MeasuredFact | None:
        """The node's fact of type on the newest commit measured; none when none was recorded."""
        return self._log.latest(node_path, type)

    def latest_of_every_node(self) -> list[MeasuredFact]:
        """The latest fact of each node measured, one for each of its types, products and datasets, so a reader can put
        every fact on its node without knowing which nodes were measured."""
        return self._log.latest_of_every_node()

    def checked(self, target: Target, files: list[str] | None = None) -> TargetResult:
        """What the facts say of target: its latest fact and, when the node's files are given, the first commit after
        that fact that changed one of them."""
        fact = self.latest(target.node_path, target.type)
        stale_after = self._history.changed_after(fact.commit, files) if fact is not None and files else None
        return TargetResult(target, fact, stale_after)

    def _fact(self, target: Target, figure: float, raised_by: str) -> MeasuredFact:
        commit = self._history.head()
        if target.type.needs_dataset:
            return PerformanceMeasurement(target.node_path, target.type, figure, commit, target.limit, raised_by,
                                          product=self._product, dataset=target.dataset)
        return CleanCodeMeasurement(target.node_path, target.type, figure, commit, target.limit, raised_by)
