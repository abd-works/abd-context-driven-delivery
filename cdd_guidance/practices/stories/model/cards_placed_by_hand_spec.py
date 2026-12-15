"""A story map drawn again in draw.io and on a whiteboard over a drawing whose cards a person moved: one story's card far
below its line, and a whole epic moved right and down. Each edit of the map is drawn over that drawing by itself."""

import json
import xml.etree.ElementTree as ET

from expects import be_empty, equal, expect
from mamba import before, description, it

from cdd_guidance.practices.stories.model.drawio.nodes import DrawIOStoryMap
from cdd_guidance.practices.stories.model.fixtures.round_trip_story_map import outline
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.model.whiteboard.nodes import WhiteboardStoryMap
from harness.drawio import DrawioFile
from harness.guidance.practice_formats import Written
from harness.whiteboard import Whiteboard

STORY_MAP = """# (E) Sell Books
## (E) Fill Cart
### (S) Customer --> Add Book
### (S) Customer --> Change Quantity
### (S) Customer --> Empty Cart
## (E) Check Out
### (S) Customer --> Pay For Cart
## (E) Return Books
### (S) Clerk --> Refund Book
## (E) Give Gifts
# (E) Run Shop
## (E) Count Stock
### (S) Clerk --> Count Books
"""
ADD_BOOK, EMPTY_CART, PAY, COUNT = (f"### (S) {line}\n" for line in ("Customer --> Add Book", "Customer --> Empty Cart", "Customer --> Pay For Cart", "Clerk --> Count Books"))
WRAP = "### (S) Clerk --> Wrap Gift\n"
EDITS = {
    "added last, beside a sub-epic": STORY_MAP.replace(EMPTY_CART, EMPTY_CART + WRAP),
    "added last, beside nothing": STORY_MAP + WRAP,
    "added between": STORY_MAP.replace(EMPTY_CART, WRAP + EMPTY_CART),
    "added first": STORY_MAP.replace(ADD_BOOK, WRAP + ADD_BOOK),
    "estimate": STORY_MAP.replace("## (E) Check Out\n", "## (E) Check Out\n\n* approx 4 more stories\n\n"),
    "estimate of a sub-epic with no story": STORY_MAP.replace("## (E) Give Gifts\n", "## (E) Give Gifts\n\n* approx 4 more stories\n\n"),
    "moved": STORY_MAP.replace(EMPTY_CART, "").replace(ADD_BOOK, EMPTY_CART + ADD_BOOK),
}
ESTIMATE = "* approx 4 more stories"
# How far a person moved the card of Change Quantity down, and the epic Run Shop right and down.
CARD_DOWN, EPIC_RIGHT, EPIC_DOWN = 900, 700, 60


class Drawn:
    """A story map drawn in one format, read by where each bar, card and estimate stands."""

    def __init__(self, story_map_class: type, text: str) -> None:
        self._format = story_map_class
        self.text = text

    @classmethod
    def in_each_format(cls) -> "list[Drawn]":
        return [cls(format, format().render(MarkdownStoryMap().parse(STORY_MAP))) for format in (DrawIOStoryMap, WhiteboardStoryMap)]

    def again(self, markdown: str) -> "Drawn":
        """The story map markdown writes, drawn over this drawing."""
        return Drawn(self._format, self._format().render(MarkdownStoryMap().parse(markdown), Written(self.text)))

    @property
    def outline(self) -> list:
        return outline(self._format().parse(self.text), with_scenarios=False)

    @property
    def boxes(self) -> dict:
        """The box of each bar, story card and estimate, by its words."""
        if self._format is DrawIOStoryMap:
            return {cell.label.strip(): cell.box for cell in DrawioFile.from_text(self.text).whole.cells if cell.is_vertex and cell.label and not cell.id.endswith("/actor")}
        return {shape.text.splitlines()[-1]: shape.box for shape in Whiteboard.from_text(self.text).shapes}

    @property
    def cards(self) -> dict:
        bars = ("Sell Books", "Fill Cart", "Check Out", "Return Books", "Give Gifts", "Run Shop", "Count Stock")
        return {words: box for words, box in self.boxes.items() if words not in bars}

    def laid_out_by_hand(self) -> "Drawn":
        """This drawing once the person moved one card down and the second epic right and down."""
        first, card = self.boxes["Run Shop"].x, self.boxes["Change Quantity"]
        return Drawn(self._format, (self._drawing_moved if self._format is DrawIOStoryMap else self._board_moved)(lambda x: self._moved_by(x, first, card)))

    def _moved_by(self, x: float, first: float, card) -> tuple:
        return (EPIC_RIGHT, EPIC_DOWN) if x >= first else (0, CARD_DOWN if x == card.x else 0)

    def _drawing_moved(self, by) -> str:
        document = ET.fromstring(self.text)
        for cell in document.iter("mxCell"):
            place = cell.find("mxGeometry")
            if place is not None and cell.get("vertex"):
                right, down = by(float(place.get("x")))
                place.set("x", str(float(place.get("x")) + right))
                place.set("y", str(float(place.get("y")) + down))
        return ET.tostring(document, encoding="unicode")

    def _board_moved(self, by) -> str:
        board = json.loads(self.text)
        for element in board["elements"].values():
            right, down = by(element["x"])
            element.update(x=element["x"] + right, y=element["y"] + down)
        return json.dumps(board)


def _right(box) -> float:
    return box.x + box.w


with description("the drawings of a story map whose cards a person moved, drawn again after an edit") as self:
    with before.all:
        self.laid_out = Drawn.in_each_format()
        self.by_hand = [drawn.laid_out_by_hand() for drawn in self.laid_out]
        self.after = {edit: [drawn.again(markdown) for drawn in self.by_hand] for edit, markdown in EDITS.items()}
        self.placed = lambda edit: [drawn.boxes for drawn in self.after[edit]]

    with it("should leave every card and bar it held where it stood"):
        moved = {edit: [(words, box) for drawn, held in zip(again, self.by_hand) for words, box in held.boxes.items() if (drawn.boxes[words].x, drawn.boxes[words].y) != (box.x, box.y)] for edit, again in self.after.items() if edit != "moved"}
        expect({edit: found for edit, found in moved.items() if found}).to(be_empty)

    with it("should put a story added after the last one below it, where another sub-epic stands beside it"):
        expect([(boxes["Wrap Gift"].x == boxes["Empty Cart"].x, boxes["Wrap Gift"].y > boxes["Empty Cart"].y) for boxes in self.placed("added last, beside a sub-epic")]).to(equal([(True, True)] * 2))

    with it("should put a story added after the last one beside it, where nothing stands, and grow its sub-epic and epic over it"):
        beside = [(boxes["Wrap Gift"].x > boxes["Count Books"].x, boxes["Wrap Gift"].y == boxes["Count Books"].y, *(_right(boxes[bar]) >= _right(boxes["Wrap Gift"]) for bar in ("Count Stock", "Run Shop"))) for boxes in self.placed("added last, beside nothing")]
        expect(beside).to(equal([(True, True, True, True)] * 2))

    with it("should put a story added between two others below the one before it"):
        expect([(boxes["Wrap Gift"].x == boxes["Change Quantity"].x, boxes["Wrap Gift"].y > boxes["Change Quantity"].y) for boxes in self.placed("added between")]).to(equal([(True, True)] * 2))

    with it("should put a sub-epic's estimate below its last story, where another sub-epic stands beside it"):
        expect([(boxes[ESTIMATE].x == boxes["Pay For Cart"].x, boxes[ESTIMATE].y > boxes["Pay For Cart"].y, _right(boxes[ESTIMATE]) <= _right(boxes["Check Out"])) for boxes in self.placed("estimate")]).to(equal([(True, True, True)] * 2))

    with it("should move only the story an edit puts before another"):
        moved = [[words for words, box in held.boxes.items() if (boxes[words].x, boxes[words].y) != (box.x, box.y)] for boxes, held in zip(self.placed("moved"), self.by_hand)]
        expect(moved).to(equal([["Empty Cart"]] * 2))

    with it("should read back as the story map after each edit"):
        otherwise = [edit for edit, again in self.after.items() for drawn in again if drawn.outline != outline(MarkdownStoryMap().parse(EDITS[edit]), with_scenarios=False)]
        expect(otherwise).to(be_empty)

    with it("should draw no card over another"):
        covered = [(edit, words, other) for edit, again in self.after.items() for drawn in again for at, (words, box) in enumerate(drawn.cards.items()) for other, its in list(drawn.cards.items())[at + 1:] if box.overlaps(its)]
        expect(covered).to(be_empty)

    with it("should lay a drawing nobody moved a card of out again, each sub-epic's stories side by side"):
        line = [drawn.again(EDITS["added last, beside a sub-epic"]).boxes for drawn in self.laid_out]
        names = ("Add Book", "Change Quantity", "Empty Cart", "Wrap Gift", "Pay For Cart", "Refund Book", "Count Books")
        expect([(len({boxes[name].y for name in names}), sorted(names, key=lambda name: boxes[name].x) == list(names)) for boxes in line]).to(equal([(1, True)] * 2))
