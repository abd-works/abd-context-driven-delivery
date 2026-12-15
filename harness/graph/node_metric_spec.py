"""The measured facts of a node, as its metrics: each latest fact the graph keeps on the node, shown with its limit."""
from expects import equal, expect
from mamba import before, context, description, it

from harness.graph.graph import Node, Source
from harness.graph.node_metric import MEASURED_FACTS, measured_metrics
from harness.graph.saved_graph import NodeIdentity

_RENAMED = {"type": "speed", "figure": 0.17, "unit": "s", "commit": "9e7bdf93b0000000000000000000000000000000",
            "limit": 0.3, "least": False, "product": "cdd-knowledge-graph", "dataset": "cdd-story-map"}
_EASY_TO_CHANGE = {"type": "maintainability", "figure": 12, "unit": "index", "commit": "9e7bdf93b0000000000000000000000000000000",
                   "limit": 20, "least": True}


def _step() -> Node:
    return Node(None, NodeIdentity(type="Then", node_id="rename-a-story/step-3", name="the story is renamed"), Source("a.test.md", 9, 9))


with description("a node's measured facts as metrics") as self:
    with before.each:
        self.step = _step()

    with it("should be none for a node nobody measured"):
        expect(measured_metrics(self.step)).to(equal([]))

    with context("with a speed fact within its limit and a maintainability fact below its least"):
        with before.each:
            self.step.set_fact(MEASURED_FACTS, [_RENAMED, _EASY_TO_CHANGE])

        with it("should say each figure with its dataset, its commit and its limit"):
            expect([metric.said for metric in measured_metrics(self.step)]).to(equal([
                "speed in s of cdd-knowledge-graph on dataset cdd-story-map, measured on commit 9e7bdf93b: 0.17, limit 0.3",
                "maintainability in index, measured on commit 9e7bdf93b: 12, limit 20 or higher, past the limit",
            ]))

        with it("should be none for a node below it, which holds no fact of its own"):
            below = Node(None, NodeIdentity(type="Then", node_id="rename-a-story/step-3/step-1", name="its scenarios stay"), Source("a.test.md", 10, 10))
            below._parent = self.step
            expect(measured_metrics(below)).to(equal([]))
