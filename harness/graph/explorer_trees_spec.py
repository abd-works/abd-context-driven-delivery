"""The explorer trees a filter keeps, as graph.explorer_trees and graph.explorer_branch answer them: one level of each
tree, each entry closed and counting the entries below it the filter keeps. The answer is the same as the whole tree
written out and then kept by the filter, but is worked out without writing out the whole tree, without working out
each node's file from the folder again, and without making the rules of a node it does not send (card 1e8d651968d6):
a Files app view of one file took 16.5-19.5 s on this repository's graph, and each view kept a rule object for every
node and rule it passed."""

import time
from pathlib import Path

from expects import be_below, equal, expect
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from harness.graph.graph import Graph
from harness.graph.node_filter import Filter
from harness.graph.violation import Finding
from harness.installation.data_class import data_of

_HERE = Path(__file__).resolve().parent
# A unit example's budget, in seconds.
_UNIT_BUDGET_SECONDS = 0.1
# The rule an operation runs that the shop's price operation breaks.
_BROKEN_RULE = "limit-operation-parameters"
# The filters a view asks with, one of each shape: every node, a file listed, a file listed in one format group,
# violations, a relationship, a node type, and a name.
_FILTERS = [
    {},
    {"paths": ["shop/price.py"]},
    {"paths": ["shop/cart.py"], "formats": ["code"]},
    {"formats": ["code"]},
    {"formats": ["markdown"]},
    {"violations": True},
    {"violations": True, "rules": [_BROKEN_RULE]},
    {"relationships": ["invokes"]},
    {"types": ["Operation"]},
    {"name": "amount"},
    {"practices": ["clean_engineering"], "paths": ["shop"]},
]


class _Shop:
    """A small Clean Engineering graph: a module of two classes in two files, their operations, a field the price
    class groups, an operation of the cart invoking one of the price, and that operation breaking a rule."""

    def __init__(self) -> None:
        self.graph = Graph()
        self.graph.reads.open(_HERE)
        self.part = self.graph.practices.named("clean_engineering").reading.in_graph
        edges = self.graph.edges
        self.module = self.part.add_file("Module", "shop", "shop")
        edges.link("owns", self.part.root, self.module)
        self.cart = self._class("shop/cart.py", "Cart", ["add", "total"])
        self.price = self._class("shop/price.py", "Price", ["amount"])
        edges.group("properties", self.price, self.part.add_file("Property", "shop/price.py/value", "value"))
        edges.relate("invokes", self.node("total"), self.node("amount"))
        amount = self.node("amount")
        amount.rules.entries[_BROKEN_RULE].record(Finding(amount, "too many"))
        self.part.root.tree.rebuild()

    def _class(self, file: str, name: str, operations: list[str]):
        held = self.part.add_file("OoadClass", file, name)
        self.graph.edges.link("owns", self.module, held)
        for operation in operations:
            self.graph.edges.link("owns", held, self.part.add_file("Operation", f"{file}/{operation}", operation))
        return held

    def node(self, name: str):
        return next(node for node in self.part.nodes() if node.name == name)

    def with_rules_made(self) -> list[str]:
        return sorted(node.name for node in self.part.nodes() if node.has_rules_made)

    def whole_tree_kept(self, wanted: dict) -> list[dict]:
        """The answer as the whole tree written out and then kept by the filter gives it."""
        kept = self.part.root.tree.serialize().kept_by(Filter(self.graph, wanted))
        return [] if kept is None else [data_of(kept.opened())]

    def whole_branch_kept(self, node, wanted: dict) -> dict:
        """A branch as the whole branch written out and then kept by the filter gives it."""
        entry = node.tree.serialize(via=node.parent)
        kept = entry.kept_by(Filter(self.graph, wanted))
        return data_of(kept.opened()) if kept is not None else data_of(type(entry)(node, label=entry.label))


with description("the explorer trees a filter keeps"):
    with context("with a shop whose cart invokes a price that breaks a rule"):
        with before.all:
            self.shop = _Shop()
            self.trees = {str(wanted): data_of(self.shop.graph.explorer_trees({"practices": ["clean_engineering"], **wanted})) for wanted in _FILTERS}
            self.branches = {str(wanted): data_of(self.shop.graph.explorer_branch(self.shop.cart.node_id, wanted)) for wanted in _FILTERS}
            self.made_by_views = self.shop.with_rules_made()

        with it("should make no rules for the nodes it passes, only keep those a finding made"):
            expect(self.made_by_views).to(equal(["amount"]))

        with it("should answer each filter's trees as the whole tree kept by the filter does"):
            expected = {str(wanted): self.shop.whole_tree_kept({"practices": ["clean_engineering"], **wanted}) for wanted in _FILTERS}
            expect(self.trees).to(equal(expected))

        with it("should answer each filter's branch as the whole branch kept by the filter does"):
            expected = {str(wanted): self.shop.whole_branch_kept(self.shop.cart, wanted) for wanted in _FILTERS}
            expect(self.branches).to(equal(expected))

        with it("should keep the cart's total as the way to the price it invokes when only the price's file is listed"):
            wanted = {"practices": ["clean_engineering"], "paths": ["shop/price.py"]}
            branch = data_of(self.shop.graph.explorer_branch(self.shop.cart.node_id, wanted))
            expect([child["label"] for child in branch["children"]]).to(equal(["total"]))

        with it("should answer a branch the filter keeps nothing of as its node alone"):
            branch = data_of(self.shop.graph.explorer_branch(self.shop.cart.node_id, {"name": "nothing"}))
            expect(branch).to(equal(self.shop.whole_branch_kept(self.shop.cart, {"name": "nothing"})))

    with context("with a module of five thousand operations in fifty files, one file listed"):
        with before.all:
            graph = Graph()
            graph.reads.open(_HERE)
            part = graph.practices.named("clean_engineering").reading.in_graph
            module = part.add_file("Module", "big", "big")
            graph.edges.link("owns", part.root, module)
            for number in range(50):
                held = part.add_file("OoadClass", f"big/c{number}.py", f"C{number}")
                graph.edges.link("owns", module, held)
                for index in range(100):
                    graph.edges.link("owns", held, part.add_file("Operation", f"big/c{number}.py/o{index}", f"o{index}"))
            part.root.tree.rebuild()
            started = time.perf_counter()
            self.trees = data_of(graph.explorer_trees({"paths": ["big/c7.py"]}))
            self.seconds = time.perf_counter() - started

        with it("should answer within a unit example's budget"):
            expect(self.seconds).to(be_below(_UNIT_BUDGET_SECONDS))
