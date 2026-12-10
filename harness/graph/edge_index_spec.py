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
    index = EdgeIndex(lambda: None, lambda node: None)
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
        self.index = EdgeIndex(lambda: None, lambda node: None)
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
