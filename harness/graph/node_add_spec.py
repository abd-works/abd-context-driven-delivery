"""A new node added under a persistent node by the one operation the base node gives every kind: its own lines written
under the parent's heading at the place asked for, and the node taken by the knowledge graph as a read of those lines
gives it. An aggregate added to a bounded context of a DDD model document stands for every kind headed in a markdown
file (card beaf0683a530)."""

from expects import be, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.nodes import BoundedContext
from harness.graph.declared_kinds_spec_support import FileOnGraph
from harness.graph.node_add import NodeNotAddable
from harness.graph.persistent_node import OwnLinesNotWritten, PersistentNode

_ORDERING = "# Domain Model\n\n## Ordering | custom\n\n### Order\n\nAn order keeps its lines.\n\n### Basket\n\nWhat is not paid yet.\n\n"
_CATALOG = "## Catalog | custom\n\nWhat the shop sells.\n"
_CART = "### Cart\n\nWhat a customer fills.\n"


class _PlainContext(BoundedContext):
    """A bounded context whose tools add an aggregate alone, its lines written as the base node writes every kind's."""

    child_kinds = {"Aggregate": {"description": str}}
    child_written = PersistentNode.child_written
    child_lines = PersistentNode.child_lines


def _contexts_on_graph() -> FileOnGraph:
    """Two bounded contexts on a graph: one with two aggregates, and one with none yet."""
    return FileOnGraph("ddd", "shop/.context/domain-model.md", _ORDERING + _CATALOG)


def _context(on: FileOnGraph, path: str) -> BoundedContext:
    return _PlainContext(on.node(path).name, 1).standing_on(on.node(path))


def _refusal(edit) -> str:
    """What the refusal edit raises says."""
    try:
        edit()
    except NodeNotAddable as refused:
        return str(refused)
    return ""


with description("a new node added under a persistent node"):
    with before.each:
        self.on = _contexts_on_graph()

    with after.each:
        self.on.removed()

    with context("that holds no node yet"):
        with before.each:
            self.catalog = _context(self.on, "catalog")
            self.answer = self.catalog.added("Aggregate", "Cart", fields={"description": "What a customer fills."})

        with it("should write its lines under the parent's, one heading level below, every other line as it was"):
            expect(self.on.text).to(equal(f"{_ORDERING}{_CATALOG}\n{_CART}"))

        with it("should hold on the graph what a fresh read of the file gives"):
            expect(self.on.held).to(equal(self.on.read_afresh))

        with it("should be answered by the parent"):
            expect(self.answer).to(be(self.catalog))

        with it("should be the node a chat is told of"):
            expect(self.catalog._edited).to(be(self.on.node("catalog/cart")))

    with context("last, after the nodes the parent holds"):
        with before.each:
            _context(self.on, "ordering").added("Aggregate", "Cart", fields={"description": "What a customer fills."})

        with it("should write its lines after theirs"):
            expect(self.on.text).to(equal(f"{_ORDERING}{_CART}\n{_CATALOG}"))

        with it("should hold on the graph what a fresh read of the file gives"):
            expect(self.on.held).to(equal(self.on.read_afresh))

    with context("just before a node the parent holds"):
        with before.each:
            _context(self.on, "ordering").added("Aggregate", "Cart", before="ordering/basket", fields={"description": "What a customer fills."})

        with it("should write its lines just before that node's heading"):
            expect(self.on.text).to(equal(f"{_ORDERING}{_CATALOG}".replace("### Basket", f"{_CART}\n### Basket")))

        with it("should hold on the graph what a fresh read of the file gives"):
            expect(self.on.held).to(equal(self.on.read_afresh))

    with context("just before the first node the parent holds"):
        with it("should hold on the graph what a fresh read of the file gives"):
            _context(self.on, "ordering").added("Aggregate", "Cart", before="ordering/order")
            expect(self.on.held).to(equal(self.on.read_afresh))

    with context("with no description"):
        with it("should write its heading alone"):
            _context(self.on, "catalog").added("Aggregate", "Cart")
            expect(self.on.text).to(equal(f"{_ORDERING}{_CATALOG}\n### Cart\n"))


with description("a new node that cannot be added where it is asked to"):
    with before.each:
        self.on = _contexts_on_graph()
        self.ordering = _context(self.on, "ordering")

    with after.each:
        self.on.removed()

    with context("of a type its practice's schema does not put under the parent"):
        with it("should be refused, naming the type that holds it"):
            expect(_refusal(lambda: self.ordering.added("DomainEvent", "Order Paid"))).to(contain("the ddd schema puts a DomainEvent under"))

    with context("of a type the parent's kind adds none of"):
        with it("should be refused, naming the types it adds"):
            expect(_refusal(lambda: self.ordering.added("BoundedContext", "Returns"))).to(contain("no tool adds one", "Aggregate"))

    with context("of a name the parent already holds"):
        with it("should be refused in plain words, naming the node there by its kind and name"):
            expect(_refusal(lambda: self.ordering.added("Aggregate", "Basket"))).to(equal("cannot add an aggregate called Basket under Ordering: Ordering already holds an aggregate called Basket"))

    with context("with no name"):
        with it("should be refused in plain words, saying it needs one"):
            expect(_refusal(lambda: self.ordering.added("Aggregate", " "))).to(equal("cannot add an aggregate under Ordering: it needs a name"))

    with context("before a node the parent does not hold"):
        with it("should be refused, naming the nodes it holds"):
            expect(_refusal(lambda: self.ordering.added("Aggregate", "Cart", before="catalog/cart"))).to(contain("ordering/order, ordering/basket"))

    with context("with a field an add of its kind does not take"):
        with it("should be refused, naming the fields it takes"):
            expect(_refusal(lambda: self.ordering.added("Aggregate", "Cart", fields={"colour": "red"}))).to(contain("takes no colour", "takes description"))

    with context("with a field its format does not write"):
        with it("should be refused"):
            self.ordering.child_kinds = {"Aggregate": {"root": str}}
            expect(lambda: self.ordering.added("Aggregate", "Cart", fields={"root": "Cart"})).to(raise_error(OwnLinesNotWritten))

    with it("should leave the file as it was"):
        _refusal(lambda: self.ordering.added("Aggregate", "Basket"))
        expect(self.on.text).to(equal(_ORDERING + _CATALOG))
