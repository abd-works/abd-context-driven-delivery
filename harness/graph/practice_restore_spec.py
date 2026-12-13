"""A practice's saved edges and violations held again (*PracticeRestore* ``links``), as a server holds its saved graph
when it starts: every edge between the nodes held, in the order it was saved, with its facts, and every violation on its
node, quickly however many there are. The cdd server's warm-up restored this repository's saved graph of 396 000 edges
in 18 s, 10 s of it in ``links``, each edge's ends found by asking every practice in turn, while every call it answered
waited for the interpreter (#207)."""

import time
from unittest.mock import patch

from expects import be_above, be_below, equal, expect
from mamba import before, context, description, it

from harness.agent_tools.thread_waits import BACKGROUND_RUNS
from harness.graph.edge import Edge, EdgeType
from harness.graph.graph import Graph
from harness.graph.saved_graph import PracticeChanges, SavedGraph, SavedNode, SavedPractice
from harness.graph.settled_heap import SETTLED_HEAP
from harness.graph.violation import Violation
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue

# A unit example's budget, in seconds.
_UNIT_BUDGET_SECONDS = 0.1
# Classes, each owning operations that call the next class's operations: tens of thousands of edges.
_CLASSES = 1_000
_OPERATIONS = 10
_OWNS = EdgeType("owns", 2, "direct")
_INVOKES = EdgeType("invokes", 12, "relationship")
_DESCRIBES = EdgeType("describedBy", 13, "relationship")
_STORY = "stories:Story:sell-books/fill-cart/add-book-to-cart"


def _node(node_id: str, name: str, node_type: str, practice: str = "clean_engineering") -> SavedNode:
    return SavedNode({"node_id": node_id, "name": name, "type": node_type, "practice": practice, "file": "src/shop.py", "line": 1, "end_line": 1, "stage": "", "facts": {}})


def _class(index: int) -> str:
    return f"clean_engineering:OoadClass:src/shop.py:Class{index}"


def _operation(index: int, operation: int) -> str:
    return f"clean_engineering:Operation:src/shop.py:run{operation}:Class{index}"


def _practice() -> SavedPractice:
    """A Clean Engineering practice of classes owning operations, each operation calling the same one of the next
    class from two lines, the last class's first operation described by a story of another practice, and a violation
    on every hundredth class."""
    nodes, edges, violations = [], [], []
    for index in range(_CLASSES):
        nodes.append(_node(_class(index), f"Class{index}", "OoadClass"))
        for operation in range(_OPERATIONS):
            nodes.append(_node(_operation(index, operation), f"run{operation}", "Operation"))
            edges.append(Edge(_OWNS, _class(index), _operation(index, operation)))
            if index + 1 < _CLASSES:
                edges.append(Edge(_INVOKES, _operation(index, operation), _operation(index + 1, operation), {"named_on": [str(operation + 3), str(operation + 9)]}))
        if index % 100 == 0:
            violations.append(Violation.from_data({"rule": "hide-inner-details", "practice": "clean_engineering", "node_id": _class(index), "subject": f"Class{index}", "location": "src/shop.py", "line": 1, "end_line": 1, "message": f"Class{index} shows its insides.", "severity": "error", "scope": "paths", "source": []}))
    edges.append(Edge(_DESCRIBES, _operation(_CLASSES - 1, 0), _STORY))
    return SavedPractice.from_fields("clean_engineering", "", {}, nodes, edges, violations)


def _pauses_holding(saved: SavedPractice) -> int:
    """How many times a graph holding saved gave way to other threads, counted in place of sleeping them."""
    with patch("harness.agent_tools.thread_waits.time.sleep") as sleep:
        Graph().practices.restore(SavedGraph([], {"clean_engineering": saved}))
    return sleep.call_count


def _held_edges(graph: Graph) -> dict[str, list[tuple]]:
    """Each kind's edges the practice holds, in the order they were recorded, as text, by the ids of their ends."""
    index = graph.practices.named("clean_engineering").reading.in_graph.edge_index
    return {kind: [repr((edge.parent.node_id, edge.child.node_id, edge.facts)) for edge in index.of(kind)] for kind in index.types}


def _saved_edges(saved: SavedPractice) -> dict[str, list[tuple]]:
    """Each kind's edges saved keeps, in the order it keeps them, as ``_held_edges`` writes them."""
    found: dict[str, list[str]] = {}
    for edge in saved.edges:
        found.setdefault(edge.type.kind, []).append(repr((edge.parent, edge.child, edge.facts)))
    return found


def _differing(held: dict[str, list[str]], saved: dict[str, list[str]]) -> list[str]:
    """The kinds whose edges held differ from those saved, in which or in their order."""
    return sorted(kind for kind in {*held, *saved} if held.get(kind) != saved.get(kind))


with description("a saved practice's edges and violations held again"):
    with before.all:
        self.saved = _practice()

    with context("given tens of thousands of edges between nodes held, one of them to another practice's node"):
        with before.all:
            stories = SavedPractice.from_fields("stories", "", {}, [_node(_STORY, "Add book to cart", "Story", "stories")], [], [])
            self.graph = Graph()
            self.graph.practices.restore(SavedGraph([], {"stories": stories, "clean_engineering": SavedPractice.from_fields("clean_engineering", "", {}, self.saved.nodes, [], [])}))
            in_graph = self.graph.practices.named("clean_engineering").reading.in_graph
            # As a saved graph is held (``GraphPractices.hold``), with the collector paused until the edges are held.
            with SETTLED_HEAP.paused():
                started = time.perf_counter()
                in_graph.restore.links(self.saved)
                self.seconds = time.perf_counter() - started

        with it("should hold every edge, in the order it was saved, with its facts"):
            expect(_differing(_held_edges(self.graph), _saved_edges(self.saved))).to(equal([]))

        with it("should give each node the violations saved on it"):
            in_graph = self.graph.practices.named("clean_engineering").reading.in_graph
            held = sorted((violation.node_id, violation.message) for node in in_graph.nodes() for violation in node.violations)
            expect(held).to(equal(sorted((violation.node_id, violation.message) for violation in self.saved.violations)))

        with it("should hold them within a unit example's budget"):
            expect(self.seconds).to(be_below(_UNIT_BUDGET_SECONDS))

    with context("held by a run in the background, such as the server's warm-up"):
        with before.all:
            with BACKGROUND_RUNS.running("warm-up"):
                self.pauses = _pauses_holding(self.saved)

        with it("should give way to the calls beside it between batches"):
            expect(self.pauses).to(be_above(10))

    with context("held on a thread that answers a call or makes an edit"):
        with before.all:
            self.pauses = _pauses_holding(self.saved)

        with it("should never give way"):
            expect(self.pauses).to(equal(0))


def _held_graph(saved: SavedPractice) -> Graph:
    """A graph holding saved's practice, edges and all, beside the stories practice holding the story it describes."""
    stories = SavedPractice.from_fields("stories", "", {}, [_node(_STORY, "Add book to cart", "Story", "stories")], [], [])
    graph = Graph()
    graph.practices.restore(SavedGraph([], {"stories": stories, "clean_engineering": SavedPractice.from_fields("clean_engineering", "", {}, saved.nodes, [], [])}))
    graph.practices.named("clean_engineering").reading.in_graph.restore.links(saved)
    return graph


with description("a worker's changes to a practice taken back by its graph"):
    with before.all:
        self.saved = _practice()

    with context("given changes dropping edges of tens of thousands held, one of them to another practice's node"):
        with before.all:
            self.graph = _held_graph(self.saved)
            self.dropped = [("owns", _class(3), _operation(3, 4)), ("invokes", _operation(7, 2), _operation(8, 2)), ("describedBy", _operation(_CLASSES - 1, 0), _STORY)]
            in_graph = self.graph.practices.named("clean_engineering").reading.in_graph
            started = time.perf_counter()
            in_graph.restore.changes(PracticeChanges.from_fields([], [], self.dropped, [], {}, None))
            self.seconds = time.perf_counter() - started

        with it("should drop each edge the changes name"):
            held = {(edge.kind, edge.parent.node_id, edge.child.node_id) for edge in self.graph.practices.named("clean_engineering").reading.in_graph.edge_index.of()}
            expect(sorted(held & set(self.dropped))).to(equal([]))

        with it("should keep every other edge, in the order it was saved"):
            dropped = {repr((parent, child, edge.facts)) for edge in self.saved.edges for kind, parent, child in self.dropped if (edge.type.kind, edge.parent, edge.child) == (kind, parent, child)}
            kept = {kind: [text for text in texts if text not in dropped] for kind, texts in _saved_edges(self.saved).items()}
            expect(_differing(_held_edges(self.graph), kept)).to(equal([]))

        with it("should find them by their ends, within a unit example's budget"):
            expect(self.seconds).to(be_below(_UNIT_BUDGET_SECONDS))
