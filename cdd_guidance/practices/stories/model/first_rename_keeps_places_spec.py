"""A story map and its thin slice, each drawn in draw.io and on a whiteboard and laid out by a person, as the first edit
after a server starts renames a part of them: the graph does not know then what it last drew, so each is drawn whole."""

import json
import xml.etree.ElementTree as ET

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, FIRST, MAP, SLICE, STORY, Shop
from cdd_guidance.practices.stories.stories import Stories
from harness.drawio import DrawioFile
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
FORMATS = {"drawio": ".drawio", "claude_artifact": ".whiteboard"}
# The cards a person moved, in every drawing, and how far down: inside the lane a thin slice's card stands in.
MOVED = ("Add Book To Cart", "Change Quantity")
MOVED_DOWN = 9


class LaidOutShop:
    """The Bookshop with its story map and thin slice (files) drawn in both formats, two cards of each moved by hand,
    and nothing read or drawn by its server yet."""

    def __init__(self, *files: str) -> None:
        self._shop = Shop({**FILES, SLICE: THIN_SLICE})
        for file in files:
            for format in FORMATS:
                self._drawing(file, format).write_text(self._moved(format, self._laid_out(file, format)), encoding="utf-8")
        self.laid = {file: self.places(file) for file in files}

    def rename(self, tool: str, path: str, name: str) -> None:
        self._shop.call(tool, file=MAP, read_path=path, name=name)

    def places(self, file: str, **names: str) -> dict:
        """Where every cell with words stands in each drawing of file, a renamed node's words read as names says it was
        called before: each new name, its spaces written as underscores, with the old one."""
        return {format: self._places_in(format, self._drawing(file, format).read_text(encoding="utf-8"), names) for format in FORMATS}

    def layout(self, file: str) -> dict:
        """Where the layout puts every cell with words of file as it is now, drawn over no drawing."""
        return {format: self._places_in(format, self._laid_out(file, format), {}) for format in FORMATS}

    def _drawing(self, file: str, format: str):
        return (self._shop.root / file).with_suffix(FORMATS[format])

    def _laid_out(self, file: str, format: str) -> str:
        stories = Stories(fidelity="story_map")
        stories.work_in(Sessions(self._shop.root).named("shop").practices["stories"])
        return stories.fidelities.current.render_files(format, [str(self._shop.root / each) for each in dict.fromkeys((file, MAP))], "markdown").content

    def _moved(self, format: str, drawn: str) -> str:
        if format == "drawio":
            document = ET.fromstring(drawn)
            for cell in document.iter("mxCell"):
                if cell.get("value", "").endswith(MOVED):
                    place = cell.find("mxGeometry")
                    place.set("y", str(float(place.get("y")) + MOVED_DOWN))
            return ET.tostring(document, encoding="unicode")
        board = json.loads(drawn)
        for element in board["elements"].values():
            element["y"] += MOVED_DOWN if element.get("text", "").endswith(MOVED) else 0
        return json.dumps(board)

    def _places_in(self, format: str, text: str, names: dict) -> list:
        if format == "drawio":
            worded = [(cell.label, cell.box) for cell in DrawioFile.from_text(text).whole.cells if cell.label.strip()]
        else:
            worded = [(shape.text.splitlines()[-1], shape.box) for shape in Whiteboard.from_text(text).shapes if shape.text.strip()]
        was = {new.replace("_", " "): old for new, old in names.items()}
        return sorted((was.get(words.strip(), words.strip()), box.x, box.y) for words, box in worded)


def _unmoved(places: dict, moved: tuple) -> dict:
    """The places of every cell but the cards named moved, in each format."""
    return {format: [place for place in held if place[0] not in moved] for format, held in places.items()}


with description("the drawings of a story map and its thin slice that a person laid out, a rename their first edit since the server started"):
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("of a story"):
        with before.all:
            self.shop = LaidOutShop(MAP, SLICE)
            self.shop.rename("story.rename", STORY, "Put Book In Cart")
            self.once = {file: self.shop.places(file, Put_Book_In_Cart="Add Book To Cart") for file in (MAP, SLICE)}
            self.layout = {file: self.shop.layout(file) for file in (MAP, SLICE)}
            self.named = {file: self.shop.places(file) for file in (MAP, SLICE)}
            self.shop.rename("story.rename", "sell-books/fill-cart/put-book-in-cart", "Take Book")
            self.twice = {file: self.shop.places(file, Take_Book="Add Book To Cart") for file in (MAP, SLICE)}

        with it("should keep every card where it stood, the renamed one too, in all four drawings"):
            expect(self.once).to(equal(self.shop.laid))

        with it("should leave each card nobody moved where the layout puts it"):
            moved = (*MOVED, "Put Book In Cart")
            unmoved = {file: _unmoved(self.named[file], moved) for file in self.named}
            expect(unmoved).to(equal({file: _unmoved(self.layout[file], moved) for file in self.layout}))

        with it("should keep every card where it stood through a second rename right after it"):
            expect(self.twice).to(equal(self.shop.laid))

    with context("of an epic"):
        with before.all:
            self.shop = LaidOutShop(MAP, SLICE)
            self.shop.rename("epic.rename", "sell-books/fill-cart", "Load Cart")

        with it("should keep every card and bar where it stood in all four drawings"):
            expect({file: self.shop.places(file, Load_Cart="Fill Cart") for file in (MAP, SLICE)}).to(equal(self.shop.laid))

    with context("of an increment"):
        with before.all:
            self.shop = LaidOutShop(MAP, SLICE)
            self.shop.rename("increment.rename", FIRST, "First Release")

        with it("should keep every lane and card where it stood in both drawings of the thin slice"):
            expect(self.shop.places(SLICE, First_Release="Walking Skeleton")).to(equal(self.shop.laid[SLICE]))

    with context("of a story, with no drawing of the story map there yet"):
        with before.all:
            self.shop = LaidOutShop(SLICE)
            self.shop.rename("story.rename", STORY, "Put Book In Cart")
            self.layout = self.shop.layout(MAP)

        with it("should lay out the story map in both drawings"):
            expect(self.shop.places(MAP)).to(equal(self.layout))

        with it("should keep every card of the thin slice where it stood"):
            expect(self.shop.places(SLICE, Put_Book_In_Cart="Add Book To Cart")).to(equal(self.shop.laid[SLICE]))
