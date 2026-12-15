"""A model's drawing a person changes by hand after the cdd server drew it, with the server started again before or after
the hand edit: the next edit of the model never draws over it, waits, and tells the chat, until graph.synch takes the
drawing as it is (card 335eeb2ad3ed)."""

from expects import be_empty, contain, equal, expect, not_
from mamba import after, before, context, description, it

from harness.graph.two_module_shop_spec_support import CART, CART_CARD, ShopOfTwoModules
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER

_DRAWING = "cart/.context/cart-model.drawio"
_FORMATS = ("markdown", "python", "drawio")
# An edit draws a drawing that is there already, so the shop starts with one that shows nothing.
_EMPTY = '<mxfile><diagram id="cart" name="cart"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/></root></mxGraphModel></diagram></mxfile>'


def _drawn(shop: ShopOfTwoModules, member: str) -> None:
    """Add member to the class on its card, and have its drawing drawn, or refused."""
    shop.new_member(CART_CARD, CART, member)
    WRITES_AFTER_ANSWER.of(shop.graph.changes).write_waiting()


def _drawn_then(*done: str) -> ShopOfTwoModules:
    """The shop, its drawing drawn, then each of done in turn: the server started again, or a person's hand edit of the
    drawing, which writes a note in it."""
    shop = ShopOfTwoModules({_DRAWING: _EMPTY}, _FORMATS)
    _drawn(shop, "open(): bool")
    for each in done:
        if each == "restart":
            shop.server_started_again()
        else:
            shop.by_hand(_DRAWING, "open(", "opened by hand(")
    return shop


with description("a model's drawing, the cdd server started again since it was drawn"):
    with before.all:
        self.shop = _drawn_then("restart")
        _drawn(self.shop, "total(): int")

    with after.all:
        self.shop.removed()

    with it("should show the next edit"):
        expect(self.shop.text(_DRAWING)).to(contain("total("))

    with it("should leave nothing waiting, and no failure told"):
        expect((self.shop.waiting("drawio"), self.shop.failure_told("drawio"))).to(equal(([], "")))


with description("a model's drawing a person changed by hand"):
    with context("after the cdd server was started again, then the model edited"):
        with before.all:
            self.shop = _drawn_then("restart", "hand edit")
            self.by_hand = self.shop.text(_DRAWING)
            _drawn(self.shop, "total(): int")

        with after.all:
            self.shop.removed()

        with it("should keep the hand edit, drawing nothing over it"):
            expect(self.shop.text(_DRAWING)).to(equal(self.by_hand))

        with it("should leave the edit waiting for the drawing"):
            expect(self.shop.waiting("drawio")).to(equal([CART]))

        with it("should tell the chat the drawing was changed by hand"):
            expect(self.shop.failure_told("drawio")).to(contain("changed by hand"))

        with context("then graph.synch called"):
            with before.all:
                self.shop.synched()

            with it("should draw the edit, with nothing left waiting"):
                expect((self.shop.text(_DRAWING).count("total("), self.shop.waiting("drawio"))).to(equal((1, [])))

    with context("before the cdd server was started again, then the model edited"):
        with before.all:
            self.shop = _drawn_then("hand edit", "restart")
            self.by_hand = self.shop.text(_DRAWING)
            _drawn(self.shop, "total(): int")

        with after.all:
            self.shop.removed()

        with it("should keep the hand edit, drawing nothing over it"):
            expect(self.shop.text(_DRAWING)).to(equal(self.by_hand))

        with it("should tell the chat the drawing was changed by hand"):
            expect(self.shop.failure_told("drawio")).to(contain("changed by hand"))
