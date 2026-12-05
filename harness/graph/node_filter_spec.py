"""A filter collecting the nodes a view asks for from a practice's explorer tree: a chain of relationship edges, such as
operations each invoking the next, runs deeper than Python's call stack, as it does in a graph of a whole repository,
and the filter still walks it to the end (Ledger-5, card d81edcc29f06)."""

import sys

from expects import equal, expect
from mamba import before, description, it

from harness.graph.graph import Graph
from harness.graph.node_filter import Filter
import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds

# Deeper than the call stack a walk visiting each node's children by calling itself could reach.
_CHAIN = sys.getrecursionlimit() * 2


with description("a filter of a practice's explorer tree"):
    with description("with a chain of operations each invoking the next"):
        with before.all:
            self.graph = Graph()
            self.part = self.graph.practices.named("clean_engineering").reading.in_graph
            cart = self.part.add_file("OoadClass", "shop/cart.py", "Cart")
            self.graph.edges.link("owns", self.part.root, cart)
            operations = [self.part.add_file("Operation", f"shop/step{index}.py") for index in range(_CHAIN)]
            for caller, called in zip(operations, operations[1:]):
                self.graph.edges.link("owns", cart, caller)
                self.graph.edges.relate("invokes", caller, called)
            self.graph.edges.link("owns", cart, operations[-1])
            self.part.root.tree.rebuild()
            self.cart = cart
            self.last = operations[-1]

        with description("that collects the nodes read from the last operation's file"):
            with before.all:
                kept = Filter(self.graph, {"paths": [f"shop/step{_CHAIN - 1}.py"]})
                self.found = kept.collect([self.part.root])

            with it("should collect the last operation"):
                expect([found.node for found in self.found]).to(equal([self.last]))

        with description("that collects every operation"):
            with before.all:
                self.found = Filter(self.graph, {"types": ["Operation"]}).collect([self.part.root])

            with it("should collect each operation once"):
                expect(len(self.found)).to(equal(_CHAIN))

            with it("should name the class above the first operation as the way to it"):
                expect(self.found[0].ancestors[-1]).to(equal(self.cart.node_id))
