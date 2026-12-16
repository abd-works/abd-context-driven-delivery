"""A model's drawing a person changes by hand after the cdd server drew it, with the server started again before or after
the hand edit: the next edit is drawn and what the person changed stays (*DrawingMerge*, card 8821c7a75dd6). Where the
server keeps no text of the drawing as a tool last drew it, nothing is drawn over it, the edits wait, and the chat is told
what to do, until the drawing is rendered again (card 335eeb2ad3ed)."""

import shutil
import xml.etree.ElementTree as ET

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.actions.render.render import Render
from harness.agent_tools.tool_call import ToolCall
from harness.graph.drawings_last_drawn import LAST_DRAWN_FOLDER
from harness.graph.two_module_shop_spec_support import CART, CART_CARD, VOUCHER, ShopOfTwoModules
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
    """The shop, its drawing drawn, then each of done in turn: the server started again, the text of the drawing as a tool
    last drew it lost, or a person's hand edit of the drawing, which gives an operation other words."""
    shop = ShopOfTwoModules({_DRAWING: _EMPTY}, _FORMATS)
    _drawn(shop, "open(): bool")
    for each in done:
        if each == "restart":
            shop.server_started_again()
        elif each == "last drawn lost":
            shutil.rmtree(shop.root / ".sessions" / "main" / LAST_DRAWN_FOLDER)
        else:
            shop.by_hand(_DRAWING, "open(", "opened by hand(")
    return shop


def _rendered(shop: ShopOfTwoModules) -> None:
    """The drawing rendered again from its model, as render.render saves it when told to replace what a person changed
    there, as the chat is told to once the hand edit is made in the model (*HandEdit* ``way_out``)."""
    Render().for_call(ToolCall({}, shop.root)).render("clean-engineering-model", format="drawio", paths=[CART_CARD], source="markdown", replace=True)


def _changed_in_drawing(shop: ShopOfTwoModules, change) -> None:
    """The drawing as a person saves it once change is made to the cell of the voucher, which no edit here touches."""
    drawing = ET.fromstring(shop.text(_DRAWING))
    cells = drawing.find(".//root")
    change(cells, next(cell for cell in cells if "Voucher" in cell.get("label", "")))
    (shop.root / _DRAWING).write_text(ET.tostring(drawing, encoding="unicode"), encoding="utf-8")


def _drawn_count(shop: ShopOfTwoModules, words: str) -> int:
    """How many cells the drawing draws words on: the document it was drawn from, which it keeps hidden in its root
    cell (card 61dc55ac7e6a), is not drawn."""
    return sum(cell.get("label", cell.get("value", "")).count(words) for cell in ET.fromstring(shop.text(_DRAWING)).iter() if cell.get("id") != "0")


def _voucher(shop: ShopOfTwoModules) -> ET.Element | None:
    """The cell of the voucher on the drawing, none once it is off it."""
    return next((cell for cell in ET.fromstring(shop.text(_DRAWING)).iter() if "Voucher" in cell.get("label", "")), None)


def _edited_after(change) -> ShopOfTwoModules:
    """The shop once a person made change to the voucher's cell, then another class was edited twice, the server started
    again between the two."""
    shop = _drawn_then()
    _changed_in_drawing(shop, change)
    _drawn(shop, "total(): int")
    shop.server_started_again()
    _drawn(shop, "close(): bool")
    return shop


def _fills_red(cells: ET.Element, voucher: ET.Element) -> None:
    cell = voucher.find("mxCell")
    cell.set("style", f"{cell.get('style')}fillColor=#ff0000;")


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


with description("a model's drawing a person changed by hand, the text a tool last drew of it lost"):
    with context("after the cdd server was started again, then the model edited"):
        with before.all:
            self.shop = _drawn_then("restart", "last drawn lost", "hand edit")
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
                    expect((_drawn_count(self.shop, "total("), self.shop.waiting("drawio"))).to(equal((1, [])))

    with context("before the cdd server was started again, then the model edited"):
        with before.all:
            self.shop = _drawn_then("last drawn lost", "hand edit", "restart")
            self.by_hand = self.shop.text(_DRAWING)
            _drawn(self.shop, "total(): int")

        with after.all:
            self.shop.removed()

        with it("should keep the hand edit, drawing nothing over it"):
            expect(self.shop.text(_DRAWING)).to(equal(self.by_hand))

        with it("should tell the chat the drawing was changed by hand"):
            expect(self.shop.failure_told("drawio")).to(contain("changed by hand"))


with description("a class's box a person changed by hand on a model's drawing, another class then edited twice, the server started again between"):
    with context("whose colour they changed"):
        with before.all:
            self.shop = _edited_after(_fills_red)

        with after.all:
            self.shop.removed()

        with it("should keep the colour"):
            expect(_voucher(self.shop).find("mxCell").get("style")).to(contain("fillColor=#ff0000"))

        with it("should be beside both edits, with nothing waiting and nothing told"):
            expect(self.shop.text(_DRAWING)).to(contain("total(", "close("))
            expect((self.shop.waiting("drawio"), self.shop.failure_told("drawio"))).to(equal(([], "")))

        with context("then the class renamed"):
            with before.all:
                self.shop.call("ooad-class.rename", file=CART_CARD, read_path=VOUCHER, name="Voucher Card")
                WRITES_AFTER_ANSWER.of(self.shop.graph.changes).write_waiting()
                self.box = _voucher(self.shop)

            with it("should show its new name in the colour the person gave it"):
                expect(self.box.get("label")).to(contain("Voucher Card"))
                expect(self.box.find("mxCell").get("style")).to(contain("fillColor=#ff0000"))

        with context("then the drawing rendered again"):
            with before.all:
                _rendered(self.shop)
                _drawn(self.shop, "empty(): bool")

            with it("should show the next edit"):
                expect(self.shop.text(_DRAWING)).to(contain("empty("))

    with context("whose words they changed"):
        with before.all:
            self.shop = _edited_after(lambda cells, voucher: voucher.set("label", voucher.get("label").replace("show(", "shown by hand(")))

        with after.all:
            self.shop.removed()

        with it("should keep the words, beside both edits"):
            expect(_voucher(self.shop).get("label")).to(contain("shown by hand("))
            expect(self.shop.text(_DRAWING)).to(contain("total(", "close("))

    with context("that they took off"):
        with before.all:
            self.shop = _edited_after(lambda cells, voucher: cells.remove(voucher))

        with after.all:
            self.shop.removed()

        with it("should stay off, with both edits drawn"):
            expect(_voucher(self.shop)).to(equal(None))
            expect(self.shop.text(_DRAWING)).to(contain("total(", "close("))


with description("words a person gave an operation on a model's drawing, the operation then renamed in the model"):
    with before.all:
        self.shop = _drawn_then("hand edit")
        self.told = []
        self.shop.graph.failures_told.kept_by_hand = lambda kept: self.told.append(kept.said)
        self.shop.call("ooad-class.rename_member", file=CART_CARD, read_path=CART, member=f"{CART}/open", name="unlock")
        WRITES_AFTER_ANSWER.of(self.shop.graph.changes).write_waiting()
        _drawn(self.shop, "total(): int")

    with after.all:
        self.shop.removed()

    with it("should stay on the drawing, beside an operation added since"):
        expect(self.shop.text(_DRAWING)).to(contain("opened by hand(", "total("))
        expect(self.shop.text(_DRAWING)).not_to(contain("unlock("))

    with it("should be told once, with what the model says"):
        expect(len(self.told)).to(equal(1))
        expect(self.told[0]).to(contain("cart-model.drawio", "'+ opened by hand(): bool'", "'+ unlock(): bool'"))
