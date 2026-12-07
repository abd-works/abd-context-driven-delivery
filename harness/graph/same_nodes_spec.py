"""Specs for finding, among the nodes a file held before a render, the one a node made by the render writes again: by
the identity both carry, else by its place under the same parent, never by its name, each earlier node found once."""

from expects import be, be_none, equal, expect
from mamba import before, context, description, it

from harness.graph.same_nodes import SameNodes, same_node
from harness.guidance.unjoined_nodes import UnjoinedNodes


class _Written:
    """A node as a format reads or writes it: its name and the identity it carries, if any."""

    def __init__(self, name: str, identity: str = "") -> None:
        self.name = name
        self.identity = identity


with description("the nodes a file held before a render") as self:
    with context("holding Cart, carrying its identity, then Order, carrying none"):
        with before.each:
            self.cart, self.order = _Written("Cart", "ag-c4rt01"), _Written("Order")
            self.held = SameNodes([self.cart, self.order])

        with it("should find Cart for the node the source renamed Basket, which carries Cart's identity"):
            expect(self.held.of(_Written("Basket", "ag-c4rt01"), 5)).to(be(self.cart))

        with it("should find Order by its place for a node that carries no identity, whatever it is named"):
            expect(self.held.of(_Written("Invoice"), 1)).to(be(self.order))

        with it("should find Cart by its place for a node read from a format that carries no identity"):
            expect(self.held.of(_Written("Basket"), 0)).to(be(self.cart))

        with it("should find Order by its place for a node carrying an identity, since the file wrote Order with none"):
            expect(self.held.of(_Written("Order", "ag-0rd3r1"), 1)).to(be(self.order))

        with it("should not find Order by its name at another place"):
            expect(self.held.of(_Written("Order"), 7)).to(be_none)

        with it("should keep a node with no identity that stands at no place of the file as unjoined"):
            node = _Written("Order")
            self.held.of(node, 7)
            expect(self.held.unjoined).to(equal([node]))

        with it("should find no node for one at Cart's place that carries another identity, since it is another node"):
            expect(self.held.of(_Written("Cart", "ag-0th3r1"), 0)).to(be_none)

        with it("should give a node found by its place the identity the file's node carries"):
            found = _Written("Basket")
            self.held.of(found, 0)
            expect(found.identity).to(equal("ag-c4rt01"))

        with it("should find each node of the file once"):
            self.held.of(_Written("Cart"), 0)
            expect(self.held.of(_Written("Cart", "ag-c4rt01"), 0)).to(be_none)

        with it("should leave Order, in the file's order, once Cart is found"):
            self.held.of(_Written("Basket", "ag-c4rt01"), 0)
            expect(self.held.left).to(equal([self.order]))

    with context("given the place each node stands at under its parent"):
        with it("should find the node at the same place under the same parent"):
            first, second = _Written("Checkout"), _Written("Checkout")
            held = SameNodes([first, second], [(0, 0), (1, 0)])
            expect(held.of(_Written("Checkout"), (1, 0))).to(be(second))

    with context("compared one with another"):
        with it("should be one node when both carry one identity, whatever each is named"):
            expect(same_node(_Written("Cart", "ag-c4rt01"), _Written("Basket", "ag-c4rt01"))).to(equal(True))

        with it("should be two nodes when one carries no identity, though both have one name"):
            expect(same_node(_Written("Cart", "ag-c4rt01"), _Written("Cart"))).to(equal(False))

        with it("should be two nodes when neither carries an identity, though both have one name"):
            expect(same_node(_Written("Cart"), _Written("Cart"))).to(equal(False))

        with it("should be two nodes when both have one name and carry two identities"):
            expect(same_node(_Written("Cart", "ag-c4rt01"), _Written("Cart", "ag-0th3r1"))).to(equal(False))

    with context("while a render runs"):
        with before.all:
            held = SameNodes([_Written("Cart", "ag-c4rt01")])
            with UnjoinedNodes.gathering() as self.gathered:
                held.of(_Written("Basket", "ag-c4rt01"), 0)
                held.of(_Written("Wishlist"), 3)
            self.after = SameNodes([])
            self.after.of(_Written("Voucher"), 0)

        with it("should note for the render the node it joined to nothing, and not the one it found"):
            expect(self.gathered).to(equal(["Wishlist"]))

        with it("should still keep a node it joined to nothing once no render runs"):
            expect([node.name for node in self.after.unjoined]).to(equal(["Voucher"]))
