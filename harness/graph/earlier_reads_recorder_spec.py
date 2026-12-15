"""What a practice's read reads of a practice it reads after, held to what it declares there."""
from types import SimpleNamespace

from expects import contain, equal, expect
from mamba import before, context, describe, it

from harness.graph.earlier_reads import EarlierReads
from harness.graph.earlier_reads_recorder import EarlierReadsRecorder
from harness.graph.edge import Edge, EdgeType
from harness.graph.graph import Node, Source

# What a practice declares it reads of the practice it reads after: the owner of its members, the ends of owns edges,
# and the lines of its markdown model documents.
_DECLARED = EarlierReads(facts=frozenset({"owner"}), edge_kinds=frozenset({"owns"}), lines_in=frozenset({".md"}))


def _earlier_practice() -> SimpleNamespace:
    """A practice another reads after, holding a class that owns an operation of cart.py."""
    edges: list[Edge] = []
    practice = SimpleNamespace(key="clean_engineering")
    practice.reading = SimpleNamespace(graph=None, in_graph=SimpleNamespace(edge_index=SimpleNamespace(of=lambda: list(edges))))
    cart = Node(practice, {"type": "OoadClass", "node_id": "Cart", "name": "Cart"}, Source("src/cart.py", 1, 9))
    total = Node(practice, {"type": "Operation", "node_id": "Cart.total", "name": "total"}, Source("src/cart.py", 3, 4))
    total.data.update({"owner": "Cart", "body_text": "return 1"})
    edges.append(Edge(EdgeType.from_kind("owns"), cart, total))
    practice.cart, practice.total, practice.owns = cart, total, edges[0]
    return practice


def _left_out(read) -> list[str]:
    """What a read of the earlier practice reads that the declaration leaves out."""
    practice = _earlier_practice()
    with EarlierReadsRecorder([practice]) as recorder:
        read(practice)
    return recorder.reads["clean_engineering"].beyond(_DECLARED)


with describe("a practice's read of a practice it reads after"):
    with context("that reads only what it declares there"):
        with before.all:
            self.left_out = _left_out(lambda practice: (practice.total.get_fact("owner"), practice.owns.child.name, practice.total.source.file))

        with it("leaves out nothing"):
            expect(self.left_out).to(equal([]))

    with context("that reads a fact it does not declare"):
        with before.all:
            self.left_out = _left_out(lambda practice: practice.total.get_fact("body_text"))

        with it("names that fact"):
            expect(self.left_out).to(contain("the fact body_text"))

    with context("that reads every fact of a node at once"):
        with before.all:
            self.left_out = _left_out(lambda practice: practice.total.facts)

        with it("says it reads every fact of a node"):
            expect(self.left_out).to(contain("every fact of a node"))

    with context("that reads the lines of a node of a code file"):
        with before.all:
            self.left_out = _left_out(lambda practice: practice.total.source.start_line)

        with it("names the kind of file whose lines it reads"):
            expect(self.left_out).to(contain("the lines of .py files"))

    with context("that reads the facts of an edge it reads the ends of"):
        with before.all:
            self.left_out = _left_out(lambda practice: practice.owns.facts)

        with it("names the kind of edge whose facts it reads"):
            expect(self.left_out).to(contain("the facts of owns edges"))
