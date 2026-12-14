"""The speed targets the scenarios of this repository write in their Then steps, as the knowledge graph holds them, and the
measured fact each figure taken against one is kept as. A heavy budget test reads its limit here, so the scenario is the
one place that states it, and a miss is a violation on the step that writes the target."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path

from cdd_guidance.practices.performance.graph_overlay import TARGET_FACT
from harness.graph.graph import Graph
from harness.metrics.measure_types import MeasureType
from harness.metrics.measured_fact_log import FactAlreadyRecorded
from harness.metrics.measurements import Measurements
from harness.metrics.target import Target

_REPOSITORY = Path(__file__).resolve().parents[1]


class NoTargetWritten(LookupError):
    """A scenario asked for its target that writes none, or that its scenarios file does not hold."""

    def __init__(self, scenario: str) -> None:
        super().__init__(f"no step of the scenario {scenario} writes a target")
        self.scenario = scenario


class WrittenTargets:
    """The targets the scenarios of one scenarios file of this repository write, the file read where it stands."""

    def __init__(self, scenarios_file: str) -> None:
        self._file = scenarios_file

    @cached_property
    def _steps(self) -> list[Target]:
        graph = Graph()
        graph.load_files(_REPOSITORY, ["stories"], [self._file])
        steps = [(node, node.get_fact(TARGET_FACT)) for node in graph.practices.opened["stories"].reading.in_graph.nodes()]
        return [Target(node.path, MeasureType.from_name(written["type"]), written["limit"], written["dataset"], node.source.file) for node, written in steps if written]

    def of(self, scenario: str) -> Target:
        """The target a step of the scenario at the path scenario writes. Each And line under that step holds the fact
        too, so the step itself is the one with the shortest path."""
        targets = [target for target in self._steps if target.node_path.startswith(f"{scenario}/")]
        if not targets:
            raise NoTargetWritten(scenario)
        return min(targets, key=lambda target: len(target.node_path))

    def missed(self, scenario: str, seconds: float) -> str:
        """Keep seconds as the measured fact of the scenario's target on this repository's head commit, and answer how it
        missed the target; empty when it met it. A commit keeps one figure, so a second run on it is only judged."""
        target = self.of(scenario)
        try:
            Measurements(_REPOSITORY).record(target, round(seconds, 3))
        except FactAlreadyRecorded:
            pass
        return "" if target.met_by(seconds) else f"{seconds:.2f} s, and the target is {target.wording()}"
