"""A graph's practices letting go of the nodes they hold: as a session lets go of its graph (``GraphPractices.let_go``),
as the cdd server holds a worker's whole answer in place of the nodes it held (``GraphPractices.hold``), and as an
explorer tree placed whole again makes new groups in place of those it placed before. A graph is frozen out of the
collector's reach (*SettledHeap*), and a whole walk of the heap waits for a quiet stretch three times as long as the
last walk, so nodes freed only by the collector stayed in the cdd server, about 750 MB of this repository's graph, until
that stretch came: each node's ties to the others are broken as it is let go of, so reference counting frees it at once,
with the collector off (card 31d5f328a751)."""

import gc
import weakref

from expects import be_none, contain, equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from harness.graph.saved_graph import SavedGraph
from harness.graph.violation import Violation
import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds

# A rule an operation's type carries, which the shop's total breaks.
_BROKEN_RULE = "keep-operations-single-responsibility"
_SHOP_NAMES = ["shop", "Cart", "total", "Till", "charge"]


class _Shop:
    """A Clean Engineering graph of a shop module: a cart owning its total, a till owning its charge, which invokes the
    total, so the explorer tree places the total under the charge's invokes group as well; the total breaks a rule. Its
    explorer tree is placed, and only weak references to its nodes are kept."""

    def __init__(self) -> None:
        self.graph = Graph()
        part = self.graph.practices.named("clean_engineering").reading.in_graph
        nodes = {
            "shop": part.add_file("Module", "shop", "shop"),
            "Cart": part.add_file("OoadClass", "shop/cart.py", "Cart"),
            "total": part.add_file("Operation", "shop/cart_total.py", "total"),
            "Till": part.add_file("OoadClass", "shop/till.py", "Till"),
            "charge": part.add_file("Operation", "shop/till_charge.py", "charge"),
        }
        edges = self.graph.edges
        edges.link("owns", part.root, nodes["shop"])
        for parent, child in (("shop", "Cart"), ("Cart", "total"), ("shop", "Till"), ("Till", "charge")):
            edges.link("owns", nodes[parent], nodes[child])
        edges.relate("invokes", nodes["charge"], nodes["total"])
        nodes["total"].rules.restore(Violation.from_data({"rule": _BROKEN_RULE, "practice": "clean_engineering", "message": "does two things"}))
        part.root.tree.rebuild()
        self.groups = [weakref.ref(child) for node in nodes.values() for child in node.children if child.is_group]
        self.nodes = {name: weakref.ref(node) for name, node in nodes.items()}

    @property
    def part(self):
        return self.graph.practices.named("clean_engineering").reading.in_graph

    def alive(self) -> list[str]:
        """The names of the shop's nodes still alive."""
        return [name for name, node in self.nodes.items() if node() is not None]


class _CollectorOff:
    """The collector off while the block runs, as a graph frozen out of its reach is, and on again after."""

    def __enter__(self) -> None:
        gc.collect()
        gc.disable()

    def __exit__(self, *_failure) -> None:
        gc.enable()


with description("a graph's practices letting go of their nodes"):
    with context("with its explorer tree placed and its total breaking a rule"):
        with before.all:
            self.shop = _Shop()

        with it("should place the total under the charge's invokes group"):
            expect(self.shop.groups).not_to(equal([]))

        with it("should hold the total's violation"):
            expect([violation.rule for violation in self.shop.nodes["total"]().violations]).to(equal([_BROKEN_RULE]))

    with context("that are let go of, as a session lets go of its graph, with the collector off"):
        with before.all:
            with _CollectorOff():
                shop = _Shop()
                shop.graph.reads.let_go()
                shop.graph = None
                self.alive = shop.alive()
                self.groups_alive = sum(1 for group in shop.groups if group() is not None)

        with it("should free every node at once"):
            expect(self.alive).to(equal([]))

        with it("should free the groups its explorer tree made"):
            expect(self.groups_alive).to(equal(0))

    with context("that hold a saved graph's nodes in place of those they held, as the server holds a worker's whole answer, with the collector off"):
        with before.all:
            with _CollectorOff():
                self.shop = _Shop()
                self.shop.graph.practices.hold(SavedGraph.from_graph(self.shop.graph))
                self.alive = self.shop.alive()

        with it("should free every node it held before"):
            expect(self.alive).to(equal([]))

        with it("should hold the saved graph's nodes in their place"):
            expect([node.name for node in self.shop.part.nodes()]).to(contain(*_SHOP_NAMES))

        with it("should place the saved graph's nodes in its explorer tree"):
            expect([child.name for child in self.shop.part.root.children]).to(equal(["shop"]))

        with it("should hold the saved violation on the saved graph's total"):
            total = next(node for node in self.shop.part.nodes() if node.name == "total")
            expect([violation.rule for violation in total.violations]).to(equal([_BROKEN_RULE]))

    with context("that have their explorer tree placed whole again, with the collector off"):
        with before.all:
            with _CollectorOff():
                self.shop = _Shop()
                self.shop.part.root.tree._placed_whole = False
                self.shop.part.root.tree.rebuild()
                self.groups_alive = sum(1 for group in self.shop.groups if group() is not None)

        with it("should free the groups it placed before"):
            expect(self.groups_alive).to(equal(0))

        with it("should place the total under the charge's invokes group again"):
            charge = self.shop.nodes["charge"]()
            expect([held.name for child in charge.children if child.is_group for held in child.children]).to(equal(["total"]))

    with context("that are let go of while a caller still holds one of their nodes"):
        with before.all:
            shop = _Shop()
            self.total = shop.nodes["total"]()
            shop.graph.reads.let_go()

        with after.all:
            self.total = None

        with it("should still answer the node's name"):
            expect(self.total.name).to(equal("total"))

        with it("should answer that it sits under no node"):
            expect(self.total.parent).to(be_none)

        with it("should answer that no node sits under it"):
            expect(self.total.children).to(equal([]))

        with it("should answer that it holds no violation"):
            expect(self.total.violations).to(equal([]))


class _SessionAreas:
    """A session's areas as the graph's views ask for them (*NarrowedBy*): the node paths of every area, by practice."""

    def __init__(self, shown_areas: dict[str, list[str]]) -> None:
        self.shown_areas = shown_areas


_FILL_CART = {"stories": ["sell-books/fill-cart"]}


with description("a graph's practices narrowing a view's request to the session's areas"):
    with context("on a graph no session narrows"):
        with it("should leave the request as it is"):
            expect(Graph().practices.narrowed({"types": ["Story"]})).to(equal({"types": ["Story"]}))

    with context("on a graph a session holding areas narrows"):
        with before.each:
            self.practices = Graph().practices
            self.practices.narrowed_by = _SessionAreas(_FILL_CART)

        with it("should add the session's areas to the request"):
            expect(self.practices.narrowed({"types": ["Story"]})).to(equal({"types": ["Story"], "areas": _FILL_CART}))

        with it("should narrow a view that asks for nothing to the session's areas"):
            expect(self.practices.narrowed(None)).to(equal({"areas": _FILL_CART}))

        with it("should keep the areas a request names itself"):
            own = {"areas": {"stories": ["sell-books/pay"]}}
            expect(self.practices.narrowed(own)).to(equal(own))

    with context("on a graph a session holding no area narrows"):
        with it("should leave the request as it is, so the view shows the whole graph"):
            practices = Graph().practices
            practices.narrowed_by = _SessionAreas({})
            expect(practices.narrowed(None)).to(be_none)
