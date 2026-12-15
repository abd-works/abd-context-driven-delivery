"""Where CDD last drew each cell of a drawing, kept beside the render stamps: what the next cdd server knows of it, and of
which cell's place a person gave (card 9b99bbcde8f2)."""

from pathlib import Path

from expects import be_none, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.drawio import DrawioFile
from harness.graph.drawn_places import DRAWN_PLACES_FOLDER, DrawnPlaces, LastDrawnUnreadable
from harness.guidance.cells_placed import CellsPlaced, PlacedCell
from harness.whiteboard import Box
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _drawing(card: str = "add-book", across: float = 25, bar: float = 20) -> str:
    """A drawing of one bar, and the card under it this far across."""
    drawing = DrawioFile()
    page = drawing.add_page("Story Map", "story-map")
    page.add("fill-cart", "Fill Cart", "", Box(bar, 300, 110, 60))
    page.add(card, "Add Book", "", Box(across, 461, 50, 50))
    return drawing.save()


def _placed(card: str = "add-book") -> CellsPlaced:
    return CellsPlaced((PlacedCell("fill-cart", "Fill Cart", "fill-cart", "fill-cart"), PlacedCell(card, "Add Book", "fill-cart", "fill-cart")))


with description("the places of a drawing's cells, as CDD last drew them") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.root = Path(SPEC_FOLDERS.made())
        self.drawing, self.kept_in = self.root / "story-map.drawio", self.root / ".sessions" / "main"
        self.places = DrawnPlaces(lambda: self.kept_in)
        self.places.redrawn(self.drawing, "", _drawing(), _placed())

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with it("should name a card a person dragged that the next server draws back"):
        told = DrawnPlaces(lambda: self.kept_in).redrawn(self.drawing, _drawing(across=150), _drawing(), _placed())
        expect(told).to(equal(("'Add Book' (add-book) stood at (150, 461), and is drawn at (25, 461).",)))

    with it("should name nothing when the card moved as far as its bar"):
        expect(self.places.redrawn(self.drawing, _drawing(across=40), _drawing(across=160, bar=140), _placed())).to(equal(()))

    with context("whose card a person dragged, and a render kept there"):
        with before.each:
            self.places.redrawn(self.drawing, _drawing(across=40), _drawing(across=40), _placed())

        with it("should name the card once a later draw puts it back"):
            expect(self.places.redrawn(self.drawing, _drawing(across=40), _drawing(), _placed())[0]).to(contain("stood at (40, 461), and is drawn at (25, 461)"))

        with it("should know the card by its new id once its story is renamed"):
            renamed = _drawing("add-novel", across=40)
            self.places.redrawn(self.drawing, renamed, renamed, None, {"add-book": "add-novel"})
            expect(self.places.redrawn(self.drawing, renamed, _drawing("add-novel"), _placed("add-novel"))[0]).to(contain("(add-novel) stood at (40, 461)"))

    with context("of a practice whose render says nothing of the cells it placed"):
        with it("should keep no record"):
            other = self.root / "modules.drawio"
            self.places.redrawn(other, "", _drawing(), None)
            expect(self.places.last(other)).to(be_none)

    with context("whose record is no record"):
        with it("should refuse it, naming the file"):
            file = next((self.kept_in / DRAWN_PLACES_FOLDER).iterdir())
            file.write_text("{}", encoding="utf-8")
            expect(lambda: self.places.last(self.drawing)).to(raise_error(LastDrawnUnreadable, contain(file.name)))
