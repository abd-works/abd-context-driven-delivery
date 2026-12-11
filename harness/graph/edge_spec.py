"""An edge's facts (*Edge* ``keep_facts``): each value of a fact kept once, in the order it first came, however many
values the fact holds, as a class that calls another from thousands of lines keeps each line (card 60058fc5eccd: the
graph's worker spent two seconds of a one-file check keeping the facts of the edges it saved, each value looked for in
the list before it)."""

import time

from expects import be_below, equal, expect
from mamba import before, context, description, it

from harness.graph.edge import Edge, EdgeType

_KIND = EdgeType("calls", 3, "related")
# A unit example's budget, in seconds.
_UNIT_BUDGET_SECONDS = 0.1


class _Node:
    """A node an edge of the graph joins: only its id, which the saved edge names it by."""

    def __init__(self, node_id: str) -> None:
        self.node_id = node_id


with description("an edge's facts"):
    with context("given a fact's values with some twice"):
        with before.each:
            self.edge = Edge(_KIND, "a", "b", {"named_on": [12, 4, 12, 9]})
            self.edge.keep_facts({"named_on": [9, 30, 4]})

        with it("should keep each value once, in the order it first came"):
            expect(self.edge.facts).to(equal({"named_on": [12, 4, 9, 30]}))

    with context("given thousands of a fact's values"):
        with before.each:
            self.values = list(range(20_000))
            started = time.perf_counter()
            self.edge = Edge(_KIND, "a", "b", {"named_on": self.values})
            self.edge.keep_facts({"named_on": self.values[:10_000]})
            self.seconds = time.perf_counter() - started

        with it("should keep each of them"):
            expect(self.edge.facts["named_on"]).to(equal(self.values))

        with it("should keep them within a unit example's budget"):
            expect(self.seconds).to(be_below(_UNIT_BUDGET_SECONDS))

    with context("saved by the ids of its nodes, a value then added to the saved edge's fact"):
        with before.each:
            self.held = Edge(_KIND, _Node("p"), _Node("c"), {"named_on": [3, 1]})
            self.saved = self.held.saved
            self.saved.facts["named_on"].append(7)

        with it("should keep the values the edge held"):
            expect(self.saved.facts).to(equal({"named_on": [3, 1, 7]}))

        with it("should leave the edge of the graph as it was"):
            expect(self.held.facts).to(equal({"named_on": [3, 1]}))
