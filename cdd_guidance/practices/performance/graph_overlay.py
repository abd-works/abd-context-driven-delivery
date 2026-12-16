"""What the Performance overlay gives the knowledge graph: each target written in a node's own source, read onto that
node, with the latest measured fact the repository keeps for it, whether that fact is current, whether its limit was
raised without the person's word, and, for a target missed, the operations behind it to profile. Its rules then read
one fact on one node (``rules/__init__.py``)."""
from __future__ import annotations

import logging
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.graph import Graph, Node
from harness.graph.node_metric import MEASURED_FACTS
from harness.graph.pattern_overlays import GraphOverlay
from harness.metrics.commit_history import CommitHistoryUnreadable
from harness.metrics.measure_types import MeasureType, UnknownMeasureType
from harness.metrics.measured_fact import MeasuredFact
from harness.metrics.measured_fact_log import MeasuredFactLogUnreadable
from harness.metrics.measurements import Measurements
from harness.metrics.target import Target

_LOG = logging.getLogger(__name__)

_NOTATION = (
    r"target:\s*(?P<type>[a-z]+)\s+at\s+(?:most|least)\s+(?P<limit>\d+(?:\.\d+)?)\s*(?P<unit>[A-Za-z]+)?"
    r"(?:\s+on\s+dataset\s+(?P<dataset>[\w.-]+))?"
)
# In a Then step, in brackets: `(target: speed at most 0.3 s on dataset cdd-story-map)`.
_IN_STEP = re.compile(rf"\(\s*{_NOTATION}\s*\)", re.IGNORECASE)
# In a docstring, at the start of a line of its own: `Target: memory at most 6 MB on dataset twenty-story-edits`.
_IN_DOCSTRING = re.compile(rf"^[ \t]*{_NOTATION}", re.IGNORECASE | re.MULTILINE)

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
    def in_step(cls, text: str) -> WrittenTarget | None:
        """The target text, a step's words, writes in brackets, as `(target: speed at most 0.3 s on dataset
        cdd-story-map)`; none when it writes none, such as a step that quotes a docstring's target."""
        return cls._of(_IN_STEP.search(text))

    @classmethod
    def in_docstring(cls, text: str) -> WrittenTarget | None:
        """The target text, an operation's doc comment, writes on a line of its own, as `Target: memory at most 6 MB on
        dataset twenty-story-edits`; none when it writes none, such as a sentence that mentions one."""
        return cls._of(_IN_DOCSTRING.search(text))

    @classmethod
    def _of(cls, found: re.Match[str] | None) -> WrittenTarget | None:
        if found is None:
            return None
        return cls(found["type"].lower(), float(found["limit"]), found["unit"] or "", found["dataset"] or "")

    def on(self, node_path: str, source: str) -> Target | None:
        """The target on the node of node_path; none when its type is no measure type."""
        try:
            type = MeasureType.from_name(self.type_name)
        except UnknownMeasureType:
            return None
        return Target(node_path, type, self.limit, self.dataset, source)


class PerformanceOverlay(GraphOverlay):
    """The Performance overlay's part of the graph: it adds no nodes, only facts: what each target says on the Then
    steps of Stories and the operations of Clean Engineering that hold one, and the latest figures measured of a node
    on any node, whether it holds a target or not."""

    writes_facts = frozenset({TARGET_FACT, LATEST_FACT, STALE_FACT, RAISED_FACT, PROFILE_FACT, UNREADABLE_FACT, MEASURED_FACTS})

    def read(self, graph: Graph) -> None:
        """Put each written target on its node, then what the repository's measured facts say of it; and each node's
        latest measured figures on the node, which its metrics show."""
        if not graph.folder:
            return
        measurements = Measurements(graph.folder)
        targets = self.targets_in(graph)
        for node, target in targets:
            missed = self._record(node, target, measurements)
            node.set_fact(PROFILE_FACT, self.operations_behind(node, graph) if missed else [])
        self.put_measured(graph, measurements, [target for _, target in targets])

    def _measured_by_path(self, measurements: Measurements, targets: list[Target]) -> dict[str, list[dict]]:
        """The latest figures measured of each node, by its path: each fact's record, with the limit the node's target
        writes now, or the one the fact was measured against when the node holds no target, and whether that limit is a
        least. None when the facts cannot be read, which each target's node says (``UNREADABLE_FACT``)."""
        try:
            facts = measurements.latest_of_every_node()
        except (MeasuredFactLogUnreadable, CommitHistoryUnreadable) as error:
            _LOG.warning("no measured figure is shown on the graph: %s", error)
            return {}
        written = {(target.node_path, target.type.name, target.dataset): target.limit for target in targets}
        measured: dict[str, list[dict]] = {}
        for fact in facts:
            record = fact.record()
            limit = written.get((fact.node_path, fact.type.name, record.get("dataset", "")), fact.target_limit)
            measured.setdefault(fact.node_path, []).append({**record, "limit": limit, "least": not fact.type.is_lower_better})
        return measured

    def put_measured(self, graph: Graph, measurements: Measurements, targets: list[Target]) -> None:
        """Put the latest figures measured of each node on every node at its path, each with the limit of the node's
        target among targets, and take them off a node that has left the path they were measured at, as a renamed one."""
        measured = self._measured_by_path(measurements, targets)
        for in_graph in [practice.reading.in_graph for practice in graph.practices.opened.values() if practice.reading.in_graph is not None]:
            left = [node for node in in_graph.nodes() if node.data.get(MEASURED_FACTS) and node.path not in measured]
            for node in left:
                node.set_fact(MEASURED_FACTS, [])
            for path, figures in measured.items():
                for node in in_graph.nodes_at_path(path):
                    node.set_fact(MEASURED_FACTS, figures)

    @classmethod
    def targets_in(cls, graph: Graph) -> list[tuple[Node, Target]]:
        """Each target a Then step or an operation writes, with its node. An operation's is read from its doc comment as the
        graph holds it (its ``description``): reading its file instead read every operation's file again on each refresh
        of one."""
        found: list[tuple[Node, Target]] = []
        stories = graph.practices.loaded(Stories)
        if stories is not None and stories.reading.in_graph is not None:
            for step in stories.reading.in_graph.nodes("Then"):
                found.extend(cls._target_of(step, str(step.get_fact("text") or step.name), WrittenTarget.in_step))
        clean = graph.practices.loaded(CleanEngineering)
        if clean is not None and clean.reading.in_graph is not None:
            for operation in clean.reading.in_graph.nodes("Operation"):
                found.extend(cls._target_of(operation, str(operation.get_fact("description") or ""), WrittenTarget.in_docstring))
        return found

    @staticmethod
    def _target_of(node: Node, text: str, written_in: Callable[[str], WrittenTarget | None]) -> list[tuple[Node, Target]]:
        written = written_in(text)
        target = written.on(node.path, _file_of(node)) if written is not None else None
        return [] if target is None else [(node, target)]

    def _record(self, node: Node, target: Target, measurements: Measurements) -> bool:
        """The target, its latest fact and whether that fact is current and raised without the person, as facts on
        node; answers whether the latest fact misses the target."""
        node.set_fact(TARGET_FACT, {"type": target.type.name, "limit": target.limit, "unit": target.type.unit,
                                    "dataset": target.dataset, "wording": target.wording(),
                                    "names_its_dataset": target.names_its_dataset})
        try:
            file = _file_of(node)
            result = measurements.checked(target, [file] if file else None)
        except (MeasuredFactLogUnreadable, CommitHistoryUnreadable) as error:
            node.set_fact(UNREADABLE_FACT, str(error))
            return False
        node.set_fact(UNREADABLE_FACT, "")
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

    def operations_behind(self, step: Node, graph: Graph) -> list[str]:
        """The paths of the operations the steps of step's scenario invoke; for an operation, none but itself. The
        scenario and its steps are read from the direct edges of their practice, never from the explorer tree, whose
        ``parent`` places the practice's whole tree first: on this repository that placed every Stories node, 8.5 s of
        the first check after a start (card 94ec19ac1b39)."""
        if step.type == "Operation":
            return [step.path]
        scenario = graph.edges.direct_parent(step)
        if scenario is None:
            return []
        steps = [scenario, *graph.edges.direct_children(scenario)]
        invoked = [edge.child.path for each in steps for edge in graph.edges.from_parent("invokes", each)]
        return list(dict.fromkeys(invoked))
