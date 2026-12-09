import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from harness.graph.drawn_cells import DrawnCells
from harness.graph.file_texts import FileTexts

DRAWING = (
    '<mxfile><diagram><mxGraphModel><root><mxCell id="0" /><mxCell id="1" parent="0" />'
    '<UserObject label="Fill Cart" id="sell-books/fill-cart"><mxCell vertex="1" parent="1" /></UserObject>'
    '<mxCell id="sell-books/fill-cart/add-book/actor" value="Shopper" vertex="1" parent="1" />'
    '<mxCell id="sell-books/fill-cart/add-book" value="Add Book" vertex="1" parent="1" />'
    '<mxCell id="sell-books/fill-cart/add-booking" value="Add Booking" vertex="1" parent="1" />'
    '<mxCell id="link" edge="1" source="sell-books/fill-cart/add-book" target="sell-books/fill-cart" parent="1" />'
    "</root></mxGraphModel></diagram></mxfile>\n"
)


def renamed(old_id: str, new_id: str, old_name: str, new_name: str) -> tuple[bool, str]:
    """Whether the drawing's cell old_id was renamed, and the drawing as it is after."""
    path = Path(tempfile.mkdtemp()) / "story-map.drawio"
    path.write_text(DRAWING, encoding="utf-8")
    written = DrawnCells(FileTexts(), path).renamed(old_id, new_id, old_name, new_name)
    return written, path.read_text(encoding="utf-8")


with description("the cells a node is drawn as in a draw.io file"):
    with context("that draws the node's cell"):
        with before.all:
            self.written, self.drawing = renamed("sell-books/fill-cart/add-book", "sell-books/fill-cart/add-title", "Add Book", "Add Title")

        with it("should say it wrote the drawing"):
            expect(self.written).to(equal(True))

        with it("should label the cell with the new name"):
            expect('id="sell-books/fill-cart/add-title" value="Add Title"' in self.drawing).to(equal(True))

        with it("should give each cell under it an id under the new one"):
            expect('id="sell-books/fill-cart/add-title/actor"' in self.drawing).to(equal(True))

        with it("should point every link that named the cell at its new id"):
            expect('source="sell-books/fill-cart/add-title"' in self.drawing).to(equal(True))

        with it("should leave a cell whose id only starts with the same words as it was"):
            expect('id="sell-books/fill-cart/add-booking" value="Add Booking"' in self.drawing).to(equal(True))

    with context("that draws the node in a cell wrapped to carry a link"):
        with it("should write the new name as the wrapper's label"):
            _written, drawing = renamed("sell-books/fill-cart", "sell-books/stock-cart", "Fill Cart", "Stock Cart")
            expect('<UserObject label="Stock Cart" id="sell-books/stock-cart">' in drawing).to(equal(True))

    with context("that draws the node's cells inside it under ids of another shape"):
        with before.all:
            path = Path(tempfile.mkdtemp()) / "domain-model.drawio"
            path.write_text('<mxCell id="aggregate-o-order" value="Order" /><mxCell id="o-order--order" value="Order" /><mxCell id="e" source="o-order--order" target="o-order-line--x" />', encoding="utf-8")
            DrawnCells(FileTexts(), path).renamed("aggregate-o-order", "aggregate-o-purchase", "Order", "Purchase", ("o-order--", "o-purchase--"))
            self.drawing = path.read_text(encoding="utf-8")

        with it("should give each cell drawn inside it an id that starts as the new name's do"):
            expect('<mxCell id="o-purchase--order" value="Order" />' in self.drawing).to(equal(True))

        with it("should point every link that named one of them at its new id"):
            expect('source="o-purchase--order"' in self.drawing).to(equal(True))

        with it("should leave an id that starts otherwise as it was"):
            expect('target="o-order-line--x"' in self.drawing).to(equal(True))

    with context("that draws the node in a card whose label writes more than its name"):
        with it("should write the new name in place of the old, the rest of the label as it was"):
            path = Path(tempfile.mkdtemp()) / "model.drawio"
            path.write_text('<mxCell id="m--changelog" value="&lt;b&gt;ChangeLog&lt;/b&gt;&lt;br&gt;+ append()" />', encoding="utf-8")
            DrawnCells(FileTexts(), path).renamed("m--changelog", "m--changejournal", "ChangeLog", "ChangeJournal")
            expect(path.read_text(encoding="utf-8")).to(equal('<mxCell id="m--changejournal" value="&lt;b&gt;ChangeJournal&lt;/b&gt;&lt;br&gt;+ append()" />'))

    with context("whose cell's label does not write the old name"):
        with it("should say it did not write the drawing"):
            expect(renamed("sell-books/fill-cart/add-book", "sell-books/fill-cart/add-title", "Remove Book", "Add Title")[0]).to(equal(False))

    with context("that draws no cell for the node"):
        with it("should say it did not write the drawing"):
            expect(renamed("sell-books/gone", "sell-books/still-gone", "Gone", "Still Gone")).to(equal((False, DRAWING)))

    with context("with a name that XML must escape"):
        with it("should write the name escaped"):
            _written, drawing = renamed("sell-books/fill-cart/add-book", "sell-books/fill-cart/add-a-b", "Add Book", 'Add "A" & <B>')
            expect('value="Add &quot;A&quot; &amp; &lt;B&gt;"' in drawing).to(equal(True))

    with context("that keys a cell by the node's path among others', such as an arrow between two screens"):
        with before.each:
            path = Path(tempfile.mkdtemp()) / "ux.drawio"
            path.write_text(DRAWING, encoding="utf-8")
            DrawnCells(FileTexts(), path).moved("link", "transition/a/to/b")
            self.drawing = path.read_text(encoding="utf-8")

        with it("should give the cell its new id, its label and its ends as they were"):
            expect('<mxCell id="transition/a/to/b" edge="1" source="sell-books/fill-cart/add-book" target="sell-books/fill-cart" parent="1" />' in self.drawing).to(equal(True))

    with context("that draws no cell keyed by the old id"):
        with it("should leave the drawing as it was"):
            path = Path(tempfile.mkdtemp()) / "ux.drawio"
            path.write_text(DRAWING, encoding="utf-8")
            DrawnCells(FileTexts(), path).moved("transition/gone/to/b", "transition/still-gone/to/b")
            expect(path.read_text(encoding="utf-8")).to(equal(DRAWING))
