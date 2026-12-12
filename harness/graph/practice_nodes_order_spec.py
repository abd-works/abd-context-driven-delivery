"""The nodes of a practice in source order, and those whose rules were made, kept as nodes come and go: after a refresh
only the nodes it held or placed are put in order, and only the nodes whose rules were made are asked for violations, the
answers being what reading every node would give (card 2f5349326f11)."""

from pathlib import Path

from expects import be_empty, equal, expect
from mamba import before, context, description, it

from harness.graph.graph import Graph, Node, Source
from harness.graph.saved_graph import NodeIdentity
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue


class _Operations:
    """The operations of a Clean Engineering part of a graph, each held by the file and line it is read from."""

    def __init__(self) -> None:
        self._graph = Graph()
        self._graph.reads.open(Path("."))
        self._practice = self._graph.practices.named("clean_engineering")
        self.in_graph = self._practice.reading.in_graph
        for file, line in (("shop/order.py", 9), ("shop/cart.py", 5), ("shop/order.py", 2)):
            self.hold(file, line)
        self.in_graph.put_in_source_order()

    def hold(self, file: str, line: int) -> Node:
        node = Node(self._practice, NodeIdentity(type="Operation", node_id=f"clean_engineering:Operation:{file}:{line}", name=f"{file}:{line}"), Source(file, line, line + 1))
        self.in_graph.hold(node)
        return node

    @property
    def names(self) -> list[str]:
        self.in_graph.put_in_source_order()
        return [node.name for node in self.in_graph.nodes("Operation")]

    def named(self, name: str) -> Node:
        return next(node for node in self.in_graph.nodes("Operation") if node.name == name)


with description("the nodes of a practice once they were put in source order"):
    with before.each:
        self.operations = _Operations()

    with it("should be in the order of their files and lines"):
        expect(self.operations.names).to(equal(["shop/cart.py:5", "shop/order.py:2", "shop/order.py:9"]))

    with it("should have each node held since in its place among them"):
        self.operations.hold("shop/order.py", 4)
        self.operations.hold("shop/bill.py", 1)
        expect(self.operations.names).to(equal(["shop/bill.py:1", "shop/cart.py:5", "shop/order.py:2", "shop/order.py:4", "shop/order.py:9"]))

    with it("should have a node given another file since in the place it has now"):
        moved = self.operations.named("shop/cart.py:5")
        moved.source = Source("shop/zoo.py", 5, 6)
        moved.files_changed()
        expect(self.operations.names[-1]).to(equal("shop/cart.py:5"))

    with context("with the rules of one node made"):
        with before.each:
            self.judged = self.operations.named("shop/order.py:2")
            self.judged.rules

        with it("should answer that node alone as one a violation can be on"):
            expect([node.name for node in self.operations.in_graph.ruled_nodes()]).to(equal(["shop/order.py:2"]))

        with it("should answer none once that node is let go of"):
            self.operations.in_graph.drop([self.judged])
            expect(self.operations.in_graph.ruled_nodes()).to(be_empty)
