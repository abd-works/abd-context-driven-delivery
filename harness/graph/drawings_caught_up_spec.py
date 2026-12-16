"""A drawing switched on after a time off, or one behind on several changes as the cdd server starts, brought up to date
by one draw of the model as it stands (card d8a4494eed73)."""

import xml.etree.ElementTree as ET
from unittest.mock import patch

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.actions.render.render import Render
from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import DRAWIO, EPIC, FILES, MAP, SESSION, STORY, Shop
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.graph.drawn_again import DrawnAgain
from harness.graph.render_stamps import RenderStamps
from harness.graph.two_module_shop_spec_support import CART, CART_CARD, TILL, TILL_CARD, VOUCHER, ShopOfTwoModules
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER, WritesAfterAnswer

_DRAWING, _TILL_DRAWING = "cart/.context/cart-model.drawio", "till/.context/till-model.drawio"
_SLICE_DRAWING = ".context/thin-slice.drawio"
_FORMATS = ("markdown", "python", "drawio")
_EMPTY = '<mxfile><diagram id="cart" name="cart"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/></root></mxGraphModel></diagram></mxfile>'
# Where the person puts the card of the voucher.
_PLACED = ("1200", "900")


def _cell(text: str, words: str) -> ET.Element:
    """The first cell of a drawing's text whose label holds words, with where it stands."""
    cells = ET.fromstring(text).iter()
    return next(cell for cell in cells if words in (cell.get("label") or cell.get("value") or ""))


def _place(text: str, words: str) -> tuple[str, str]:
    geometry = next(_cell(text, words).iter("mxGeometry"))
    return geometry.get("x"), geometry.get("y")


class _Draws:
    """Each write of a drawing while the block runs, by the drawing's file name."""

    def __enter__(self) -> "_Draws":
        self.made: list[str] = []
        write = RenderStamps.write

        def counted(stamps, file, *given, **named):
            self.made.append(file.name)
            return write(stamps, file, *given, **named)

        self._patch = patch.object(RenderStamps, "write", counted)
        self._patch.start()
        return self

    def __exit__(self, *raised) -> None:
        self._patch.stop()


class _DrawnShop:
    """The shop of two modules, the cart's drawing drawn, the voucher's card where a person put it."""

    def __init__(self, drawings: dict[str, str] | None = None) -> None:
        self.shop = ShopOfTwoModules(drawings or {_DRAWING: _EMPTY}, _FORMATS)
        self.shop.new_member(CART_CARD, CART, "open(): bool")
        self.drawn()
        drawing = ET.fromstring(self.shop.text(_DRAWING))
        cell = next(cell for cell in drawing.iter() if "Voucher" in (cell.get("label") or cell.get("value") or ""))
        geometry = next(cell.iter("mxGeometry"))
        geometry.set("x", _PLACED[0])
        geometry.set("y", _PLACED[1])
        (self.shop.root / _DRAWING).write_text(ET.tostring(drawing, encoding="unicode"), encoding="utf-8")
        Render().for_call(ToolCall({}, self.shop.root)).render("clean-engineering-model", format="drawio", paths=[CART_CARD], source="markdown")

    def drawn(self) -> None:
        WRITES_AFTER_ANSWER.of(self.shop.graph.changes).write_waiting()

    def switched(self, is_on: bool) -> None:
        """Choose the drawing for the class model, or leave it out, as the session's page does."""
        model = next(each for each in self.shop.graph.practices.named("clean_engineering").fidelities if each.name == "model")
        model.session_output.choose_format("drawio", is_on)

    def started_again(self) -> None:
        self.shop.server_started_again()
        self.drawn()

    def started_again_by_a_call(self) -> None:
        """The server started again by a call, which leaves the drawings behind for after its answer."""
        with CALLS_BEING_ANSWERED.answering(ToolCall({}, self.shop.root)):
            self.shop.server_started_again()

    def started_then_edited(self, card: str, path: str) -> None:
        """The server started again by a call, then a class given a member before any drawing left behind is drawn."""
        left: list = []
        with patch.object(WritesAfterAnswer, "add_drawings_behind", lambda writes, draws: left.extend(draws)):
            self.started_again_by_a_call()
        changes = self.shop.graph.changes
        with changes.taking_turns:
            WRITES_AFTER_ANSWER.of(changes).add_drawings_behind(left)
            self.shop.new_member(card, path, "open(): bool")


def _edited_while_off(shop: _DrawnShop) -> None:
    """The voucher given a member and renamed, and the cart given a member, the drawing switched off."""
    shop.switched(False)
    shop.shop.new_member(CART_CARD, VOUCHER, "worth(): int")
    shop.shop.call("ooad-class.rename", file=CART_CARD, read_path=VOUCHER, name="Coupon")
    shop.shop.new_member(CART_CARD, CART, "total(): int")
    shop.drawn()


with description("a class model's drawing switched off while its model was edited"):
    with context("then switched on as the cdd server starts again"):
        with before.all:
            self.held = _DrawnShop()
            self.before = self.held.shop.text(_DRAWING)
            _edited_while_off(self.held)
            self.while_off = self.held.shop.text(_DRAWING)
            self.held.switched(True)
            with _Draws() as self.draws:
                self.held.started_again()
            self.text = self.held.shop.text(_DRAWING)

        with after.all:
            self.held.shop.removed()

        with it("should be left as it was while it is off"):
            expect(self.while_off).to(equal(self.before))

        with it("should show the model as it stands"):
            expect([words in self.text for words in ("Coupon", "worth(", "total(", "Voucher")]).to(equal([True, True, True, False]))

        with it("should be drawn once, whatever the number of changes"):
            expect(self.draws.made).to(equal(["cart-model.drawio"]))

        with it("should keep the card a person placed where they placed it, its class renamed since"):
            expect(_place(self.text, "Coupon")).to(equal(_PLACED))

        with it("should leave nothing waiting, and no failure told"):
            expect((self.held.shop.waiting("drawio"), self.held.shop.failure_told("drawio"))).to(equal(([], "")))

    with context("then switched on and graph.synch called"):
        with before.all:
            self.held = _DrawnShop()
            _edited_while_off(self.held)
            self.held.switched(True)
            with _Draws() as self.draws:
                self.held.shop.synched()

        with after.all:
            self.held.shop.removed()

        with it("should be drawn once, with nothing left waiting"):
            expect((self.draws.made, self.held.shop.waiting("drawio"))).to(equal((["cart-model.drawio"], [])))

    with context("a class of it removed meanwhile"):
        with before.all:
            self.held = _DrawnShop()
            self.held.switched(False)
            self.held.shop.call("ooad-class.remove", file=CART_CARD, read_path=VOUCHER)
            self.held.shop.new_member(CART_CARD, CART, "total(): int")
            self.held.switched(True)
            self.held.started_again()
            self.text = self.held.shop.text(_DRAWING)

        with after.all:
            self.held.shop.removed()

        with it("should show it no more"):
            expect(("Voucher" in self.text, "total(" in self.text, self.held.shop.waiting("drawio"))).to(equal((False, True, [])))

    with context("and changed by hand meanwhile"):
        with before.all:
            self.held = _DrawnShop()
            _edited_while_off(self.held)
            # The words in its box: the drawing also keeps the document it was drawn from, which nobody sees there.
            self.held.shop.by_hand(_DRAWING, "open(): bool&lt;", "opened by hand(): bool&lt;")
            self.held.switched(True)
            self.held.started_again()

        with after.all:
            self.held.shop.removed()

        with it("should keep what the person changed, beside every edit it missed"):
            expect(self.held.shop.text(_DRAWING)).to(contain("opened by hand(", "Coupon", "worth(", "total("))

        with it("should leave nothing waiting, and no failure told"):
            expect((self.held.shop.waiting("drawio"), self.held.shop.failure_told("drawio"))).to(equal(([], "")))

    with context("and its one draw fails"):
        with before.all:
            self.held = _DrawnShop()
            _edited_while_off(self.held)
            self.while_off = self.held.shop.waiting("drawio")
            self.held.switched(True)
            self.waited = self.held.shop.waiting("drawio")

            def failing(*given, **named):
                raise ValueError("the drawing cannot be laid out")

            with patch.object(DrawnAgain, "caught_up", failing, create=True):
                self.held.started_again()

        with after.all:
            self.held.shop.removed()

        with it("should tell the failure"):
            expect(self.held.shop.failure_told("drawio")).to(contain("the drawing cannot be laid out"))

        with it("should keep every change waiting"):
            expect(self.held.shop.waiting("drawio")).to(equal(self.waited))

        with it("should be drawn by the next graph.synch"):
            self.held.shop.synched()
            expect(("Coupon" in self.held.shop.text(_DRAWING), self.held.shop.waiting("drawio"))).to(equal((True, [])))

    with context("and an edit made while the drawing is drawn"):
        with before.all:
            self.held = _DrawnShop()
            _edited_while_off(self.held)
            self.held.switched(True)
            caught_up, shop, made = DrawnAgain.caught_up, self.held.shop, []

            def edited_meanwhile(drawing, *given):
                answer = caught_up(drawing, *given)
                if not made:
                    made.append(True)
                    shop.new_member(CART_CARD, CART, "emptied(): bool")
                return answer

            with patch.object(DrawnAgain, "caught_up", edited_meanwhile):
                self.held.started_again_by_a_call()
                self.held.drawn()
                self.held.drawn()

        with after.all:
            self.held.shop.removed()

        with it("should show the edit too, with nothing left waiting"):
            expect(("emptied(" in self.held.shop.text(_DRAWING), self.held.shop.waiting("drawio"))).to(equal((True, [])))

    with context("and another module's drawing one edit behind"):
        with before.all:
            self.held = _DrawnShop({_DRAWING: _EMPTY, _TILL_DRAWING: _EMPTY})
            _edited_while_off(self.held)
            self.held.switched(True)
            with _Draws() as self.draws:
                self.held.started_then_edited(TILL_CARD, TILL)
                self.held.drawn()

        with after.all:
            self.held.shop.removed()

        with it("should draw the new edit before the drawing that catches up"):
            expect(self.draws.made).to(equal(["till-model.drawio", "cart-model.drawio"]))


with description("a story map's drawings behind on several changes"):
    with context("as the cdd server starts"):
        with before.all:
            self.shop = Shop({**FILES, _SLICE_DRAWING: _EMPTY})
            switched = lambda on: self.shop.call("fidelity-session-output.choose_format", session=SESSION, practice="stories", fidelity="story_map", format="drawio", is_chosen=on)  # noqa: E731
            drawn = lambda: WRITES_AFTER_ANSWER.of(self.shop.graph.changes).write_waiting()  # noqa: E731
            self.shop.call("epic.new_story", file=MAP, read_path=f"{EPIC}/fill-cart", name="Wrap Book")
            drawn()
            switched(False)
            self.shop.call("story.rename", file=MAP, read_path=STORY, name="Put Book In Cart")
            self.shop.call("epic.new_story", file=MAP, read_path=f"{EPIC}/fill-cart", name="Send Gift Card")
            drawn()
            switched(True)
            with _Draws() as self.draws:
                self.synched = self.shop.call("graph.synch")
                drawn()
            self.map, self.slice = self.shop.text(DRAWIO), self.shop.text(_SLICE_DRAWING)

        with it("should answer the drawings it drew"):
            expect(sorted(self.synched["files_written"])).to(equal(sorted([DRAWIO, _SLICE_DRAWING])))

        with it("should show the map as it stands"):
            expect([words in self.map for words in ("Put Book In Cart", "Send Gift Card", "Add Book To Cart")]).to(equal([True, True, False]))

        with it("should show the thin slice's cards as they stand"):
            expect([words in self.slice for words in ("Put Book In Cart", "Add Book To Cart")]).to(equal([True, False]))

        with it("should draw each once"):
            expect(sorted(self.draws.made)).to(equal(["story-map.drawio", "thin-slice.drawio"]))
