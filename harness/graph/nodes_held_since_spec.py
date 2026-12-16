"""The nodes a practice holds since a mark (``PracticeNodes.held_ids``, ``held_since_ids``), which a batch's edit
answers as the nodes it made: each held under an id none held at the mark, but a node held then under another id, as a
rename or a move holds its node again. An id let go of made none count as made (from the review of 5fa4d5351c19)."""

from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from harness.graph.graph import Graph, Node, Source
from harness.graph.location import Location
from harness.graph.node_names import NodeNames
from harness.graph.saved_graph import NodeIdentity
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue


def _class(in_graph, name: str, file: str = "shop/ledger.py") -> Node:
    """A class called name, read from file, held by the Clean Engineering part of the graph."""
    node = Node(in_graph.practice, NodeIdentity(type="OoadClass", node_id=f"OoadClass:{file}:{name}", name=name), Source(file, 1, 1))
    return in_graph.add(node, node.node_id, Location(file, 1, 1))


def _held_since(change) -> list[str]:
    """The ids of the nodes held since the mark taken before change made its change to a part holding Ledger and Till."""
    in_graph = Graph().practices.named("clean_engineering").reading.in_graph
    in_graph.source_root_path = Path(".")
    _class(in_graph, "Ledger")
    _class(in_graph, "Till")
    before = in_graph.held_ids()
    change(in_graph)
    return [node.node_id for node in in_graph.held_since_ids(before)]


with description("the nodes a practice holds since a mark") as self:
    with context("a class added"):
        with before.all:
            self.since = _held_since(lambda in_graph: _class(in_graph, "Book"))

        with it("should be the class added"):
            expect(self.since).to(equal(["OoadClass:shop/ledger.py:Book"]))

    with context("a class renamed"):
        with before.all:
            self.since = _held_since(lambda in_graph: NodeNames(in_graph).call(in_graph.node("OoadClass:shop/ledger.py:Ledger"), "Book"))

        with it("should be none, the class held again under its new id"):
            expect(self.since).to(equal([]))

    with context("a class renamed and another added"):
        with before.all:
            def renamed_and_added(in_graph) -> None:
                NodeNames(in_graph).call(in_graph.node("OoadClass:shop/ledger.py:Ledger"), "Book")
                _class(in_graph, "Shelf")

            self.since = _held_since(renamed_and_added)

        with it("should be the class added alone"):
            expect(self.since).to(equal(["OoadClass:shop/ledger.py:Shelf"]))

    with context("a class let go of and another added"):
        with before.all:
            def dropped_and_added(in_graph) -> None:
                in_graph.release(in_graph.node("OoadClass:shop/ledger.py:Till"))
                _class(in_graph, "Shelf")

            self.since = _held_since(dropped_and_added)

        with it("should be the class added"):
            expect(self.since).to(equal(["OoadClass:shop/ledger.py:Shelf"]))
