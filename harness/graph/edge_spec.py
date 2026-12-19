"""An edge's facts (*Edge* ``keep_facts``): each value of a fact kept once, in the order it first came, however many
values the fact holds, as a class that calls another from thousands of lines keeps each line (card 60058fc5eccd: the
graph build spent two seconds of a one-file check keeping the facts of the edges it saved, each value looked for in
the list before it)."""

import time

from expects import be_below, equal, expect
from mamba import before, context, description, it

from harness.graph.edge import Edge, EdgeIndex, EdgeType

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


# Card 2f5349326f11: a refresh leads an edge into a node it read again to the node read under the same identity, so the
# edges a parent holds keep their order and their facts, and the file that holds the parent links nothing again.
_CALLS = EdgeType("calls", 3, "related")


def _index_of_calls(*children: _Node) -> tuple[EdgeIndex, _Node]:
    """An index holding a call from one caller to each of children, in their order, each with its line as a fact."""
    index = EdgeIndex(lambda: None, lambda node: None, lambda node: None)
    caller = _Node("caller")
    for line, child in enumerate(children, start=1):
        index.record(_CALLS, caller, child, {"named_on": [line]})
    return index, caller


with description("an edge led to the node read again under its child's identity"):
    with context("given a caller's calls to three members, the middle one read again"):
        with before.each:
            self.first, self.middle, self.last, self.again = _Node("first"), _Node("middle"), _Node("last"), _Node("middle")
            self.index, self.caller = _index_of_calls(self.first, self.middle, self.last)
            held = next(edge for edge in self.index.of("calls") if edge.child is self.middle)
            self.led = self.index.lead_all([(held, self.again)])[0]

        with it("should keep the caller's calls in their order, the middle one leading to the member read again"):
            expect([edge.child for edge in self.index.from_parent("calls", self.caller)]).to(equal([self.first, self.again, self.last]))

        with it("should keep the call's facts"):
            expect(self.led.facts).to(equal({"named_on": [2]}))

        with it("should leave no edge reaching the member dropped"):
            expect(self.index.reaching(self.middle)).to(equal([]))

        with it("should find the call among those reaching the member read again"):
            expect(self.index.reaching(self.again)).to(equal([self.led]))

    with context("given a caller's calls to three members, the first and the last read again and led together"):
        with before.each:
            self.first, self.middle, self.last = _Node("first"), _Node("middle"), _Node("last")
            self.first_again, self.last_again = _Node("first"), _Node("last")
            self.index, self.caller = _index_of_calls(self.first, self.middle, self.last)
            held = {edge.child.node_id: edge for edge in self.index.of("calls")}
            self.led = self.index.lead_all([(held["first"], self.first_again), (held["last"], self.last_again)])

        with it("should keep the caller's calls in their order, the first and the last leading to the members read again"):
            expect([edge.child for edge in self.index.from_parent("calls", self.caller)]).to(equal([self.first_again, self.middle, self.last_again]))

        with it("should keep the calls in their order among their kind's edges"):
            expect([edge.child for edge in self.index.of("calls")]).to(equal([self.first_again, self.middle, self.last_again]))

        with it("should answer the edges led, in the order they were asked"):
            expect([edge.child for edge in self.led]).to(equal([self.first_again, self.last_again]))

    with context("given a caller that already calls the member read again"):
        with before.each:
            self.middle, self.again = _Node("middle"), _Node("middle")
            self.index, self.caller = _index_of_calls(self.middle, self.again)
            held = next(edge for edge in self.index.of("calls") if edge.child is self.middle)
            self.led = self.index.lead_all([(held, self.again)])[0]

        with it("should hold one call to it, with the facts of both"):
            expect([(edge.child, edge.facts) for edge in self.index.of("calls")]).to(equal([(self.again, {"named_on": [2, 1]})]))


# Card 2f5349326f11: the mark a read left on an edge was taken off in place, and nothing that keeps what edges say saw it.
with description("an edge some of whose facts are taken off"):
    with before.each:
        self.index, self.caller = _index_of_calls(_Node("first"), _Node("last"))
        self.index.parents_touched.take("a reader")
        self.edge = self.index.of("calls")[0]
        self.index.take_facts_off(self.edge, ["named_on"])

    with it("should keep its place, without them"):
        expect([(edge.child.node_id, edge.facts) for edge in self.index.of("calls")]).to(equal([("first", {}), ("last", {"named_on": [2]})]))

    with it("should count its parent among the nodes touched since a reader asked"):
        expect(list(self.index.parents_touched.take("a reader").values())).to(equal([self.caller]))


_OWNS = EdgeType("owns", 1, "direct")


# Card 2f5349326f11: a refresh forgot the nodes of the files it reads again by asking every edge of the graph whether it
# touches one, a tenth of a second of a one-file check on this repository; it finds them by node instead.
with description("an edge index dropping the edges touching some nodes that a test says to drop"):
    with context("given a caller's calls to three members and an owner of the caller, the first and last members dropped"):
        with before.each:
            self.first, self.middle, self.last, self.owner = _Node("first"), _Node("middle"), _Node("last"), _Node("owner")
            self.index, self.caller = _index_of_calls(self.first, self.middle, self.last)
            self.index.record(_OWNS, self.owner, self.caller)
            self.asked = []

            def dropped(edge) -> bool:
                self.asked.append(edge.child)
                return edge.child is not self.last

            self.dropped = self.index.drop_touching_where({id(self.first), id(self.last)}, dropped)

        with it("should ask the test of each edge touching them, in the order they were recorded"):
            expect(self.asked).to(equal([self.first, self.last]))

        with it("should drop the edges the test says to"):
            expect([edge.child for edge in self.dropped]).to(equal([self.first]))

        with it("should keep every other edge"):
            expect([edge.child for edge in self.index.of("calls")]).to(equal([self.middle, self.last]))

        with it("should keep the edges of another kind"):
            expect([edge.child for edge in self.index.of("owns")]).to(equal([self.caller]))


# #215 and #216: a refresh that drops every edge of one kind leaving a node, as it does when their order changed,
# was taken out one edge at a time, each looking through its parent's other edges and its child's: 10,000 parts of one
# node took 3.6 s, and 20,000 took 15 s, of Python on the server thread taking the answer, which every other call of
# the cdd server waited behind. They are taken out together, each parent's edges and each child's looked through once.
_MANY = 10_000


def _parent_of_many(count: int) -> tuple[EdgeIndex, _Node, list[_Node], list]:
    """An index holding a parent's count parts, the nodes each change of a part's place was told of, and the parent."""
    placed: list = []
    index = EdgeIndex(lambda: None, placed.append, placed.append)
    parent = _Node("parent")
    parts = [_Node(f"part{at}") for at in range(count)]
    for part in parts:
        index.record(_OWNS, parent, part)
    placed.clear()
    return index, parent, parts, placed


with description("an edge index dropping many edges at once"):
    with context("given a parent of thousands of parts, every part dropped"):
        with before.all:
            self.index, self.parent, self.parts, self.placed = _parent_of_many(_MANY)
            started = time.perf_counter()
            self.dropped = self.index.drop(lambda edge: True)
            self.seconds = time.perf_counter() - started

        with it("should drop them within a unit example's budget"):
            expect(self.seconds).to(be_below(_UNIT_BUDGET_SECONDS))

        with it("should hold no edge leaving the parent"):
            expect(self.index.from_parent("owns", self.parent)).to(equal([]))

        with it("should hang no part under the parent"):
            expect([part for part in self.parts if self.index.direct_parent(part) is not None]).to(equal([]))

    with context("given a node that thousands of callers call, every call dropped"):
        with before.all:
            self.index = EdgeIndex(lambda: None, lambda node: None, lambda node: None)
            self.called = _Node("called")
            for at in range(_MANY):
                self.index.record(_CALLS, _Node(f"caller{at}"), self.called)
            started = time.perf_counter()
            self.index.drop(lambda edge: True)
            self.seconds = time.perf_counter() - started

        with it("should drop them within a unit example's budget"):
            expect(self.seconds).to(be_below(_UNIT_BUDGET_SECONDS))

        with it("should hold no edge reaching the node"):
            expect(self.index.reaching(self.called)).to(equal([]))

    with context("given a parent of five parts, the second and the fourth dropped"):
        with before.each:
            self.index, self.parent, self.parts, self.placed = _parent_of_many(5)
            self.index.direct_parent(self.parts[0])
            self.dropped = self.index.drop(lambda edge: edge.child in (self.parts[1], self.parts[3]))

        with it("should answer the edges dropped, in the order they were recorded"):
            expect([edge.child for edge in self.dropped]).to(equal([self.parts[1], self.parts[3]]))

        with it("should keep the other parts under the parent, in their order"):
            expect([edge.child for edge in self.index.from_parent("owns", self.parent)]).to(equal([self.parts[0], self.parts[2], self.parts[4]]))

        with it("should tell of each part from the first dropped on, whose place changed, once each"):
            expect(self.placed).to(equal(self.parts[1:]))

        with it("should hang the dropped parts under no node"):
            expect([self.index.direct_parent(part) for part in (self.parts[1], self.parts[3])]).to(equal([None, None]))

        with it("should still hang the kept parts under the parent"):
            expect([self.index.direct_parent(part) for part in (self.parts[0], self.parts[2], self.parts[4])]).to(equal([self.parent] * 3))


# Card d8e1a081e014: a refresh of 360 files made a type for each edge its readers recorded, 260,000 of a few dozen kinds,
# about 40 MB, each kept by its edge.
with description("the type of an edge's kind, worked out for each edge a reader records"):
    with it("should be the one type every edge of that kind and display shares"):
        expect(EdgeType.from_kind("owns", "direct") is EdgeType.from_kind("owns", "direct")).to(equal(True))

    with it("should be the type a saved edge record of that kind, place and display names"):
        made = EdgeType.from_kind("calls", "relationship")
        expect(EdgeType.from_record({"kind": "calls", "order": made.order, "display": "relationship"}) is made).to(equal(True))
