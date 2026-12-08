"""Specs for finding, among the nodes a file held before a render, the one a node made by the render writes again: the
node at its place under the same parent, never one of its name elsewhere, each earlier node found once."""

from expects import be, be_none, equal, expect
from mamba import before, context, description, it

from harness.graph.same_places import SamePlaces
from harness.guidance.unjoined_nodes import UnjoinedNodes


class _Written:
    """A node as a format reads or writes it: its name."""

    def __init__(self, name: str) -> None:
        self.name = name


with description("the nodes a file held before a render") as self:
    with context("holding Cart, then Order"):
        with before.each:
            self.cart, self.order = _Written("Cart"), _Written("Order")
            self.held = SamePlaces([self.cart, self.order])

        with it("should find Cart at its place for the node the source renamed Basket"):
            expect(self.held.of(_Written("Basket"), 0)).to(be(self.cart))

        with it("should not find Order by its name at another place"):
            expect(self.held.of(_Written("Order"), 7)).to(be_none)

        with it("should keep a node that stands at no place of the file as unjoined"):
            node = _Written("Order")
            self.held.of(node, 7)
            expect(self.held.unjoined).to(equal([node]))

        with it("should find each node of the file once"):
            self.held.of(_Written("Cart"), 0)
            expect(self.held.of(_Written("Cart"), 0)).to(be_none)

        with it("should leave Order, in the file's order, once Cart is found"):
            self.held.of(_Written("Basket"), 0)
            expect(self.held.left).to(equal([self.order]))

    with context("given the place each node stands at under its parent"):
        with it("should find the node at the same place under the same parent"):
            first, second = _Written("Checkout"), _Written("Checkout")
            held = SamePlaces([first, second], [(0, 0), (1, 0)])
            expect(held.of(_Written("Checkout"), (1, 0))).to(be(second))

    with context("while a render runs"):
        with before.all:
            held = SamePlaces([_Written("Cart")])
            with UnjoinedNodes.gathering() as self.gathered:
                held.of(_Written("Basket"), 0)
                held.of(_Written("Wishlist"), 3)
            self.after = SamePlaces([])
            self.after.of(_Written("Voucher"), 0)

        with it("should note for the render the node it joined to nothing, and not the one it found"):
            expect(self.gathered).to(equal(["Wishlist"]))

        with it("should still keep a node it joined to nothing once no render runs"):
            expect([node.name for node in self.after.unjoined]).to(equal(["Voucher"]))
