"""Each edit of a thin slice's increments drawn in the thin slice's draw.io drawing and on its whiteboard, on one
Bookshop whose drawings a person laid out: the second lane moved down, and a note beside the lanes."""

import json
import time
import xml.etree.ElementTree as ET

from expects import be_empty, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.diagram_story_map import DiagramIncrement
from cdd_guidance.practices.stories.model.drawio.nodes import DrawIOStoryMap
from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import (
    BARE_STORY, EDIT_TARGET_SECONDS, FILES, FIRST, MAP, OTHER_STORY, PAYING, SECOND, SLICE, STORY, Shop,
)
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.model.whiteboard.nodes import WhiteboardStoryMap
from cdd_guidance.practices.stories.stories import Stories
from harness.drawio import DrawioFile
from harness.guidance.practice_formats import Written
from harness.whiteboard import Whiteboard
from space.session.sessions import Sessions
from space.session.spec_support.spec_folders import SPEC_FOLDERS

THIN_SLICE = """# Thin slicing

## Increments

### Increment 1: Walking Skeleton

**Stories in this increment:**

- *Add Book To Cart*
- *Change Quantity*
- *Pay For Cart*

### Increment 2: Quantities

**Stories in this increment:**

- *Empty Cart*
"""
NOTE = "Ask Dana before changing this"
# How far down a person moved the second lane.
MOVED_DOWN = 400


def _named(path: str) -> dict:
    return {"file": MAP, "read_path": path}


def _on_both(lanes: list) -> dict:
    """lanes as the draw.io drawing and as the whiteboard show them."""
    return {"drawio": lanes, "whiteboard": lanes}


class DrawnSlice:
    """The thin slice of a Bookshop in draw.io and on a whiteboard, read by where each lane and card stands."""

    def __init__(self, shop: Shop) -> None:
        self._shop = shop
        self._drawing, self._board = (shop.root / SLICE).with_suffix(".drawio"), (shop.root / SLICE).with_suffix(".whiteboard")
        stories = Stories(fidelity="story_map")
        stories.work_in(Sessions(shop.root).named("shop").practices["stories"])
        files = [str(shop.root / SLICE), str(shop.root / MAP)]
        self._drawing.write_text(self._laid_out_drawing(stories.fidelities.current.render_files("drawio", files, "markdown").content), encoding="utf-8")
        self._board.write_text(self._laid_out_board(stories.fidelities.current.render_files("claude_artifact", files, "markdown").content), encoding="utf-8")

    def _laid_out_drawing(self, drawn: str) -> str:
        document = ET.fromstring(drawn)
        for cell in document.iter("mxCell"):
            if cell.get("id", "").startswith("inc-lane/quantities"):
                place = cell.find("mxGeometry")
                place.set("y", str(float(place.get("y")) + MOVED_DOWN))
        ET.SubElement(ET.SubElement(next(document.iter("root")), "mxCell", id="person-note", value=NOTE, vertex="1", parent="1"), "mxGeometry", {"x": "2000", "y": "20", "width": "200", "height": "40", "as": "geometry"})
        return ET.tostring(document, encoding="unicode")

    def _laid_out_board(self, drawn: str) -> str:
        second = max(lane.box.y for lane in Whiteboard.from_text(drawn).sections)
        board = json.loads(drawn)
        for element in board["elements"].values():
            element["y"] += MOVED_DOWN if element["y"] >= second else 0
        board["elements"]["person-note"] = {"type": "text", "text": NOTE, "x": 4000, "y": 20, "w": 200, "h": 40}
        board["order"].append("person-note")
        return json.dumps(board)

    @property
    def boxes(self) -> dict:
        """The box of each lane, by its name, and of each card, by its story's, in each format."""
        found = {}
        for format, (lanes, labels, cards) in self._drawn().items():
            found[format] = {words: box for words, box in cards} | {words: next(lane for lane in lanes if _inside(box, lane)) for words, box in labels}
        return found

    @property
    def lanes(self) -> dict:
        """Each lane by its name with the stories of its cards, left to right, top lane first, in each format."""
        return {format: [(words, [card for card, at in sorted(cards, key=lambda card: card[1].x) if _inside(at, lane)]) for lane in sorted(lanes, key=lambda box: box.y) for words, box in labels if _inside(box, lane)] for format, (lanes, labels, cards) in self._drawn().items()}

    @property
    def notes(self) -> dict:
        return {"drawio": NOTE in self._drawing.read_text(encoding="utf-8"), "whiteboard": NOTE in self._board.read_text(encoding="utf-8")}

    def read_stories(self, increment: str) -> list[str]:
        """The stories the draw.io drawing, read as a thin slice, has increment deliver, in order."""
        story_map = DrawIOStoryMap().copy_of(MarkdownStoryMap().parse(self._shop.text(MAP))).load_thin_slice(self._drawing.read_text(encoding="utf-8"))
        return [story.name for each in story_map.increments if each.name == increment for story in each.stories]

    def _drawn(self) -> dict:
        """The boxes of the lanes, and each lane's name and each card's story with its box, in each format."""
        cells = [(cell.id, cell.label.strip(), cell.box) for cell in DrawioFile.from_text(self._drawing.read_text(encoding="utf-8")).whole.cells if cell.id.startswith("inc-lane/")]
        board = Whiteboard.from_text(self._board.read_text(encoding="utf-8"))
        return {
            "drawio": ([box for name, _, box in cells if name.endswith("/bg")], [(words, box) for name, words, box in cells if name.count("/") == 1], [(words, box) for name, words, box in cells if name.count("/") == 2 and words]),
            "whiteboard": ([lane.box for lane in board.sections], [(shape.text, shape.box) for shape in board.shapes if shape.role == "increment"], [(shape.text.splitlines()[-1], shape.box) for shape in board.shapes if shape.role == "story"]),
        }


SMALL_MAP = """# (E) Sell Books
## (E) Fill Cart
### (S) Customer --> Add Book
### (S) Customer --> Change Quantity
## (E) Check Out
### (S) Customer --> Pay For Cart
"""
# The lanes and cards of SMALL_MAP's two increments by the ids and places the version of 0d4b1aadb drew them at, the last
# before a lane card was keyed by its increment, then moved by a person: the second lane with its cards, and one card in
# each lane.
DRAWN_EARLIER = {
    DrawIOStoryMap: {
        "inc-lane/walking-skeleton/bg": (-140, 265), "inc-lane/walking-skeleton": (-140, 265),
        "inc-lane/walking-skeleton/add-book": (26, 275 + 7), "inc-lane/walking-skeleton/pay-for-cart": (144, 275),
        "inc-lane/quantities/bg": (-140, 340 + 90), "inc-lane/quantities": (-140, 340 + 90),
        "inc-lane/quantities/change-quantity": (26, 350 + 90), "inc-lane/quantities/add-book": (82, 350 + 90 + 7),
    },
    WhiteboardStoryMap: {
        "lane.86fff44e92": (20, 279), "increment.86fff44e92": (44, 303), "story.user.564efd7fdb": (256, 303 + 7), "story.user.731a0418a4": (620, 303),
        "lane.054923adcc": (20, 503 + 90), "increment.054923adcc": (44, 527 + 90), "story.user.56ff56399c": (256, 527 + 90), "story.user.d244dec174": (432, 527 + 90 + 7),
    },
}


def _drawn_slice(adapter: type, previous: str = "") -> str:
    """SMALL_MAP's thin slice drawn by adapter over previous, one story delivered in both of its increments."""
    story_map = adapter().copy_of(MarkdownStoryMap().parse(SMALL_MAP))
    add_book, change_quantity, pay = story_map.descendants.stories()
    story_map.increments.append(DiagramIncrement("Walking Skeleton", 1, [add_book, pay]))
    story_map.increments.append(DiagramIncrement("Quantities", 2, [change_quantity, add_book]))
    return story_map.render_thin_slice(Written(previous=previous))


def _placed(drawn: str, places: dict) -> str:
    """drawn, a draw.io drawing or a board, each cell places names moved where it says."""
    if drawn.startswith("{"):
        board = json.loads(drawn)
        for name, (x, y) in places.items():
            board["elements"][name].update(x=x, y=y)
        return json.dumps(board)
    document = ET.fromstring(drawn)
    boxes = {cell.get("id"): cell.find("mxGeometry") for cell in document.iter("mxCell")}
    for name, (x, y) in places.items():
        boxes[name].attrib.update(x=str(x), y=str(y))
    return ET.tostring(document, encoding="unicode")


def _places(drawn: str) -> dict:
    """Where each lane, its label and its cards stand in drawn, by id."""
    if drawn.startswith("{"):
        return {name: (each["x"], each["y"]) for name, each in json.loads(drawn)["elements"].items() if name.split(".")[0] in ("lane", "increment", "story")}
    return {cell.id: (cell.box.x, cell.box.y) for cell in DrawioFile.from_text(drawn).whole.cells if cell.id.startswith("inc-lane/")}


def _inside(box, lane) -> bool:
    return lane.y <= box.y and box.y + box.h <= lane.y + lane.h


with description("the drawings of a thin slice, its increments edited through their node tools") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        shop = Shop({**FILES, SLICE: THIN_SLICE})
        drawn = DrawnSlice(shop)
        self.took, self.lanes, self.boxes = {}, {}, {}

        def edit(step: str, tool: str, path: str, **arguments) -> None:
            started = time.perf_counter()
            shop.call(tool, file=MAP, read_path=path, **arguments)
            self.took[step] = time.perf_counter() - started
            self.lanes[step], self.boxes[step] = drawn.lanes, drawn.boxes

        self.boxes["laid out"] = drawn.boxes
        edit("moved", "increment.move_story", FIRST, story=_named(OTHER_STORY), before=STORY)
        edit("taken out", "increment.remove_story", FIRST, story=_named(STORY))
        edit("in place", "increment.change_story", SECOND, story=_named(BARE_STORY), other=_named(STORY))
        edit("given", "increment.add_story", FIRST, story=_named(STORY))
        edit("paid for first", "increment.move_story", FIRST, story=_named(PAYING), before=OTHER_STORY)
        self.read = drawn.read_stories("Walking Skeleton")
        edit("second renamed", "increment.rename", SECOND, name="Amounts")
        edit("first renamed", "increment.rename", FIRST, name="First Release")
        edit("increment moved", "increment.move_before", "increments/amounts", other=_named("increments/first-release"))
        edit("removed", "increment.remove", "increments/amounts")
        self.notes = drawn.notes

    with after.all:
        self.made.remove()

    with it("should draw an increment's stories in the order one was moved to"):
        expect(self.lanes["moved"]).to(equal(_on_both([("Walking Skeleton", ["Change Quantity", "Add Book To Cart", "Pay For Cart"]), ("Quantities", ["Empty Cart"])])))

    with it("should take the card of a story taken out of its increment off the lane"):
        expect(self.lanes["taken out"]).to(equal(_on_both([("Walking Skeleton", ["Change Quantity", "Pay For Cart"]), ("Quantities", ["Empty Cart"])])))

    with it("should draw a story delivered in place of another alone in the lane"):
        expect(self.lanes["in place"]).to(equal(_on_both([("Walking Skeleton", ["Change Quantity", "Pay For Cart"]), ("Quantities", ["Add Book To Cart"])])))

    with it("should draw a story given to another increment only in the lane it went to"):
        expect(self.lanes["given"]).to(equal(_on_both([("Walking Skeleton", ["Change Quantity", "Add Book To Cart", "Pay For Cart"]), ("Quantities", [])])))

    with it("should rename the lane of an increment that gave its only story away, where a person put it"):
        expect({format: (boxes["Amounts"].y, "Quantities" in boxes) for format, boxes in self.boxes["second renamed"].items()}).to(equal({format: (boxes["Quantities"].y, False) for format, boxes in self.boxes["laid out"].items()}))

    with it("should keep each card of a renamed increment where it stood"):
        cards = ("Change Quantity", "Add Book To Cart", "Pay For Cart")
        stood, stands = ({format: [boxes[card] for card in cards] for format, boxes in self.boxes[at].items()} for at in ("second renamed", "first renamed"))
        expect((stands, self.lanes["first renamed"]["drawio"][0][0], self.lanes["first renamed"]["whiteboard"][0][0])).to(equal((stood, "First Release", "First Release")))

    with it("should draw the lane of an increment moved before another above the other's"):
        expect({format: [name for name, _ in lanes] for format, lanes in self.lanes["increment moved"].items()}).to(equal(_on_both(["Amounts", "First Release"])))

    with it("should take the lane of a removed increment off and keep a person's note"):
        expect((self.lanes["removed"], self.notes)).to(equal((_on_both([("First Release", ["Change Quantity", "Add Book To Cart", "Pay For Cart"])]), {"drawio": True, "whiteboard": True})))

    with it("should make each edit within its 5 s target"):
        expect({name: round(seconds, 2) for name, seconds in self.took.items() if seconds > EDIT_TARGET_SECONDS}).to(be_empty)

    with it("should list an increment's stories in its order, across its columns, when the draw.io drawing is read"):
        expect(self.read).to(equal(["Pay For Cart", "Change Quantity", "Add Book To Cart"]))


with description("the drawings of a thin slice written before a lane card was keyed by its increment, two of its cards moved by a person"):
    with it("should keep every lane and card where it stood when it is drawn again"):
        expect({adapter: _places(_drawn_slice(adapter, _placed(_drawn_slice(adapter), places))) for adapter, places in DRAWN_EARLIER.items()}).to(equal(DRAWN_EARLIER))
