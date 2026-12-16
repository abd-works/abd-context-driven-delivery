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

from harness.drawio.drawio import KeepsDocumentInDrawing
from harness.guidance.kept_document import ExistingFileUnreadable, KeptDocument
from harness.markdown.format import Format, SourceDocument
from harness.whiteboard import KeepsDocumentOnBoard

NOTE = "Ask Dana before changing this"
MODEL = "# Domain Model\n\n## Cart\n\nA cart holds lines.\n"
STORY_MAP = SourceDocument(Format("markdown"), "# Story Map\n\nPeople buy books.\n")
MODEL_WITH_NOTES = f"# Domain Model\n\n## Cart\n\nA cart holds lines.\n\n{NOTE}.\n\n## Open questions\n\n- Who owns returns?\n"
TWO_CARDS_SAYING = "# Stories\n\n## Taken\n\n+ said: str\n\n## Given\n\n+ said: str\n"
SEPARATED = "# Notes\n\n---\n\n```\nrun\n```\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n---\n\n```\nstop\n```\n"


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

    with context("in markdown, whose file writes one line in two places and the render writes it in one"):
        with it("should keep the second copy, since the render loses it"):
            # Two class cards each write `+ said: str`; a render of the first from its model writes it no more.
            kept = KeptDocument(Format("markdown")).onto(TWO_CARDS_SAYING, TWO_CARDS_SAYING.replace("## Taken\n\n+ said: str\n", "## Taken\n\n"))
            expect(kept.kept).to(equal(["+ said: str"]))

    with context("in markdown, whose file and render write the same lines more than once"):
        with it("should set nothing apart"):
            # The render writes the two cards in the other order; each `+ said: str` is still written once for each copy.
            kept = KeptDocument(Format("markdown")).onto(TWO_CARDS_SAYING, "# Stories\n\n## Given\n\n+ said: str\n\n## Taken\n\n+ said: str\n")
            expect(kept.kept).to(equal([]))

    with context("in markdown, whose file and render write the same separators and code fences beside a table rule"):
        with it("should set nothing apart"):
            kept = KeptDocument(Format("markdown")).onto(SEPARATED, SEPARATED)
            expect(kept.kept).to(equal([]))

        with context("that writes more bare separators than the render"):
            with it("should set apart each separator past those the render writes alone, since the table rule both write is the file's own"):
                # The file writes `---` alone three times; the render writes it alone once, and its `|---|---|` is the
                # file's own table rule, written the same, so it stands for none of them: the other two are set apart,
                # where a person sees them and deletes them, rather than dropped without a word.
                file = "# Notes\n\n---\n\n| a | b |\n|---|---|\n\n---\n\n---\n"
                kept = KeptDocument(Format("markdown")).onto(file, "# Notes\n\n---\n\n| a | b |\n|---|---|\n")
                expect(kept.kept).to(equal(["---", "---"]))

    with context("in markdown, whose file writes a line twice that the render writes once inside a longer line"):
        with it("should keep the second copy, since the longer line holds only one"):
            # The render writes Taken's field with its relationship on it, and Given's not at all: the longer line keeps
            # one `+ said: str`, and the other is set apart, as render-keeps-every-line asks.
            rendered = "# Stories\n\n## Taken\n\n<< composition >> + said: str\n\n## Given\n"
            kept = KeptDocument(Format("markdown")).onto(TWO_CARDS_SAYING, rendered)
            expect(kept.kept).to(equal(["+ said: str"]))

    with context("in markdown, whose file writes a lone dash and a lone bar the render does not write"):
        with it("should set both apart, though the render writes each inside a line the file writes the same"):
            # The list item and the table row are the file's own lines, written the same by the render, so neither
            # also stands for the lone `-` or `|` a person left under them.
            file = "# Notes\n\n- Who owns returns?\n\n-\n\n| a | b |\n\n|\n"
            kept = KeptDocument(Format("markdown")).onto(file, "# Notes\n\n- Who owns returns?\n\n| a | b |\n")
            expect(kept.kept).to(equal(["-", "|"]))

    with context("in markdown, whose file writes a line and a shorter line inside it, and the render writes only the longer"):
        with it("should set the shorter apart, since the longer is the file's own line written the same"):
            # The shorter line comes first in the file, and is still set apart: the render's one longer line is the
            # file's own longer line, wherever the two stand.
            file = "# Stories\n\n## Taken\n\n+ said: str\n\n<< composition >> + said: str\n"
            kept = KeptDocument(Format("markdown")).onto(file, "# Stories\n\n## Taken\n\n<< composition >> + said: str\n")
            expect(kept.kept).to(equal(["+ said: str"]))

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

    # Card 61dc55ac7e6a: the same for a node edit's draw of the story map's draw.io drawing.
    with context("as a draw.io drawing whose file keeps the document it was drawn from, which the render keeps none of"):
        with before.each:
            drawing = KeepsDocumentInDrawing()
            self.kept = drawing.document_kept_in(KeptDocument(Format("drawio")).onto(drawing.keeping(_drawing("7777"), STORY_MAP), _drawing("20", ORDER_CELL)).text)

        with it("should keep that document"):
            expect(self.kept).to(equal(STORY_MAP))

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

    # tools-model.drawio gained a page of an earlier render, "CleanEngineering Model", in front of its module's page,
    # "tools", both drawing the module's cards: each render was drawn onto both, the first page's places winning (card
    # 738d3fbb5159). The page the render draws is found by its id, and the other page is left as it was.
    with context("as a draw.io drawing whose page the render draws comes after another page drawing the same cards"):
        with before.each:
            self.other = ("CleanEngineering Model", "CleanEngineering-model", _box("cart", "Cart", 700, 700, 120, 60) + _box("order", "Order", 900, 700, 120, 60))
            self.kept = KeptDocument(Format("drawio")).onto(_pages(self.other, ("Model", "model", _box("cart", "Cart", 20, 40, 120, 60))), _drawing("20", ORDER_CELL))
            self.document = ET.fromstring(self.kept.text)

        with it("should keep the pages in the order the file gave them"):
            expect([page.get("name") for page in self.document.iter("diagram")]).to(equal(["CleanEngineering Model", "Model"]))

        with it("should leave the other page as it was"):
            other = ET.tostring(next(self.document.iter("diagram")), encoding="unicode")
            expect(other).to(equal(ET.tostring(ET.fromstring(_pages(self.other)).find("diagram"), encoding="unicode")))

        with it("should draw the render on the page with its id"):
            expect(ET.tostring(self.document.findall("diagram")[1], encoding="unicode")).to(contain('id="order"'))

        with it("should keep each card where the page with its id placed it"):
            expect(_geometry_of(self.kept.text, "cart", "Model")["x"]).to(equal("20"))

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
            expect(KeptDocument(Format("claude_artifact")).onto(only_note, _board(20)).kept).to(equal([f"note '{NOTE}'"]))

    with context("as a whiteboard, whose file holds a note a person added and a card they moved"):
        with before.each:
            self.kept = KeptDocument(Format("claude_artifact")).onto(_board(7777, note=NOTE_ELEMENT), _board(20, order={"type": "shape", "text": "Order", "x": 200, "y": 40, "w": 120, "h": 60}))
            self.board = json.loads(self.kept.text)

        with it("should keep the note on the board, drawn after what the render drew"):
            expect((self.board["elements"]["note"], self.board["order"])).to(equal((NOTE_ELEMENT, ["cart", "order", "note"])))

        with it("should keep the card where the person moved it"):
            expect(self.board["elements"]["cart"]["x"]).to(equal(7777))

        with it("should name the note as kept, by its id and what it says"):
            expect(self.kept.kept).to(equal([f"note '{NOTE}'"]))

        with it("should name the card the render drew that the file did not hold, as what may have replaced the note"):
            expect(self.kept.added).to(equal(["order 'Order'"]))

    with context("as a whiteboard, whose file holds an element a person made another size"):
        with before.each:
            onto = KeptDocument(Format("claude_artifact")).onto
            self.width_of = lambda held, rendered: json.loads(onto(_board(20, order=held), _board(20, order=rendered)).text)["elements"]["order"]["w"]

        with it("should keep it as large as the person drew it, and grow it with what the render puts in it"):
            card = {"type": "shape", "text": "Order", "x": 200, "y": 40, "w": 120, "h": 60}
            expect([self.width_of({**card, "w": 300}, card), self.width_of(card, {**card, "w": 300})]).to(equal([300, 300]))

        with it("should leave one drawn in pieces as wide as the render draws it"):
            onto, bar = KeptDocument(Format("claude_artifact")).onto, {"type": "shape", "text": "Order", "x": 200, "y": 40, "w": 900, "h": 60}
            board = json.loads(onto(_board(20, order=bar), _board(20, order={**bar, "w": 800}, **{"order~2": {**bar, "text": "", "x": 1000, "w": 800}})).text)
            expect(board["elements"]["order"]["w"]).to(equal(800))

    with context("as a whiteboard whose render placed the file's elements itself, and moved the card the person moved"):
        with before.each:
            kept = KeptDocument(Format("claude_artifact"), layout_kept=True).onto(_board(7777, note=NOTE_ELEMENT), _board(20))
            self.board = json.loads(kept.text)

        with it("should leave the card where the render put it"):
            expect(self.board["elements"]["cart"]["x"]).to(equal(20))

        with it("should still keep the note only the file held"):
            expect(self.board["elements"]["note"]).to(equal(NOTE_ELEMENT))

    with context("as a whiteboard, whose file holds nothing the render does not draw, where the render drew it"):
        with it("should write the board exactly as rendered"):
            rendered = _board(20, order={"type": "shape", "text": "Order", "x": 200, "y": 40, "w": 120, "h": 60})
            expect(KeptDocument(Format("claude_artifact")).onto(_board(20), rendered).text).to(equal(rendered))

    # Card 61dc55ac7e6a: a node edit draws the story map's whiteboard again from the model the graph holds, which keeps
    # no document, and the board lost the story map it kept in its meta.
    with context("as a whiteboard whose file keeps the document it was drawn from, which the render keeps none of"):
        with before.each:
            board = KeepsDocumentOnBoard()
            self.kept = board.document_kept_in(KeptDocument(Format("claude_artifact")).onto(board.keeping(_board(7777), STORY_MAP), _board(20)).text)

        with it("should keep that document"):
            expect(self.kept).to(equal(STORY_MAP))

    with context("as a draw.io drawing whose render takes off a cell it drew before, beside a person's own cell saying the same words"):
        with before.each:
            moved, own = _box("cart/actor", "Customer", 7777, 300, 80, 40), _box("person-customer", "Customer", 900, 900, 80, 40)
            self.kept = KeptDocument(Format("drawio"), layout_kept=True, rewritten=("cart/actor",)).onto(_drawing("20", moved, own), _drawing("20"))

        with it("should leave the cell it takes off out, wherever the person moved it"):
            expect(self.kept.text).not_to(contain('id="cart/actor"'))

        with it("should keep the person's own cell"):
            expect((self.kept.kept, _geometry_of(self.kept.text, "person-customer")["x"])).to(equal((["person-customer 'Customer'"], "900")))

        with it("should name the cell it left out"):
            expect(self.kept.dropped).to(equal(["cart/actor 'Customer', taken off by the render"]))

    with context("as a whiteboard whose render takes off an element it drew before, beside a person's own element saying the same words"):
        with before.each:
            drawn = {"type": "text", "text": "Customer", "x": 7777, "y": 300, "w": 80, "h": 40}
            self.own = {**drawn, "x": 900, "y": 900}
            board = _board(20, **{"cart/actor": drawn, "person-customer": self.own})
            self.kept = KeptDocument(Format("claude_artifact"), layout_kept=True, rewritten=("cart/actor",)).onto(board, _board(20))
            self.board = json.loads(self.kept.text)

        with it("should leave the element it takes off out, wherever the person moved it"):
            expect("cart/actor" in self.board["elements"] or "cart/actor" in self.board["order"]).to(equal(False))

        with it("should keep the person's own element where they put it"):
            expect((self.board["elements"]["person-customer"], self.kept.kept)).to(equal((self.own, ["person-customer 'Customer'"])))

        with it("should name the element it left out"):
            expect(self.kept.dropped).to(equal(["cart/actor 'Customer', taken off by the render"]))

        with it("should leave it out with the words a person wrote on it, naming those words"):
            worded = {"type": "text", "text": "Any customer", "x": 7777, "y": 300, "w": 80, "h": 40}
            kept = KeptDocument(Format("claude_artifact"), rewritten=("cart/actor",)).onto(_board(20, **{"cart/actor": worded}), _board(20))
            expect((kept.text, kept.dropped)).to(equal((_board(20), ["cart/actor 'Any customer', taken off by the render"])))

    with context("as a whiteboard whose file holds elements saying the words of a card the render draws"):
        with before.each:
            words, self.own = {"type": "text", "text": "Order"}, {"type": "text", "text": "Order", "x": 900, "y": 900, "w": 80, "h": 40}
            self.older, again = {**words, "x": 700, "y": 900, "w": 80, "h": 40}, {"type": "shape", **words, "x": 200, "y": 40, "w": 120, "h": 60}
            board = _board(20, **{"person-order": self.own, "order": self.older, "class.0aedc74188": again})
            self.kept = KeptDocument(Format("claude_artifact"), layout_kept=True).onto(board, _board(20, **{"class.f271c07704": again}))
            self.elements = json.loads(self.kept.text)["elements"]

        with it("should keep a person's own element, whose id no render gives"):
            expect((self.elements.get("person-order"), "person-order 'Order'" in self.kept.kept)).to(equal((self.own, True)))

        with it("should keep an element of an older board whose id does not tell whose it is"):
            expect((self.elements.get("order"), "order 'Order'" in self.kept.kept)).to(equal((self.older, True)))

        with it("should leave out a card an earlier render drew, drawn again under another key, and name it"):
            expect(("class.0aedc74188" in self.elements, self.kept.dropped)).to(equal((False, ["class.0aedc74188 'Order', drawn again as class.f271c07704"])))

    with context("as a whiteboard that held none of the elements the render draws, with a sketch a person drew and a line an earlier render drew, no words on either"):
        with before.each:
            self.sketch = {"type": "draw", "x": 500, "y": 600, "points": [0, 0, 40, 30]}
            # A lane of a thin slice, an arrow of a class diagram and one of a domain model's contexts, as renders key them.
            self.earlier = {"lane.86fff44e92~2": {"type": "container", "x": 20, "y": 279}, "composition.member.0aedc74188": {"type": "arrow"}, "needs.f271c07704": {"type": "arrow"}}
            held = {"sketch-1": self.sketch, **self.earlier}
            self.kept = KeptDocument(Format("claude_artifact")).onto(json.dumps({"order": list(held), "elements": held}), _board(20))
            self.elements = json.loads(self.kept.text)["elements"]

        with it("should keep the sketch as it was"):
            expect((self.elements.get("sketch-1"), self.kept.kept)).to(equal((self.sketch, ["sketch-1 ''"])))

        with it("should leave the earlier render's line out"):
            expect([name for name in self.earlier if name in self.elements]).to(equal([]))

    with context("as a draw.io drawing whose cells the render named anew, with a shape and a card a person drew in the draw.io editor"):
        with before.each:
            own = [_box("Vd8pLq2RkW0sTz_xYb1C-7", "", 600, 500, 90, 40), _box("a9Jm-Uq4ZtB7cNf2HsKe-12", "Cart", 700, 500, 90, 40)]
            arrow = '<mxCell id="24" style="endArrow=classic;" edge="1" parent="1"><mxGeometry relative="1" as="geometry" /></mxCell>'
            self.kept = KeptDocument(Format("drawio")).onto(_drawing("20", *own, arrow), _drawing("20").replace('id="cart"', 'id="cart-2"'))

        with it("should keep the shape, which has no words on it"):
            expect(dict(_geometry_of(self.kept.text, "Vd8pLq2RkW0sTz_xYb1C-7"))).to(equal({"x": "600", "y": "500", "width": "90", "height": "40", "as": "geometry"}))

        with it("should keep the card, though the render drew a card of the same words"):
            expect(self.kept.kept).to(contain("a9Jm-Uq4ZtB7cNf2HsKe-12 'Cart'"))

        with it("should leave an earlier render's arrow out"):
            expect(self.kept.dropped).to(equal(["cart 'Cart', drawn again as cart-2", "24 '', with no words, on a page whose cells the render named anew"]))


# Card 76b4ee2bb43f: the document a drawing keeps was the one the last whole render wrote, so each node edit's draw kept a
# story map that no longer said what the file says; each draw now writes the file's text as it is in its place.
STORY_MAP_NOW = SourceDocument(Format("markdown"), "# Story Map\n\nPeople buy and return books.\n")


with description("a drawing or board given the document it is drawn from as that file holds it now") as self:
    with context("as a draw.io drawing that keeps the document a render wrote before"):
        with before.each:
            drawing = KeepsDocumentInDrawing()
            self.held = drawing.keeping(_drawing("20", ORDER_CELL), STORY_MAP)
            self.text = KeptDocument(Format("drawio")).with_document(self.held, STORY_MAP_NOW)
            self.kept = drawing.document_kept_in(self.text)

        with it("should keep the document as the file holds it now"):
            expect(self.kept).to(equal(STORY_MAP_NOW))

        with it("should keep every cell it drew"):
            expect(dict(_geometry_of(self.text, "order"))).to(equal(dict(_geometry_of(self.held, "order"))))

    with context("as a draw.io drawing that keeps that document already"):
        with it("should be left as it is, every character"):
            held = KeepsDocumentInDrawing().keeping(_drawing("20"), STORY_MAP)
            expect(KeptDocument(Format("drawio")).with_document(held, STORY_MAP)).to(equal(held))

    with context("as a draw.io drawing that keeps no document"):
        with it("should be left as it is, since a whole render says which drawings keep one"):
            expect(KeptDocument(Format("drawio")).with_document(_drawing("20"), STORY_MAP_NOW)).to(equal(_drawing("20")))

    with context("as a whiteboard that keeps the document a render wrote before"):
        with before.each:
            board = KeepsDocumentOnBoard()
            self.held = board.keeping(_board(20), STORY_MAP)
            self.text = KeptDocument(Format("claude_artifact")).with_document(self.held, STORY_MAP_NOW)

        with it("should keep the document as the file holds it now"):
            expect(KeepsDocumentOnBoard().document_kept_in(self.text)).to(equal(STORY_MAP_NOW))

        with it("should keep every other field of the board as it was"):
            held, now = json.loads(self.held), json.loads(self.text)
            expect({key: value for key, value in now.items() if key != "document"}).to(equal({key: value for key, value in held.items() if key != "document"}))

    with context("as a whiteboard that keeps no document"):
        with it("should be left as it is"):
            expect(KeptDocument(Format("claude_artifact")).with_document(_board(20), STORY_MAP_NOW)).to(equal(_board(20)))
