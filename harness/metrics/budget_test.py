"""BudgetTest: what a heavy budget test calls to time or record a figure against a target on the current commit."""
from __future__ import annotations

import time
from collections.abc import Callable

from harness.metrics.commit_history import CommitHistory
from harness.metrics.measured_fact import MeasuredFact, PerformanceMeasurement
from harness.metrics.measured_fact_log import MeasuredFactLog
from harness.metrics.target import PerformanceTarget, Target
from harness.metrics.target_check import TargetResult


class TargetNamesNoDataset(Exception):
    """A speed or memory target a budget test was asked to measure that names no dataset to measure on."""

    def __init__(self, target: Target) -> None:
        super().__init__(f"the {target.type.name} target of {target.node_path} names no dataset to measure on")
        self.target = target


class BudgetTest:
    """Records one measured fact per target on the head commit of history, in log, taken on machine."""

    def __init__(self, log: MeasuredFactLog, history: CommitHistory, machine: str) -> None:
        self._log = log
        self._history = history
        self._machine = machine

    def recorded(self, target: Target, figure: float, raised_by: str = "") -> TargetResult:
        """Record figure as the target's node's fact on the head commit, against the target's limit, and answer whether
        it meets the target; TargetNamesNoDataset for a speed or memory target with no dataset."""
        if not target.names_its_dataset:
            raise TargetNamesNoDataset(target)
        fact = self._log.record(self._fact(target, figure, raised_by))
        return TargetResult(target, fact)

    def timed(self, target: Target, action: Callable[[], object]) -> TargetResult:
        """Time action once, in seconds, and record the time as ``recorded`` does."""
        started = time.perf_counter()
        action()
        return self.recorded(target, time.perf_counter() - started)

    def _fact(self, target: Target, figure: float, raised_by: str) -> MeasuredFact:
        commit = self._history.head()
        if isinstance(target, PerformanceTarget):
            return PerformanceMeasurement(target.node_path, target.type, figure, commit, target.limit, raised_by,
                                          machine=self._machine, dataset=target.dataset)
        fact_class = next(each for each in MeasuredFact.__subclasses__() if target.type in each.measure_types)
        return fact_class(target.node_path, target.type, figure, commit, target.limit, raised_by)
