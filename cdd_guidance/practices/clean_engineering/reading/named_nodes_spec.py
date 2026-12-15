"""The nodes of a practice by name, kept from one read to the next (card 2f5349326f11): a round after a change names
again only the nodes touched, and answers what naming every node would."""

from types import SimpleNamespace

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.reading.named_nodes import NamedNodes
from harness.graph.nodes_touched import NodesTouched


class _Practice:
    """A practice's operations, each told touched as the practice tells it, which counts how often all are read."""

    def __init__(self) -> None:
        self.touched = NodesTouched()
        self.held: list[SimpleNamespace] = []
        self.unread: list[SimpleNamespace] = []

    def hold(self, name: str, line: int) -> SimpleNamespace:
        node = SimpleNamespace(type="Operation", name=name, line=line)
        self.held.append(node)
        self.touched.note(node)
        return node

    def drop(self, node: SimpleNamespace) -> None:
        self.held = [each for each in self.held if each is not node]
        self.touched.note(node)

    def nodes(self, _type: str) -> list[SimpleNamespace]:
        return list(self.held)

    def named_only(self, _type: str) -> list[SimpleNamespace]:
        return list(self.unread)


with description("the nodes of a practice by name"):
    with before.each:
        self.practice = _Practice()
        self.total, self.later = self.practice.hold("total", 2), self.practice.hold("total", 9)
        self.pay = self.practice.hold("pay", 5)
        self.named = NamedNodes("a reader", ("Operation",), lambda node: (node.line,))
        self.lines = lambda name: [node.line for node in self.named.named(self.practice, name)]
        self.lines("total")

    with it("should be those of each name, in their order"):
        expect([self.lines(name) for name in ("total", "pay", "refund")]).to(equal([[2, 9], [5], []]))

    with it("should hold one of a file nobody read with them, whether it was held before they were first asked for or since"):
        self.practice.unread.append(SimpleNamespace(type="Operation", name="total", line=4))
        first_asked = NamedNodes("another reader", ("Operation",), lambda node: (node.line,)).named(self.practice, "total")
        self.practice.touched.note(self.practice.unread[0])
        self.named.renew()
        expect([[node.line for node in first_asked], self.lines("total")]).to(equal([[2, 4, 9]] * 2))

    with it("should stay as they were named until a read starts a new round"):
        self.practice.hold("total", 1)
        expect(self.lines("total")).to(equal([2, 9]))

    with context("in the round after some changed"):
        with before.each:
            self.practice.hold("total", 4)
            self.practice.drop(self.later)
            self.pay.name = "refund"
            self.practice.touched.note(self.pay)
            self.counted = self.named.made_of(self.practice, "total", "count", len)
            self.named.renew()

        with it("should hold a node held since in its place, and none let go of"):
            expect(self.lines("total")).to(equal([2, 4]))

        with it("should hold a node renamed since under its new name alone"):
            expect([self.lines(name) for name in ("pay", "refund")]).to(equal([[], [5]]))

        with it("should work out again what a reader made of the nodes of a name that changed"):
            self.practice.hold("total", 7)
            expect([self.counted, self.named.made_of(self.practice, "total", "count", len)]).to(equal([2, 3]))

        with it("should keep what a reader made of the nodes of a name that did not"):
            self.named.made_of(self.practice, "refund", "count", len)
            self.named.renew()
            expect(self.named.made_of(self.practice, "refund", "count", lambda nodes: "read again")).to(equal(1))
