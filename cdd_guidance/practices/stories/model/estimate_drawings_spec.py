"""Each edit of an epic's estimate drawn in a story map's draw.io drawing and on its whiteboard, on one Bookshop whose
Return Books holds sub-epics: where the estimate is written, what it reads back as, and that no card covers another."""

import time

from expects import be_empty, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.drawio.nodes import DrawIOStoryMap
from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import BARE_STORY, DRAWIO, EDIT_TARGET_SECONDS, EPIC, FILES, MAP, MODEL, SLICE, WHITEBOARD, Shop
from cdd_guidance.practices.stories.model.whiteboard.nodes import WhiteboardStoryMap
from harness.drawio import DrawioFile
from harness.whiteboard import Whiteboard
from space.session.spec_support.spec_folders import SPEC_FOLDERS

WITH_SUB_EPICS = FILES[MAP].replace("## (E) Return Books\n", """## (E) Return Books

### (E) At The Till

#### (S) Clerk --> Refund Book

### (E) By Post

#### (S) Clerk --> Send Label

# (E) Run Shop

## (E) Count Stock

### (S) Clerk --> Count Books
""")
FILL_CART, CHECK_OUT, RETURN_BOOKS = f"{EPIC}/fill-cart", f"{EPIC}/check-out", f"{EPIC}/return-books"
ON_THE_EPIC, ON_FILL_CART, ON_RETURN_BOOKS = "* approx 9 more stories", "* approx 4 more stories", "* approx 3 more stories (wrong item, damaged)"


def _right(box) -> float:
    return box.x + box.w


class DrawnMap:
    """The story map of a Bookshop in draw.io and on a whiteboard, read by where each bar, card and estimate stands."""

    def __init__(self, shop: Shop) -> None:
        self._shop = shop

    @property
    def boxes(self) -> dict:
        """The box of each bar, story card and estimate, by its words, in each format; a card's actor left out."""
        cells = [(cell.label.strip(), cell.box) for cell in DrawioFile.from_text(self._shop.text(DRAWIO)).whole.cells if cell.is_vertex and cell.label and not cell.id.endswith("/actor")]
        shapes = [(shape.text.splitlines()[-1], shape.box) for shape in Whiteboard.from_text(self._shop.text(WHITEBOARD)).shapes]
        return {"drawio": dict(cells), "whiteboard": dict(shapes)}

    @property
    def estimates(self) -> dict:
        """Each epic and sub-epic, by name, with the estimate each drawing reads back as its own."""
        read = {"drawio": DrawIOStoryMap().parse(self._shop.text(DRAWIO)), "whiteboard": WhiteboardStoryMap().parse(self._shop.text(WHITEBOARD))}
        return {format: {epic.name: epic.estimate for epic in story_map.descendants.epics() if epic.estimate} for format, story_map in read.items()}

    @property
    def says(self) -> dict:
        """Every word of each drawing."""
        return {"drawio": self._shop.text(DRAWIO), "whiteboard": self._shop.text(WHITEBOARD)}


def _covered(boxes: dict) -> dict:
    """In each format, each card or estimate of the story line that stands over another."""
    line = {format: [(words, box) for words, box in found.items() if box.y >= max(found[name].y for name in ("Refund Book", "Count Books")) - 1] for format, found in boxes.items()}
    return {format: covered for format, found in line.items() if (covered := [(words, other) for at, (words, box) in enumerate(found) for other, its in found[at + 1:] if box.overlaps(its)])}


with description("the drawings of a story map, its epics' estimates edited through their node tools") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        shop = Shop({MAP: WITH_SUB_EPICS, SLICE: FILES[SLICE], MODEL: FILES[MODEL]})
        drawn = DrawnMap(shop)
        self.took, self.boxes, self.estimates = {}, {}, {}

        def edit(step: str, tool: str, path: str, **arguments) -> None:
            started = time.perf_counter()
            shop.call(tool, file=MAP, read_path=path, **arguments)
            self.took[step] = time.perf_counter() - started
            self.boxes[step], self.estimates[step] = drawn.boxes, drawn.estimates

        def edit_together(step: str, *edits: tuple) -> None:
            started = time.perf_counter()
            shop.batch(*edits)
            self.took[step] = time.perf_counter() - started
            self.estimates[step] = drawn.estimates

        edit("the epic's", "epic.edit_field", EPIC, field="estimate", text=ON_THE_EPIC.removeprefix("* "))
        edit("fill cart's", "epic.edit_field", FILL_CART, field="estimate", text=ON_FILL_CART.removeprefix("* "))
        edit("a story beside it", "epic.new_story", FILL_CART, name="Gift Wrap")
        edit("return books'", "epic.edit_field", RETURN_BOOKS, field="estimate", text=ON_RETURN_BOOKS.removeprefix("* "))
        edit("fill cart's taken out", "epic.edit_field", FILL_CART, field="estimate", text="")
        edit("a story after it", "epic.new_story", CHECK_OUT, name="Pay Later")
        edit_together("the epic renamed, its estimate taken out", ("epic.rename", EPIC, {"name": "Trade Books"}), ("epic.edit_field", "trade-books", {"field": "estimate", "text": ""}))
        bare, renamed = BARE_STORY.replace(EPIC, "trade-books"), "trade-books/fill-cart/clear-cart"
        edit_together("a story renamed, its actor taken off", ("story.rename", bare, {"name": "Clear Cart"}), ("story.change_actor", renamed, {"actor": ""}))
        self.read = DrawIOStoryMap().parse(shop.text(DRAWIO)), WhiteboardStoryMap().parse(shop.text(WHITEBOARD))
        self.says = drawn.says

    with after.all:
        self.made.remove()

    with it("should write an epic's estimate above its bar"):
        above = {format: boxes[ON_THE_EPIC].y < boxes["Sell Books"].y and boxes[ON_THE_EPIC].x == boxes["Sell Books"].x for format, boxes in self.boxes["the epic's"].items()}
        expect(above).to(equal({"drawio": True, "whiteboard": True}))

    with it("should write a sub-epic's estimate after its last story"):
        after_it = {format: (boxes[ON_FILL_CART].x > boxes["Empty Cart"].x, boxes[ON_FILL_CART].y == boxes["Empty Cart"].y, _right(boxes[ON_FILL_CART]) <= _right(boxes["Fill Cart"])) for format, boxes in self.boxes["fill cart's"].items()}
        expect(after_it).to(equal({"drawio": (True, True, True), "whiteboard": (True, True, True)}))

    with it("should write the estimate of a sub-epic that holds sub-epics after the last of them"):
        after_them = {format: (boxes[ON_RETURN_BOOKS].x >= _right(boxes["By Post"]), _right(boxes[ON_RETURN_BOOKS]) <= _right(boxes["Return Books"])) for format, boxes in self.boxes["return books'"].items()}
        expect(after_them).to(equal({"drawio": (True, True), "whiteboard": (True, True)}))

    with it("should read each estimate back as its own epic's"):
        own = {name: words.removeprefix("* ") for name, words in (("Sell Books", ON_THE_EPIC), ("Fill Cart", ON_FILL_CART), ("Return Books", ON_RETURN_BOOKS))}
        expect(self.estimates["return books'"]).to(equal({"drawio": own, "whiteboard": own}))

    with it("should draw no card over another as estimates and stories are added and taken out"):
        expect({step: covered for step, boxes in self.boxes.items() if (covered := _covered(boxes))}).to(be_empty)

    with it("should leave a sub-epic's estimate out once it is taken out"):
        expect({format: ("Fill Cart" in read, ON_FILL_CART in self.boxes["a story after it"][format]) for format, read in self.estimates["a story after it"].items()}).to(equal({"drawio": (False, False), "whiteboard": (False, False)}))

    with it("should leave an epic's estimate out when it is renamed and its estimate taken out in one batch"):
        left = {"Return Books": ON_RETURN_BOOKS.removeprefix("* ")}
        expect((self.estimates["the epic renamed, its estimate taken out"], [format for format, said in self.says.items() if "approx 9" in said])).to(equal(({"drawio": left, "whiteboard": left}, [])))

    with it("should leave a story's actor out when it is renamed and its actor taken off in one batch"):
        actors = [[(story.name, story.actor) for story in story_map.epics[0].epics[0].stories if story.name == "Clear Cart"] for story_map in self.read]
        expect(actors).to(equal([[("Clear Cart", "")], [("Clear Cart", "")]]))

    with it("should make each edit within 5 seconds"):
        expect({step: round(seconds, 2) for step, seconds in self.took.items() if seconds > EDIT_TARGET_SECONDS}).to(be_empty)
