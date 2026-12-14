"""The examples the metrics specs and story tests share: the rename step, its target, and its facts on c1 and c2, as
the scenarios of Hold Nodes To Measured Targets name them."""
from __future__ import annotations

from pathlib import Path

from harness.metrics.measure_types import MAINTAINABILITY, SPEED
from harness.metrics.measured_fact import CleanCodeMeasurement, MeasuredFact, PerformanceMeasurement
from harness.metrics.measured_fact_log import FACTS_FOLDER, MeasuredFactLog
from harness.metrics.measurements import Measurements
from harness.metrics.spec_support.fake_commit_history import FakeCommitHistory
from harness.metrics.target import Target

# The path identity of the Then step of the scenario Rename a story.
RENAME_STEP = "edit-story-map/change-stories/rename-story/rename-a-story/then-the-story-is-renamed-on-the-map"
RENAME_STEP_FILES = ["harness/graph/story_node.py"]
MODULE = "harness/metrics"

RENAME_TARGET = Target(RENAME_STEP, SPEED, 0.3, "cdd-story-map")
MAINTAINABILITY_TARGET = Target(MODULE, MAINTAINABILITY, 20)


def rename_speed(figure: float, commit: str, dataset: str = "cdd-story-map") -> PerformanceMeasurement:
    """A speed fact of the rename step, taken on jeff-laptop against the 0.3 s target."""
    return PerformanceMeasurement(RENAME_STEP, SPEED, figure, commit, 0.3, machine="jeff-laptop", dataset=dataset)


def module_maintainability(figure: float, commit: str) -> CleanCodeMeasurement:
    return CleanCodeMeasurement(MODULE, MAINTAINABILITY, figure, commit, 20)


def seed_measurements(project: Path, *facts: MeasuredFact,
                      commits: tuple[str, ...] = ("c1", "c2")) -> tuple[Measurements, FakeCommitHistory]:
    """The project's measurements over the commits given, on jeff-laptop, holding each fact already in its log, as the
    budget tests of earlier commits left them."""
    history = FakeCommitHistory(*commits)
    log = MeasuredFactLog(project / FACTS_FOLDER, history)
    for fact in facts:
        log.record(fact)
    return Measurements(project, history, machine="jeff-laptop"), history
