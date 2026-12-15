"""RecordsRestored. A saved graph's records made into a graph's nodes and the edges between them as its file is read
(*SavedGraphRecords*): each node once, straight from its record, and each edge as an association between the two nodes
it joins, found by the ids the record names, so no saved node, no edge between ids and no id string of an edge outlives
the record it was read from (card b9425cd866d9)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Callable

from harness.agent_tools.progress import report_progress
from harness.agent_tools.thread_waits import BACKGROUND_RUNS
from harness.graph.edge import EdgeFacts, EdgeRecord, EdgeType
from harness.graph.location import Location
from harness.graph.violation import Violation, ViolationData

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node, PracticeNodes
    from harness.graph.saved_graph import NodeFacts, NodeRecord
    from harness.guidance.guidance import PracticeGuidance

# How many edges between nodes already made are recorded at once: the graph records each batch in one go
# (``EdgeIndex.record_all``), and a batch is a few hundred kilobytes of references to nodes.
_EDGES_AT_ONCE = 10_000

# An edge as it is recorded: its type, the two nodes it joins, and its facts.
_Joined = tuple[EdgeType, "Node", "Node", "EdgeFacts | None"]
# An edge whose node at one end or both was not made yet when its record was read, that end named by its id.
_Waiting = tuple[EdgeType, "Node | str", "Node | str", "EdgeFacts | None"]
# The longest word a restore keeps one copy of: a name, a type, a file or a short fact. A longer text, such as an
# operation's body, is seldom written twice.
_SHARED_AT_MOST = 200


class SharedWords:
    """One copy of each short word the records of a saved graph name, kept while its file is read: each record is
    decoded on its own, so every node held its own copy of each fact's name, its type, its file and each short value,
    such as ``str`` or ``__init__``; main's graph held 70 MB of second copies of words it held already (card
    aef258b862b9)."""

    def __init__(self) -> None:
        self._held: dict[str, str] = {}

    def word(self, text: str) -> str:
        """The copy kept of text, the first one read; a text longer than a word is its own copy."""
        if len(text) > _SHARED_AT_MOST:
            return text
        return self._held.setdefault(text, text)

    def facts(self, facts: dict) -> dict:
        """facts with each name, and each word of its values, the copy kept: a list's words changed in place, a
        mapping made again with its names the kept copies."""
        word = self.word
        return {word(name): self._value(value) for name, value in facts.items()}

    def _value(self, value: object) -> object:
        kind = type(value)
        if kind is str:
            return self.word(value)
        if kind is list:
            for at, item in enumerate(value):
                if type(item) is str:
                    value[at] = self.word(item)
                elif type(item) in (list, dict):
                    value[at] = self._value(item)
            return value
        if kind is dict:
            return self.facts(value)
        return value


class RecordsRestored:
    """The records of one saved graph file, taken into graph as each is read: the practices held of those the file
    keeps (held), each opened on the root it was saved with under folder (opened), then its nodes, its edges and its
    violations. A practice's file comes before the next one's, and an edge may reach a node of a practice later in the
    file, so an edge whose end is not made yet waits, with every later edge of its parent's of the same kind, so each
    parent's edges of a kind are held in the order the file keeps them; they are recorded once every node is made
    (``finished``), as are the violations, each on its node. A restore that takes the file as the graph's whole state
    (takes_overlays) applies the overlays the file was saved with before its first practice, so each node carries the
    rules they add and keeps its violations of them."""

    def __init__(self, graph: Graph, held: dict[str, PracticeGuidance], folder: Path | None, opened: Callable[[PracticeGuidance, Path | None], None],
                 takes_overlays: bool = False) -> None:
        self._graph = graph
        self._takes_overlays = takes_overlays
        self._held = held
        self._folder = folder
        self._opened = opened
        # Each practice taken, with the root it was saved with, in the order the file keeps them.
        self.roots: dict[PracticeGuidance, Path | None] = {}
        self._part: PracticeNodes | None = None
        self._found = graph.practices.node_finder()
        self._joined: list[_Joined] = []
        self._waiting: list[_Waiting] = []
        # The parents, each by its node's ``id`` or the id no node was made of yet, and kinds of the edges waiting.
        self._waiting_groups: set[tuple[int | str, str]] = set()
        self._violations: list[Violation] = []
        self._words = SharedWords()

    def overlays(self, overlays: list[str]) -> None:
        """Apply the overlays the file was saved with, when this restore takes them: a node made before they apply
        carries none of their rules, so its saved violations of those rules are dropped (card 7c0f6f8571de)."""
        if self._takes_overlays:
            self._graph.overlays = overlays

    def practice(self, key: str, source_root: str, root_facts: NodeFacts) -> bool:
        """Open the practice called key on the root it was saved with, or folder when it was saved with none, holding the
        facts about it as a whole; whether the graph holds the practice, and so takes its records."""
        practice = self._held.get(key)
        if practice is None:
            return False
        self._record_joined()
        report_progress(f"Loading saved {key} nodes")
        root = Path(source_root) if source_root else self._folder
        self._opened(practice, root)
        self.roots[practice] = root
        part = self._part = practice.reading.in_graph
        if source_root:
            part.source_root_path = Path(source_root)
        part.root.data.update(root_facts)
        self._counted()
        return True

    def node(self, record: NodeRecord) -> None:
        """Make the node record keeps, once, a plain node holding its saved facts at the lines it was saved at; a node
        saved at line 0 is held at no line, as it was saved."""
        from harness.graph.graph import Node, Source

        part = self._part
        if part.holds(record["node_id"]):
            return
        words = self._words
        record["type"] = words.word(record["type"])
        record["name"] = words.word(record["name"])
        node = Node(part.practice, record, Source.from_root(part.source_root, Location(words.word(str(record.get("file") or "")), int(record.get("line") or 0), int(record.get("end_line") or 0))))
        part.hold(node, counted=False)
        node.stage = words.word(str(record.get("stage") or ""))
        facts = record.get("facts")
        node.data = words.facts(facts) if facts else {}
        part.files_changed(node)

    def edge(self, record: EdgeRecord) -> None:
        """Join the two nodes record names with an edge of its type and facts; wait while an end is not made yet, or an
        earlier edge of its parent's of the same kind waits."""
        edge_type = EdgeType.from_record(record)
        parent, child = self._found(record["parent"]), self._found(record["child"])
        group = (record["parent"] if parent is None else id(parent), edge_type.kind)
        if parent is None or child is None or group in self._waiting_groups:
            self._waiting_groups.add(group)
            self._waiting.append((edge_type, parent or record["parent"], child or record["child"], self._edge_facts(record)))
            return
        self._joined.append((edge_type, parent, child, self._edge_facts(record)))
        if len(self._joined) >= _EDGES_AT_ONCE:
            self._record_joined()

    def _edge_facts(self, record: EdgeRecord) -> EdgeFacts | None:
        facts = record.get("facts")
        return self._words.facts(facts) if facts else None

    def violation(self, record: ViolationData) -> None:
        """Keep the violation record names, for its node once every node is made, its file, rule and practice the copies
        kept."""
        words = self._words
        for name in ("location", "rule", "practice", "subject", "scope", "severity"):
            if type(record.get(name)) is str:
                record[name] = words.word(record[name])
        self._violations.append(Violation.from_data(record))

    def finished(self) -> None:
        """Record every edge that waited whose ends are both made now, in the order read, leaving out one whose end the
        file keeps no node of, as a restore always has; then give each node its saved violations in place of those it
        held. A run in the background, as the read of the rest of a graph taking its worker's whole answer, gives way
        between them (``BACKGROUND_RUNS``), as it does between the records it reads: done in one go, they held every
        call beside the take for a tenth of a second on a graph of a few thousand classes, more on a larger one (#228)."""
        self._record_joined()
        found = self._found
        waited = [(edge_type, parent, child, facts) for edge_type, parent_or_id, child_or_id, facts in BACKGROUND_RUNS.through(self._waiting)
                  if (parent := parent_or_id if not isinstance(parent_or_id, str) else found(parent_or_id)) is not None
                  and (child := child_or_id if not isinstance(child_or_id, str) else found(child_or_id)) is not None]
        self._waiting, self._waiting_groups = [], set()
        self._graph.edges.record_all(waited)
        self._restore_violations()
        self._counted()

    def _record_joined(self) -> None:
        if self._joined:
            self._graph.edges.record_all(self._joined)
            self._joined = []

    def _restore_violations(self) -> None:
        """Give each node the violations kept on it, in place of those it held, in the order the file keeps them."""
        by_node: dict[str, list[Violation]] = {}
        for violation in BACKGROUND_RUNS.through(self._violations):
            by_node.setdefault(violation.node_id, []).append(violation)
        self._violations = []
        for node_id, hits in BACKGROUND_RUNS.through(by_node.items()):
            node = self._found(node_id)
            if node is None:
                continue
            node.forget_rules()
            for violation in hits:
                node.rules.restore(violation)

    def _counted(self) -> None:
        """Count the nodes held as one change to the graph and its paths, not two for each node: a restore holds a
        hundred thousand (card 2f5349326f11)."""
        self._graph.build.changed()
        self._graph.paths.held()
