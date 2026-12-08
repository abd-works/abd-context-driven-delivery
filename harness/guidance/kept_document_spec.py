"""Specs for a document or a drawing rendered onto one that is already there: what only the file held stays in it. The
Render action that calls it is in render_spec.py; the same rule for code is in reshaped_code_spec.py."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import contain, equal, expect, raise_error
from mamba import before, context, description, it

from harness.guidance.kept_document import ExistingFileUnreadable, KeptDocument
from harness.markdown.format import Format

NOTE = "Ask Dana before changing this"
MODEL = "# Domain Model\n\n## Cart\n\nA cart holds lines.\n"
MODEL_WITH_NOTES = f"# Domain Model\n\n## Cart\n\nA cart holds lines.\n\n{NOTE}.\n\n## Open questions\n\n- Who owns returns?\n"


def _drawing(cart_x: str, *more: str) -> str:
    cart = f'<mxCell id="cart" value="Cart" vertex="1" parent="1"><mxGeometry x="{cart_x}" y="40" width="120" height="60" as="geometry" /></mxCell>'
    return f'<mxfile><diagram name="Model" id="model"><mxGraphModel><root><mxCell id="0" /><mxCell id="1" parent="0" />{cart}{"".join(more)}</root></mxGraphModel></diagram></mxfile>'


def _drawing_of(*cells: str) -> str:
    return f'<mxfile><diagram name="Model" id="model"><mxGraphModel><root><mxCell id="0" /><mxCell id="1" parent="0" />{"".join(cells)}</root></mxGraphModel></diagram></mxfile>'


ARROW_CELL = '<mxCell id="person-arrow" style="endArrow=classic;" edge="1" parent="1"><mxGeometry relative="1" as="geometry" /></mxCell>'
NOTE_CELL = f'<mxCell id="person-note" value="{NOTE}" style="text;html=1;" vertex="1" parent="1"><mxGeometry x="900" y="900" width="200" height="40" as="geometry" /></mxCell>'
ORDER_CELL = '<mxCell id="order" value="Order" vertex="1" parent="1"><mxGeometry x="200" y="40" width="120" height="60" as="geometry" /></mxCell>'


def _board(cart_x: int, **more: dict) -> str:
    elements = {"cart": {"type": "shape", "text": "Cart", "x": cart_x, "y": 40, "w": 120, "h": 60}, **more}
    return json.dumps({"v": 1, "title": "Model", "order": list(elements), "elements": elements})


NOTE_ELEMENT = {"type": "text", "text": NOTE, "x": 900, "y": 900, "w": 200, "h": 40}

# Seed: the Cart class, which the source now names Basket, carrying one identity in every format it is written in.
CART_IDENTITY = "cl-a1b2c3"
MODEL_OF_CART = f"# Domain Model\n\n## Cart <!-- id:{CART_IDENTITY} -->\n\nA cart holds lines.\n\n{NOTE}.\n"
MODEL_OF_BASKET = f"# Domain Model\n\n## Basket <!-- id:{CART_IDENTITY} -->\n\nA cart holds lines.\n"


def _card(cell_id: str, words: str, x: int) -> str:
    """A card drawn for the class whose identity is CART_IDENTITY, under the cell id and words given."""
    return (f'<UserObject id="{cell_id}" label="{words}" cdd_id="{CART_IDENTITY}"><mxCell vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="40" width="120" height="60" as="geometry" /></mxCell></UserObject>')


def _element(words: str, x: int) -> dict:
    return {"type": "shape", "text": words, "x": x, "y": 40, "w": 120, "h": 60}


def _box(cell_id: str, words: str, x: int, y: int, width: int, height: int, parent: str = "1") -> str:
    return (f'<mxCell id="{cell_id}" value="{words}" vertex="1" parent="{parent}">'
            f'<mxGeometry x="{x}" y="{y}" width="{width}" height="{height}" as="geometry" /></mxCell>')


def _pages(*pages: tuple[str, str, str]) -> str:
    """A drawing of the pages given, each its name, its id, and its cells."""
    drawn = "".join(f'<diagram name="{name}" id="{page_id}"><mxGraphModel><root><mxCell id="0" /><mxCell id="1" parent="0" />{cells}</root></mxGraphModel></diagram>' for name, page_id, cells in pages)
    return f"<mxfile>{drawn}</mxfile>"


def _geometry_of(drawing: str, cell_id: str, page: str = "") -> dict:
    """The mxGeometry fields of the cell called cell_id, on the page called page or the first."""
    document = ET.fromstring(drawing)
    diagram = next(found for found in document.iter("diagram") if not page or found.get("name") == page)
    return next(cell for cell in diagram.iter("mxCell") if cell.get("id") == cell_id).find("mxGeometry").attrib


# pml-web's bounded-context map: a person placed every aggregate on the page itself, and the render now draws each one
# inside its bounded context's container, where its geometry is measured from the container's corner.
PLACED_CART = _box("cart", "Cart", 500, 300, 120, 60)
PLACED_ORDERING = _box("ordering", "Ordering", 100, 100, 1000, 600)
RENDERED_ORDERING = _box("ordering", "Ordering", 40, 40, 400, 200) + _box("cart", "Cart", 30, 60, 120, 60, parent="ordering")

with description("a document rendered onto one that is already there") as self:
    with context("in markdown, whose file holds a line and a section the render does not write"):
        with before.each:
            self.kept = KeptDocument(Format("markdown")).onto(MODEL_WITH_NOTES, MODEL)

        with it("should write the rendered document first, as rendered"):
            expect(self.kept.text.startswith(MODEL)).to(equal(True))

        with it("should keep the file's own lines below it, under a heading saying they are no longer in the model"):
            below = self.kept.text[len(MODEL):]
            expect(below).to(contain("no longer in the model", f"{NOTE}.", "## Open questions", "- Who owns returns?"))

        with it("should name how many lines wait to be placed"):
            expect(self.kept.set_apart).to(equal(3))

        with it("should name each line kept, for the agent to read against what the source now holds"):
            expect(self.kept.kept).to(equal([f"{NOTE}.", "## Open questions", "- Who owns returns?"]))

        with context("rendered a second time"):
            with it("should change nothing"):
                expect(KeptDocument(Format("markdown")).onto(self.kept.text, MODEL).text).to(equal(self.kept.text))

    with context("in markdown, whose section the source now names otherwise"):
        with it("should name the lines the render wrote that the file did not hold, as what may have replaced the kept ones"):
            kept = KeptDocument(Format("markdown")).onto("# Domain Model\n\n## Basket\n\nA basket holds lines.\n", MODEL)
            expect((kept.kept, kept.added)).to(equal((["## Basket", "A basket holds lines."], ["## Cart", "A cart holds lines."])))

    with context("in markdown, whose heading the render wrote again under the name a person gave the node in another format"):
        with it("should keep none of the heading's old words, since a rename is a move"):
            kept = KeptDocument(Format("markdown"), rewritten=("## Basket",)).onto("# Domain Model\n\n## Basket\n\nA basket holds lines.\n", MODEL)
            expect(kept.kept).to(equal(["A basket holds lines."]))

    with context("in markdown, whose file holds nothing the render does not write"):
        with it("should write the rendered document as rendered, with nothing kept"):
            kept = KeptDocument(Format("markdown")).onto(MODEL, MODEL_WITH_NOTES)
            expect((kept.text, kept.kept)).to(equal((MODEL_WITH_NOTES, [])))

    with context("as a draw.io drawing, whose file holds a note a person added and a card they moved"):
        with before.each:
            self.kept = KeptDocument(Format("drawio")).onto(_drawing("7777", NOTE_CELL), _drawing("20", ORDER_CELL))

        with it("should keep the note in the drawing"):
            expect(self.kept.text).to(contain('id="person-note"', NOTE))

        with it("should keep the card where the person moved it"):
            expect(self.kept.text).to(contain('x="7777"'))

        with it("should hold the card the render added"):
            expect(self.kept.text).to(contain('id="order"'))

        with it("should name the note as kept, by its id and what it says"):
            expect(self.kept.kept).to(equal([f"person-note '{NOTE}'"]))

        with it("should name the card the render drew that the file did not hold, as what may have replaced the note"):
            expect(self.kept.added).to(equal(["order 'Order'"]))

        with context("rendered a second time"):
            with it("should change nothing"):
                twice = KeptDocument(Format("drawio")).onto(self.kept.text, _drawing("20", ORDER_CELL))
                expect(twice.text).to(equal(self.kept.text))

    # A thin slice drawn again places the file's cells itself, moving some over to make room for a new column.
    with context("as a draw.io drawing whose render placed the file's cells itself, and moved the card the person moved"):
        with before.each:
            self.kept = KeptDocument(Format("drawio"), layout_kept=True).onto(_drawing("7777", NOTE_CELL), _drawing("20", ORDER_CELL))

        with it("should leave the card where the render put it"):
            expect(self.kept.text).not_to(contain('x="7777"'))

        with it("should still keep the note only the file held"):
            expect(self.kept.text).to(contain('id="person-note"', NOTE))

    with context("as a draw.io drawing, whose file holds nothing the render does not draw, where the render drew it"):
        with it("should write the drawing exactly as rendered"):
            rendered = _drawing("20", ORDER_CELL)
            expect(KeptDocument(Format("drawio")).onto(_drawing("20"), rendered).text).to(equal(rendered))

    with context("as a draw.io drawing whose file holds only a note a person wrote, and none of the render's cells"):
        with before.each:
            self.kept = KeptDocument(Format("drawio")).onto(_drawing_of(NOTE_CELL), _drawing("20", ORDER_CELL))

        with it("should keep the note, since the render does not draw it"):
            expect(self.kept.text).to(contain('id="person-note"', 'id="cart"', 'id="order"'))

        with it("should name the note as kept"):
            expect(self.kept.kept).to(equal([f"person-note '{NOTE}'"]))

    with context("as a draw.io drawing rendered by a format that names its cells anew, whose file holds a note a person wrote"):
        with before.each:
            self.rendered = _drawing("20", ORDER_CELL).replace('id="cart"', 'id="cart-2"').replace('id="order"', 'id="order-2"')
            self.kept = KeptDocument(Format("drawio")).onto(_drawing("7777", ORDER_CELL, NOTE_CELL), self.rendered)

        with it("should keep the note"):
            expect(self.kept.kept).to(equal([f"person-note '{NOTE}'"]))

        with it("should not draw a second time the cards the render drew under other names"):
            expect((self.kept.text.count('value="Cart"'), self.kept.text.count('value="Order"'))).to(equal((1, 1)))

        # pml-web's systems domain model lost its inventory and mid-tier cards this way, and the result named none.
        with it("should name each card it left out, with the cell that says the same words"):
            expect(self.kept.dropped).to(equal(["cart 'Cart', drawn again as cart-2", "order 'Order', drawn again as order-2"]))

    with context("as a draw.io drawing whose file holds an arrow with no words on it, which the render does not draw"):
        with it("should keep the arrow when the render drew the file's other cells under the names the file gives them"):
            kept = KeptDocument(Format("drawio")).onto(_drawing("20", ARROW_CELL), _drawing("20", ORDER_CELL))
            expect(kept.kept).to(equal(["person-arrow ''"]))

        with context("when the render named every cell anew, since the arrow is then the format's own earlier arrow"):
            with before.each:
                rendered = _drawing("20").replace('id="cart"', 'id="cart-2"')
                self.kept = KeptDocument(Format("drawio")).onto(_drawing("20", ARROW_CELL), rendered)

            with it("should leave the arrow out"):
                expect(self.kept.kept).to(equal([]))

            with it("should name the arrow it left out"):
                expect(self.kept.dropped).to(contain("person-arrow '', with no words, on a page whose cells the render named anew"))

    with context("as a draw.io drawing whose cards a person placed on the page, which the render now draws inside their bounded context's container"):
        with before.each:
            self.kept = KeptDocument(Format("drawio")).onto(_drawing_of(PLACED_ORDERING, PLACED_CART), _drawing_of(RENDERED_ORDERING))

        with it("should keep the card where the person placed it on the page, measured from its container's corner"):
            expect((_geometry_of(self.kept.text, "cart")["x"], _geometry_of(self.kept.text, "cart")["y"])).to(equal(("400", "200")))

        with it("should keep the container as large as the person drew it"):
            expect((_geometry_of(self.kept.text, "ordering")["width"], _geometry_of(self.kept.text, "ordering")["height"])).to(equal(("1000", "600")))

    with context("as a draw.io drawing whose cards a person placed on the page, inside a container the file does not hold"):
        with before.each:
            self.kept = KeptDocument(Format("drawio")).onto(_drawing_of(PLACED_CART, NOTE_CELL), _drawing_of(RENDERED_ORDERING))
            self.ordering = _geometry_of(self.kept.text, "ordering")

        with it("should keep the card where the person placed it on the page"):
            expect((_geometry_of(self.kept.text, "cart")["x"], _geometry_of(self.kept.text, "cart")["y"])).to(equal(("30", "60")))

        with it("should draw the container round the card, with the room the render gives it"):
            expect((self.ordering["x"], self.ordering["y"], self.ordering["width"], self.ordering["height"])).to(equal(("470", "240", "400", "200")))

        with it("should draw the container behind every other cell of the page"):
            cells = [cell.get("id") for cell in ET.fromstring(self.kept.text).iter("mxCell")]
            expect(cells[:3]).to(equal(["0", "1", "ordering"]))

    # pml-web's systems bounded-context map: a person's own "System Wide" page was folded into the page the render draws.
    with context("as a draw.io drawing with a page of a person's own, which the render does not draw"):
        with before.each:
            own = NOTE_CELL + _box("cart", "Cart overview", 10, 10, 300, 80)
            self.kept = KeptDocument(Format("drawio")).onto(_pages(("Model", "model", _box("cart", "Cart", 20, 40, 120, 60)), ("System Wide", "system-wide", own)), _drawing("20", ORDER_CELL))
            self.document = ET.fromstring(self.kept.text)

        with it("should keep the page as its own page, after the pages the render draws"):
            expect([page.get("name") for page in self.document.iter("diagram")]).to(equal(["Model", "System Wide"]))

        with it("should keep every cell of the page on it, where the person placed it"):
            expect((_geometry_of(self.kept.text, "person-note", "System Wide")["x"], _geometry_of(self.kept.text, "cart", "System Wide")["width"])).to(equal(("900", "300")))

        with it("should keep none of the page's cells on the page the render draws"):
            expect(ET.tostring(next(self.document.iter("diagram")), encoding="unicode")).not_to(contain("person-note"))

        with it("should name each cell of the page as kept"):
            expect(self.kept.kept).to(equal([f"person-note '{NOTE}'", "cart 'Cart overview'"]))

    # A drawing whose second page holds what a person wrote, as pml-web's domain model drawing kept a page for each
    # bounded context: every page's cells are the file's, not only the first page's.
    with context("as a draw.io drawing of two pages, whose second page holds a note a person wrote"):
        with before.each:
            second = f'<diagram name="Inventory" id="inventory"><mxGraphModel><root><mxCell id="0" /><mxCell id="1" parent="0" />{NOTE_CELL}</root></mxGraphModel></diagram>'
            self.kept = KeptDocument(Format("drawio")).onto(_drawing("20").replace("</mxfile>", f"{second}</mxfile>"), _drawing("20", ORDER_CELL))

        with it("should keep the note in the drawing"):
            expect(self.kept.text).to(contain('id="person-note"'))

        with it("should name the note as kept"):
            expect(self.kept.kept).to(equal([f"person-note '{NOTE}'"]))

    # A drawing that is not well-formed, such as one whose kept document holds a raw `<module>` in an attribute, cannot be
    # read for what it holds, so a render onto it would write over every card a person placed and list none of them.
    with context("as a draw.io drawing that cannot be read"):
        with it("should refuse, naming the file, and leave it as it was"):
            broken = _drawing("7777", NOTE_CELL).replace('name="Model"', 'name="<module>"')
            expect(lambda: KeptDocument(Format("drawio"), path=Path("src/.context/domain-model.drawio")).onto(broken, _drawing("20"))).to(
                raise_error(ExistingFileUnreadable, contain("src/.context/domain-model.drawio")))

    with context("as a whiteboard whose file holds only a note a person wrote, and none of the render's elements"):
        with it("should keep the note"):
            only_note = json.dumps({"v": 1, "title": "Model", "order": ["note"], "elements": {"note": NOTE_ELEMENT}})
            expect(KeptDocument(Format("whiteboard")).onto(only_note, _board(20)).kept).to(equal([f"note '{NOTE}'"]))

    with context("as a whiteboard, whose file holds a note a person added and a card they moved"):
        with before.each:
            self.kept = KeptDocument(Format("whiteboard")).onto(_board(7777, note=NOTE_ELEMENT), _board(20, order={"type": "shape", "text": "Order", "x": 200, "y": 40, "w": 120, "h": 60}))
            self.board = json.loads(self.kept.text)

        with it("should keep the note on the board, drawn after what the render drew"):
            expect((self.board["elements"]["note"], self.board["order"])).to(equal((NOTE_ELEMENT, ["cart", "order", "note"])))

        with it("should keep the card where the person moved it"):
            expect(self.board["elements"]["cart"]["x"]).to(equal(7777))

        with it("should name the note as kept, by its id and what it says"):
            expect(self.kept.kept).to(equal([f"note '{NOTE}'"]))

        with it("should name the card the render drew that the file did not hold, as what may have replaced the note"):
            expect(self.kept.added).to(equal(["order 'Order'"]))

    with context("as a whiteboard whose render placed the file's elements itself, and moved the card the person moved"):
        with before.each:
            kept = KeptDocument(Format("whiteboard"), layout_kept=True).onto(_board(7777, note=NOTE_ELEMENT), _board(20))
            self.board = json.loads(kept.text)

        with it("should leave the card where the render put it"):
            expect(self.board["elements"]["cart"]["x"]).to(equal(20))

        with it("should still keep the note only the file held"):
            expect(self.board["elements"]["note"]).to(equal(NOTE_ELEMENT))

    with context("as a whiteboard, whose file holds nothing the render does not draw, where the render drew it"):
        with it("should write the board exactly as rendered"):
            rendered = _board(20, order={"type": "shape", "text": "Order", "x": 200, "y": 40, "w": 120, "h": 60})
            expect(KeptDocument(Format("whiteboard")).onto(_board(20), rendered).text).to(equal(rendered))

    with context("in markdown, whose heading the source now names otherwise, under the identity the file gives it"):
        with before.each:
            self.kept = KeptDocument(Format("markdown")).onto(MODEL_OF_CART, MODEL_OF_BASKET)

        with it("should keep no line for the renamed heading, since the render wrote the node it writes"):
            expect(self.kept.kept).to(equal([f"{NOTE}."]))

        with it("should name no line as what may have replaced it"):
            expect(self.kept.added).to(equal([]))

    with context("as a draw.io drawing whose card the source now names otherwise, drawn under another cell id with the identity the file gives it"):
        with before.each:
            kept = KeptDocument(Format("drawio")).onto(_drawing_of(_card("cart", "Cart", 7777)), _drawing_of(_card("basket", "Basket", 20)))
            self.kept, self.drawing = kept, kept.text

        with it("should not draw the file's card a second time"):
            expect((self.drawing.count(f'cdd_id="{CART_IDENTITY}"'), self.kept.kept)).to(equal((1, [])))

        with it("should keep the renamed card where the person moved it"):
            expect(self.drawing).to(contain('x="7777"'))

    with context("as a whiteboard whose card the source now draws under another role, with the identity the file gives it"):
        with before.each:
            before_board = json.dumps({"v": 1, "title": "Model", "order": [f"class.{CART_IDENTITY}"], "elements": {f"class.{CART_IDENTITY}": _element("Cart", 7777)}})
            after_board = json.dumps({"v": 1, "title": "Model", "order": [f"aggregate.{CART_IDENTITY}"], "elements": {f"aggregate.{CART_IDENTITY}": _element("Basket", 20)}})
            self.kept = KeptDocument(Format("whiteboard")).onto(before_board, after_board)
            self.board = json.loads(self.kept.text)

        with it("should not draw the file's card a second time"):
            expect((list(self.board["elements"]), self.kept.kept)).to(equal(([f"aggregate.{CART_IDENTITY}"], [])))

        with it("should keep the card where the person moved it"):
            expect(self.board["elements"][f"aggregate.{CART_IDENTITY}"]["x"]).to(equal(7777))
