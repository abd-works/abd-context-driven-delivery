"""The edges a refresh keeps from a node it kept to a node it dropped, led to the node read again under the same identity
once the practice read its files. A refresh of the whole folder stopped with a KeyError when the read let go of the kept
node too, as one a model document no longer describes: its edge was gone before it was led (card 2f5349326f11)."""

from pathlib import Path

from expects import be_empty, equal, expect
from mamba import before, context, description, it

from harness.graph.edge import EdgeType
from harness.graph.graph import Graph, Node, Source
from harness.graph.saved_graph import NodeIdentity
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue

_CALLS = EdgeType("invokes", 3, "related")


def _operation(practice, name: str) -> Node:
    node = Node(practice, NodeIdentity(type="Operation", node_id=f"clean_engineering:Operation:shop/{name}.py:{name}", name=name), Source(f"shop/{name}.py", 1, 2))
    practice.reading.in_graph.hold(node)
    return node


with description("an edge a refresh keeps to a node it dropped, to lead to the node read again"):
    with before.each:
        graph = Graph()
        graph.reads.open(Path("."))
        practice = graph.practices.named("clean_engineering")
        self.in_graph = practice.reading.in_graph
        self.edges = self.in_graph.edge_index
        self.caller, called = _operation(practice, "pay"), _operation(practice, "total")
        self.edges.record(_CALLS, self.caller, called)
        self.in_graph.loading.carry(practice, self.edges.of("invokes")[0])
        self.in_graph.drop([called])
        self.again = _operation(practice, "total")

    with it("should lead to the node read again"):
        self.in_graph.loading.carry_edges()
        expect([edge.child is self.again for edge in self.edges.from_parent("invokes", self.caller)]).to(equal([True]))

    with context("whose other end the read let go of since"):
        with before.each:
            self.in_graph.drop([self.caller])
            self.edges.drop_touching([self.caller])

        with it("should be led nowhere, since it went with that node"):
            self.in_graph.loading.carry_edges()
            expect(self.edges.of("invokes")).to(be_empty)
