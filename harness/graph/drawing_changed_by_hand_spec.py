"""A model's drawing a person changes by hand after the cdd server drew it, with the server started again before or after
the hand edit: no edit of the model and no graph.synch draws over it, the edits wait, and the chat is told what to do,
until the drawing is rendered again (card 335eeb2ad3ed)."""

import xml.etree.ElementTree as ET

from expects import be_empty, be_true, contain, equal, expect, not_
from mamba import after, before, context, description, it

from cdd_guidance.actions.render.render import Render
from harness.agent_tools.tool_call import ToolCall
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


def _rendered(shop: ShopOfTwoModules) -> None:
    """The drawing rendered again from its model, as render.render saves it."""
    Render().for_call(ToolCall({}, shop.root)).render("clean-engineering-model", format="drawio", paths=[CART_CARD], source="markdown")


def _changed_in_drawing(shop: ShopOfTwoModules, change) -> None:
    """The drawing as a person saves it once change is made to the cell of the voucher, which no edit here touches."""
    drawing = ET.fromstring(shop.text(_DRAWING))
    cells = drawing.find(".//root")
    change(cells, next(cell for cell in cells if "Voucher" in cell.get("label", "")))
    (shop.root / _DRAWING).write_text(ET.tostring(drawing, encoding="unicode"), encoding="utf-8")


def _kept_by_a_synch(change) -> bool:
    """Whether graph.synch leaves the drawing as a person saved it once change was made to the cell of a class, the edit
    of another class still waiting."""
    shop = _drawn_then()
    try:
        _changed_in_drawing(shop, change)
        by_hand = shop.text(_DRAWING)
        _drawn(shop, "total(): int")
        shop.synched()
        return (shop.text(_DRAWING), shop.waiting("drawio")) == (by_hand, [CART])
    finally:
        shop.removed()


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
                self.waiting = [each for each in self.shop.synched().waiting if each["format"].endswith("drawio")]

            with it("should keep the hand edit, drawing nothing over it"):
                expect(self.shop.text(_DRAWING)).to(equal(self.by_hand))

            with it("should say under waiting that the drawing was changed by hand, and to render it again"):
                expect([each["failure"] for each in self.waiting]).to(contain(contain("changed by hand", "render.render")))

            with context("then the drawing rendered again, and graph.synch called"):
                with before.all:
                    _rendered(self.shop)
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


# graph.synch drew the drawing again over each of these, though its refusal had told the person to call it.
with description("a class's box a person changed by hand on a model's drawing, graph.synch called with an edit of another class waiting"):
    with before.all:
        self.words = _kept_by_a_synch(lambda cells, voucher: voucher.set("label", voucher.get("label").replace("show(", "shown by hand(")))
        self.colour = _kept_by_a_synch(lambda cells, voucher: voucher.find("mxCell").set("style", f"{voucher.find('mxCell').get('style')}fillColor=#ff0000;"))
        self.taken_off = _kept_by_a_synch(lambda cells, voucher: cells.remove(voucher))

    with it("should keep the words the person wrote in it"):
        expect(self.words).to(be_true)

    with it("should keep the colour the person gave it"):
        expect(self.colour).to(be_true)

    with it("should stay off the drawing once the person took it off"):
        expect(self.taken_off).to(be_true)
