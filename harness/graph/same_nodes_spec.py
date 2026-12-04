"""Specs for finding, among the nodes a file held before a render, the one a node made by the render writes again: by
the identity both carry, else by its name, each earlier node found once."""

from expects import be, be_none, equal, expect
from mamba import before, context, description, it

from harness.graph.same_nodes import SameNodes


class _Written:
    """A node as a format reads or writes it: its name and the identity it carries, if any."""

    def __init__(self, name: str, identity: str = "") -> None:
        self.name = name
        self.identity = identity


with description("the nodes a file held before a render") as self:
    with context("holding Cart, carrying its identity, and Order, carrying none"):
        with before.each:
            self.cart, self.order = _Written("Cart", "ag-c4rt01"), _Written("Order")
            self.held = SameNodes([self.cart, self.order])

        with it("should find Cart for the node the source renamed Basket, which carries Cart's identity"):
            expect(self.held.of(_Written("Basket", "ag-c4rt01"))).to(be(self.cart))

        with it("should find Order by its name for a node that carries no identity"):
            expect(self.held.of(_Written("Order"))).to(be(self.order))

        with it("should find Cart by its name for a node read from a format that carries no identity"):
            expect(self.held.of(_Written("Cart"))).to(be(self.cart))

        with it("should find Order by its name for a node carrying an identity, since the file wrote Order with none"):
            expect(self.held.of(_Written("Order", "ag-0rd3r1"))).to(be(self.order))

        with it("should find no node for one named Cart that carries another identity, since it is another node"):
            expect(self.held.of(_Written("Cart", "ag-0th3r1"))).to(be_none)

        with it("should give a node found by its name the identity the file's node carries"):
            found = _Written("Cart")
            self.held.of(found)
            expect(found.identity).to(equal("ag-c4rt01"))

        with it("should find each node of the file once"):
            self.held.of(_Written("Cart"))
            expect(self.held.of(_Written("Cart", "ag-c4rt01"))).to(be_none)

        with it("should leave Order, in the file's order, once Cart is found"):
            self.held.of(_Written("Basket", "ag-c4rt01"))
            expect(self.held.left).to(equal([self.order]))

    with context("holding two stories named Checkout, as a map holds one under each of two epics"):
        with it("should find them in the file's order, one for each node named Checkout"):
            first, second = _Written("Checkout"), _Written("Checkout")
            held = SameNodes([first, second])
            expect((held.of(_Written("Checkout")), held.of(_Written("Checkout")))).to(equal((first, second)))
