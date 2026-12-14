"""What the Performance overlay gives the knowledge graph: each target written in a node's own source, read onto that
node, with the latest measured fact the repository keeps for it, whether that fact is current, whether its limit was
raised without the person's word, and, for a target missed, the operations behind it to profile. Its rules then read
one fact on one node (``rules/__init__.py``)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.graph import Graph, Node
from harness.graph.pattern_overlays import GraphOverlay
from harness.guidance.guidance import PracticeGuidance
from harness.metrics.commit_history import CommitHistory, GitCommitHistory
from harness.metrics.measure_types import MeasureType, UnknownMeasureType
from harness.metrics.measured_fact import MeasuredFact
from harness.metrics.measured_fact_log import FACTS_FOLDER, MeasuredFactLog, MeasuredFactLogUnreadable
from harness.metrics.target import Target
from harness.metrics.target_check import TargetCheck

# The notation, in a Then step `(target: speed at most 0.3 s on dataset cdd-story-map)` and on a docstring line of its
# own `Target: memory at most 6 MB on dataset twenty-story-edits`.
_NOTATION = re.compile(
    r"\btarget:\s*(?P<type>[a-z]+)\s+at\s+(?P<bound>most|least)\s+(?P<limit>\d+(?:\.\d+)?)\s*(?P<unit>[A-Za-z]+)?"
    r"(?:\s+on\s+dataset\s+(?P<dataset>[\w.-]+))?",
    re.IGNORECASE,
)

TARGET_FACT = "performance_target"
LATEST_FACT = "latest_measurement"
STALE_FACT = "measurement_stale_after"
RAISED_FACT = "raised_without_person"
PROFILE_FACT = "operations_to_profile"
UNREADABLE_FACT = "measured_facts_unreadable"


def _file_of(node: Node) -> str:
    """The file the node is read from, named from the graph's folder; empty for a node read from none."""
    return node.source.file if node.source is not None and node.source.file else ""


@dataclass(frozen=True)
class WrittenTarget:
    """A target as its notation is written in a step or a docstring, before it is put on a node."""

    type_name: str
    limit: float
    unit: str
    dataset: str

    @classmethod
    def found_in(cls, text: str) -> WrittenTarget | None:
        """The target text writes, as `(target: speed at most 0.3 s on dataset cdd-story-map)` or
        `Target: memory at most 6 MB on dataset twenty-story-edits`; none when it writes none."""
        found = _NOTATION.search(text or "")
        if found is None:
            return None
        return cls(found["type"].lower(), float(found["limit"]), found["unit"] or "", found["dataset"] or "")

    def on(self, node_path: str, source: str) -> Target | None:
        """The target on the node of node_path; none when its type is no measure type."""
        try:
            type = MeasureType.from_name(self.type_name)
        except UnknownMeasureType:
            return None
        return Target.from_type(node_path, type, self.limit, self.dataset, source)


class PerformanceOverlay(GraphOverlay):
    """The Performance overlay's part of the graph: it adds no nodes, only facts on the Then steps of Stories and the
    operations of Clean Engineering that hold a target."""

    writes_facts = frozenset({TARGET_FACT, LATEST_FACT, STALE_FACT, RAISED_FACT, PROFILE_FACT, UNREADABLE_FACT})

    def __init__(self, pattern: PracticeGuidance, history: CommitHistory | None = None) -> None:
        super().__init__(pattern)
        self._history = history

    def read(self, graph: Graph) -> None:
        """Put each written target on its node, then what the repository's measured facts say of it."""
        if not graph.folder:
            return
        root = Path(graph.folder)
        history = self._history or GitCommitHistory(root)
        check = TargetCheck(MeasuredFactLog(root / FACTS_FOLDER, history), history)
        for node, target in self._targets(graph, root):
            missed = self._record(node, target, check)
            node.set_fact(PROFILE_FACT, self._operations_behind(node, graph) if missed else [])

    def _targets(self, graph: Graph, root: Path) -> list[tuple[Node, Target]]:
        found: list[tuple[Node, Target]] = []
        stories = graph.practices.loaded(Stories)
        if stories is not None and stories.reading.in_graph is not None:
            for step in stories.reading.in_graph.nodes("Then"):
                found.extend(self._target_of(step, str(step.get_fact("text") or step.name)))
        clean = graph.practices.loaded(CleanEngineering)
        if clean is not None and clean.reading.in_graph is not None:
            for operation in clean.reading.in_graph.nodes("Operation"):
                found.extend(self._target_of(operation, self._docstring_lines(operation, root)))
        return found

    def _target_of(self, node: Node, text: str) -> list[tuple[Node, Target]]:
        written = WrittenTarget.found_in(text)
        target = written.on(node.path, _file_of(node)) if written is not None else None
        return [] if target is None else [(node, target)]

    def _docstring_lines(self, operation: Node, root: Path) -> str:
        """The lines of the operation's source that start `Target:`, read from its file."""
        source = operation.source
        if source is None or not source.file:
            return ""
        try:
            lines = (root / source.file).read_text(encoding="utf-8").splitlines()[source.start_line - 1:source.end_line]
        except OSError:
            return ""
        return "\n".join(line for line in lines if line.strip().lower().startswith("target:"))

    def _record(self, node: Node, target: Target, check: TargetCheck) -> bool:
        """The target, its latest fact and whether that fact is current and raised without the person, as facts on
        node; answers whether the latest fact misses the target."""
        node.set_fact(TARGET_FACT, {"type": target.type.name, "limit": target.limit, "unit": target.type.unit,
                                    "dataset": target.dataset, "wording": target.wording(),
                                    "names_its_dataset": target.names_its_dataset})
        try:
            file = _file_of(node)
            result = check.checked(target, [file] if file else None)
        except MeasuredFactLogUnreadable as error:
            node.set_fact(UNREADABLE_FACT, str(error))
            return False
        fact = result.fact
        node.set_fact(LATEST_FACT, None if fact is None else {**fact.record(), "met": result.is_met, "summary": result.summary()})
        node.set_fact(STALE_FACT, "" if result.is_current or result.stale_after is None else result.stale_after)
        node.set_fact(RAISED_FACT, self.raised_without_person(target, fact))
        return fact is not None and not result.is_met

    def raised_without_person(self, target: Target, fact: MeasuredFact | None) -> str:
        """What says the target was loosened past the limit its latest fact was measured against, with no person's word
        recorded; empty when it was not."""
        if fact is None or fact.target_limit is None or fact.raised_by:
            return ""
        if target.is_looser_than(fact.target_limit):
            unit = target.type.unit
            return f"its limit went from {fact.target_limit:g} {unit} to {target.limit:g} {unit} with no person's word recorded"
        return ""

    def _operations_behind(self, step: Node, graph: Graph) -> list[str]:
        """The paths of the operations the steps of step's scenario invoke; for an operation, none but itself."""
        scenario = step.parent
        if step.type == "Operation" or scenario is None:
            return [step.path] if step.type == "Operation" else []
        steps = [scenario, *scenario.children]
        invoked = [edge.child.path for each in steps for edge in graph.edges.from_parent("invokes", each)]
        return list(dict.fromkeys(invoked))
