"""The edges one practice holds, each kind in the order its edges were recorded (EdgeIndex): a node moved before another
under that node's parent, as a story dragged on the story map, without reading its files again."""

from expects import be_false, be_true, equal, expect
from mamba import before, context, description, it

from harness.graph.edge import EdgeIndex, EdgeType


class _Node:
    """A node the index joins: only its name, which the examples read the order by."""

    def __init__(self, name: str) -> None:
        self.name = name


def _children(index: EdgeIndex, parent: _Node) -> list[str]:
    return [edge.child.name for edge in index.from_parent("decomposedInto", parent)]


def _index_of(parents: dict[str, list[str]]) -> tuple[EdgeIndex, dict[str, _Node]]:
    """An index holding each parent's children in the order given, every node by its name."""
    nodes: dict[str, _Node] = {}
    index = EdgeIndex(lambda: None, lambda node: None, lambda node: None)
    kind = EdgeType("decomposedInto", 2, "direct")
    for parent, children in parents.items():
        held = nodes.setdefault(parent, _Node(parent))
        for child in children:
            index.record(kind, held, nodes.setdefault(child, _Node(child)))
    return index, nodes


with description("a practice's edges with a node moved before another"):
    with context("that sits under the same parent"):
        with before.all:
            self.index, self.nodes = _index_of({"Browse Catalogue": ["Search Books", "View Book", "Filter Books"]})
            self.moved = self.index.move_before("decomposedInto", self.nodes["Filter Books"], self.nodes["Search Books"])

        with it("should say it moved it"):
            expect(self.moved).to(be_true)

        with it("should hold the parent's children with the node first"):
            expect(_children(self.index, self.nodes["Browse Catalogue"])).to(equal(["Filter Books", "Search Books", "View Book"]))

    with context("that sits under another parent"):
        with before.all:
            self.index, self.nodes = _index_of({"Keep Wishlist": ["Add Book To Wishlist", "Share Wishlist"], "Fill Cart": ["Add Book To Cart", "Empty Cart"]})
            self.index.move_before("decomposedInto", self.nodes["Share Wishlist"], self.nodes["Add Book To Cart"])

        with it("should take the node from its old parent"):
            expect(_children(self.index, self.nodes["Keep Wishlist"])).to(equal(["Add Book To Wishlist"]))

        with it("should put the node under the other's parent, just before it"):
            expect(_children(self.index, self.nodes["Fill Cart"])).to(equal(["Share Wishlist", "Add Book To Cart", "Empty Cart"]))

        with it("should hang the node under its new parent"):
            expect(self.index.direct_parent(self.nodes["Share Wishlist"]).name).to(equal("Fill Cart"))

    with context("that no edge of the kind leads to"):
        with before.all:
            self.index, self.nodes = _index_of({"Browse Catalogue": ["Search Books"]})
            self.moved = self.index.move_before("decomposedInto", _Node("Lost Story"), self.nodes["Search Books"])

        with it("should say it moved nothing"):
            expect(self.moved).to(be_false)


with description("a practice's edges leaving one node"):
    with before.all:
        self.index = EdgeIndex(lambda: None, lambda node: None, lambda node: None)
        self.ledger, self.post, self.total, self.entry = _Node("Ledger"), _Node("post"), _Node("total"), _Node("Entry")
        self.index.record(EdgeType("owns", 2, "direct"), self.ledger, self.post)
        self.index.record(EdgeType("properties", 3, "grouped"), self.ledger, self.total)
        self.index.record(EdgeType("owns", 2, "direct"), self.entry, _Node("amount"))
        self.leaving = self.index.leaving(self.ledger)

    with it("should hold every kind's edges leaving it, each kind's in the order recorded"):
        expect([(edge.kind, edge.child.name) for edge in self.leaving]).to(equal([("owns", "post"), ("properties", "total")]))

    with context("that leaves no edge"):
        with it("should hold none"):
            expect(self.index.leaving(self.post)).to(equal([]))


# Issue 203: a node write dropped and moved edges by walking every edge of every practice, and each drop or move forgot
# the parent of every child and the path of every node, so the next lookup walked every edge again: one ooad-class
# member write dropped edges ninety times.
_MANY = 2000


def _many_children() -> tuple[EdgeIndex, dict[str, _Node], list[object], list[object]]:
    """An index of ten parents holding two thousand children between them, the places it forgot and the whole-index
    reads it made, each kept from then on."""
    placed: list[object] = []
    index = EdgeIndex(lambda: None, placed.append, placed.append)
    kind = EdgeType("decomposedInto", 2, "direct")
    nodes: dict[str, _Node] = {}
    for at in range(_MANY):
        parent = nodes.setdefault(f"epic-{at % 10}", _Node(f"epic-{at % 10}"))
        index.record(kind, parent, nodes.setdefault(f"story-{at}", _Node(f"story-{at}")))
    index.direct_parent(nodes["story-0"])
    placed.clear()
    reads: list[object] = []
    every = index.of
    index.of = lambda kind=None: (reads.append(kind), every(kind))[1]
    return index, nodes, placed, reads


with description("a practice's edges, many of them, with one node's edges dropped"):
    with before.all:
        self.index, self.nodes, self.placed, self.reads = _many_children()
        self.dropped = self.index.drop_touching([self.nodes["story-5"]])
        self.parent_after = self.index.direct_parent(self.nodes["story-15"])

    with it("should drop only the edges touching the node"):
        expect([(edge.parent.name, edge.child.name) for edge in self.dropped]).to(equal([("epic-5", "story-5")]))

    with it("should keep its parent's other children in order"):
        expect(_children(self.index, self.nodes["epic-5"])[:2]).to(equal(["story-15", "story-25"]))

    with it("should keep every other node under its parent"):
        expect(self.parent_after.name).to(equal("epic-5"))

    with it("should forget the places of the node and its parent's children alone"):
        expect(None in self.placed).to(be_false)

    with it("should read no other edge"):
        expect(self.reads).to(equal([]))


with description("a practice's edges, many of them, with a node moved before another"):
    with before.all:
        self.index, self.nodes, self.placed, self.reads = _many_children()
        self.index.move_before("decomposedInto", self.nodes["story-21"], self.nodes["story-12"])
        self.parent_after = self.index.direct_parent(self.nodes["story-21"])

    with it("should hang the node under the other's parent, just before it"):
        expect(_children(self.index, self.nodes["epic-2"])[:3]).to(equal(["story-2", "story-21", "story-12"]))

    with it("should take the node from its old parent"):
        expect("story-21" in _children(self.index, self.nodes["epic-1"])).to(be_false)

    with it("should know the node's new parent"):
        expect(self.parent_after.name).to(equal("epic-2"))

    with it("should forget the places of the two parents' children alone"):
        expect(None in self.placed).to(be_false)

    with it("should read no other edge"):
        expect(self.reads).to(equal([]))


with description("a practice's edges, many of them, with a node moved after every sibling under a parent"):
    with before.all:
        self.index, self.nodes, self.placed, self.reads = _many_children()
        self.index.move_last_under("decomposedInto", self.nodes["story-3"], self.nodes["epic-4"])

    with it("should put the node after the parent's last child"):
        expect(_children(self.index, self.nodes["epic-4"])[-2:]).to(equal(["story-1994", "story-3"]))

    with it("should forget the places of the two parents' children alone"):
        expect(None in self.placed).to(be_false)

    with it("should read no other edge"):
        expect(self.reads).to(equal([]))


with description("a practice's edges, many of them, with the edges a test names dropped"):
    with before.all:
        self.index, self.nodes, self.placed, self.reads = _many_children()
        self.index.drop(lambda edge: edge.child is self.nodes["story-7"])

    with it("should keep every other node under its parent without reading every edge again"):
        self.reads.clear()
        expect((self.index.direct_parent(self.nodes["story-17"]).name, self.reads)).to(equal(("epic-7", [])))

    with it("should forget the places of the node's parent's children alone"):
        expect(None in self.placed).to(be_false)


# Card bdf717056bba: a restore looked, for each of the 421,000 edges this repository's saved graph keeps, for one held
# between its ends, and found none, since a save lists each edge once; the looking cost about 0.4 s of every restore.
with description("a practice's edges restored from a saved graph"):
    with before.all:
        self.index = EdgeIndex(lambda: None, lambda node: None, lambda node: None)
        self.nodes = {name: _Node(name) for name in ("Browse Catalogue", "Search Books", "View Book")}
        kind = EdgeType("decomposedInto", 2, "direct")
        self.looked: list[str] = []
        looked_for = EdgeIndex._held_between
        EdgeIndex._held_between = lambda index, *ends: self.looked.append(ends[0]) or looked_for(index, *ends)
        try:
            self.index.restored_all([(kind, self.nodes["Browse Catalogue"], self.nodes[child], None) for child in ("Search Books", "View Book")])
        finally:
            EdgeIndex._held_between = looked_for

    with it("should hold each edge in the order saved"):
        expect(_children(self.index, self.nodes["Browse Catalogue"])).to(equal(["Search Books", "View Book"]))

    with it("should look for no edge held between the same ends"):
        expect(self.looked).to(equal([]))
