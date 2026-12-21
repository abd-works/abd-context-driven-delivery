"""Mamba spec: a thin slice rendered to a drawing draws the story map's increments."""

import json
import xml.etree.ElementTree as ET
from pathlib import Path

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.actions.render.rendered_file import RenderedFile
from cdd_guidance.actions.render.stamped_files import StampedFiles
from cdd_guidance.practices.stories.model.drawio.nodes import DrawIOStoryMap
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.model.whiteboard.nodes import WhiteboardStoryMap
from cdd_guidance.practices.stories.stories import Stories
from harness.drawio import DrawioFile
from harness.guidance.practice_formats import Rendered
from harness.markdown.format import Format
from space.session import Sessions
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_STORY_MAP = """# Story Map — Bookshop

# (E) Fill Cart
## (E) Add Books
### (S) Customer --> Add Book To Cart
### (S) Customer --> Change Cart Line Quantity
# (E) Check Out
## (E) Place Order
### (S) Customer --> Submit Order
"""

_THIN_SLICE = """# Thin slicing

## Product / context

The Bookshop sells Books from a Cart.

## Increments

### Increment 1: Walking skeleton

**Outcome:** a Customer orders one Book.

**Stories in this increment:**

- *Add Book To Cart*
- *Submit Order*

### Increment 2: Quantities

**Stories in this increment:**

- *Change Cart Line Quantity*
"""


_NOTED_THIN_SLICE = _THIN_SLICE.replace("- *Submit Order*", "- *Submit Order* (partly built: one book per order,\n  never more)")

# The story map with a sub-epic added between two the thin slice drawing already holds.
_STORY_MAP_WITH_DISCOUNTS = _STORY_MAP.replace(
    "# (E) Check Out", "## (E) Apply Discounts\n### (S) Customer --> Apply Discount Code\n# (E) Check Out"
)

# The sub-epic each story of the bookshop map sits under.
_SUB_EPIC_OF = {
    "Add Book To Cart": "Add Books",
    "Change Cart Line Quantity": "Add Books",
    "Submit Order": "Place Order",
    "Apply Discount Code": "Apply Discounts",
}


def _boxes(drawn: str) -> dict:
    """Each vertex of a drawing by its id: its words and its box."""
    return {cell.id: (cell.label, cell.box) for cell in DrawioFile.from_text(drawn).whole.cells if cell.is_vertex and cell.box}


def _cards(drawn: str) -> list:
    """Each story card a thin slice drawing holds: its words and its box."""
    return [(label, box) for name, (label, box) in _boxes(drawn).items() if name.startswith("inc-lane/") and name.count("/") == 2 and not name.endswith("/bg")]


def _bar_of(drawn: str, sub_epic: str):
    return next(box for label, box in _boxes(drawn).values() if label == sub_epic)


def _cards_outside_their_bars(drawn: str) -> list:
    """Each card whose box does not sit within the width of its sub-epic's bar."""
    outside = []
    for label, box in _cards(drawn):
        bar = _bar_of(drawn, _SUB_EPIC_OF[label])
        if not bar.x <= box.x <= box.x + box.w <= bar.x + bar.w:
            outside.append(label)
    return outside


def _overlapping_bars(drawn: str) -> list:
    """Each pair of sub-epic bars that share any width."""
    bars = sorted((box.x, box.x + box.w, label) for label, box in _boxes(drawn).values() if label in set(_SUB_EPIC_OF.values()))
    return [(left[2], right[2]) for left, right in zip(bars, bars[1:]) if left[1] > right[0]]


def _overlapping_cards(drawn: str) -> list:
    cards = _cards(drawn)
    return [(a, b) for index, (a, one) in enumerate(cards) for b, other in cards[index + 1:]
            if one.x < other.x + other.w and other.x < one.x + one.w and one.y < other.y + other.h and other.y < one.y + one.h]


def _laid_out_by_a_person(drawn: str) -> str:
    """drawn with the Quantities lane made twice as tall and its card moved down to the lane's second row, as a person
    stacks the cards of a lane by hand."""
    page = ET.fromstring(drawn)
    geometry = {cell.get("id"): cell.find("mxGeometry") for cell in page.iter("mxCell")}
    lane = geometry["inc-lane/quantities/bg"]
    lane.set("height", str(float(lane.get("height")) * 2))
    card = geometry["inc-lane/quantities/change-cart-line-quantity"]
    card.set("y", str(float(card.get("y")) + float(lane.get("height")) / 2))
    return ET.tostring(page, encoding="unicode")


_MOVED_CARD = "Change Cart Line Quantity"
_FROM_THE_LANE_TOP = 150


def _on_the_board(board: str) -> dict:
    """Each element of a board that says something, by the last line of its words: where it stands and how wide it is."""
    return {element["text"].splitlines()[-1]: (element["x"], element["y"], element["w"]) for element in json.loads(board)["elements"].values() if element.get("text")}


def _with_its_bars_crowded(board: str) -> str:
    """board as an earlier render left it: the second epic, its sub-epic and its card drawn partly over the first's. A
    person made the last lane taller and moved its card down in it."""
    document = json.loads(board)
    elements = document["elements"].values()
    for element in elements:
        if (element.get("text") or "").splitlines()[-1:] in (["Check Out"], ["Place Order"], ["Submit Order"]):
            element["x"] -= 120
        if _MOVED_CARD in (element.get("text") or ""):
            element["y"] += _FROM_THE_LANE_TOP
    max((element for element in elements if element["type"] == "container"), key=lambda lane: lane["y"])["h"] += _FROM_THE_LANE_TOP
    return json.dumps(document)


# How far a person moved one card in its lane, and how much wider they made another.
_A_LITTLE, _WIDER = (10, 6), 40
_WIDENED_CARD = "Submit Order"


def _drawn_on(drawn: str) -> dict:
    """Where each cell of a drawing, or element of a board, that says something stands and how wide it is, by its last
    line of words."""
    if drawn.lstrip().startswith("{"):
        return _on_the_board(drawn)
    return {label: (box.x, box.y, box.w) for label, box in _boxes(drawn).values() if label}


def _with_cards_nudged(drawn: str) -> str:
    """drawn once a person moved one card a little, inside its lane, and made another wider."""
    moves = {_MOVED_CARD: (*_A_LITTLE, 0), _WIDENED_CARD: (0, 0, _WIDER)}
    if drawn.lstrip().startswith("{"):
        board = json.loads(drawn)
        for element in board["elements"].values():
            for side, by in zip("xyw", moves.get((element.get("text") or "").split("\n")[-1], ())):
                element[side] += by
        return json.dumps(board)
    page = ET.fromstring(drawn)
    for cell in page.iter("mxCell"):
        for side, by in zip(("x", "y", "width"), moves.get(cell.get("value") or "", ())):
            geometry = cell.find("mxGeometry")
            geometry.set(side, str(float(geometry.get(side)) + by))
    return ET.tostring(page, encoding="unicode")


def _lanes(read) -> list:
    return [(increment.name, [story.name for story in increment.stories]) for increment in read.increments]


def _written(spec) -> None:
    """A project of its own for spec's context, holding the story map and the thin slice beside it, and the story map
    fidelity working in a session of it: a render draws the thin slice the knowledge graph of that session holds."""
    project = Path(SPEC_FOLDERS.made())
    spec.context = project / ".context"
    spec.context.mkdir()
    (spec.context / "story-map.md").write_text(_STORY_MAP, encoding="utf-8")
    (spec.context / "thin-slice.md").write_text(_THIN_SLICE, encoding="utf-8")
    spec.story_map = MarkdownStoryMap().parse(_STORY_MAP)
    stories = Stories(fidelity="story_map")
    stories.work_in(Sessions(project).named("main").practices["stories"])
    spec.fidelity = stories.fidelities.current


# Each context writes its project and renders once; the examples only read what was drawn.
with description("a thin slice written in thin-slice.md beside its story map") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("that is rendered to drawio"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            _written(self)
            self.drawn = self.fidelity.render_files("drawio", [str(self.context / "thin-slice.md")], "markdown").content

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should draw each increment as a lane of the stories it delivers"):
            read = DrawIOStoryMap().copy_of(self.story_map).load_thin_slice(self.drawn)
            expect(_lanes(read)).to(equal([("Walking skeleton", ["Add Book To Cart", "Submit Order"]), ("Quantities", ["Change Cart Line Quantity"])]))

        with it("should draw no heading of the thin slice as an epic"):
            expect([heading for heading in ("Product / context", "Increments") if f'value="{heading}"' in self.drawn]).to(be_empty)

    with context("that is rendered to drawio named first, with its story map named beside it"):
        with before.all:
            _written(self)
            named = [str(self.context / "thin-slice.md"), str(self.context / "story-map.md")]
            self.drawn = self.fidelity.render_files("drawio", named, "markdown").content

        with it("should draw each increment as a lane of the stories it delivers, as when the thin slice is named alone"):
            read = DrawIOStoryMap().copy_of(self.story_map).load_thin_slice(self.drawn)
            expect(_lanes(read)).to(equal([("Walking skeleton", ["Add Book To Cart", "Submit Order"]), ("Quantities", ["Change Cart Line Quantity"])]))

    with context("that is rendered to a whiteboard named first, with its story map named beside it"):
        with before.all:
            _written(self)
            named = [str(self.context / "thin-slice.md"), str(self.context / "story-map.md")]
            self.drawn = self.fidelity.render_files("claude_artifact", named, "markdown").content

        with it("should draw each increment as a lane of the stories it delivers"):
            read = WhiteboardStoryMap().copy_of(self.story_map).load_thin_slice(self.drawn)
            expect(_lanes(read)).to(equal([("Walking skeleton", ["Add Book To Cart", "Submit Order"]), ("Quantities", ["Change Cart Line Quantity"])]))

    with context("that is rendered to whiteboard"):
        with before.all:
            _written(self)
            self.board = self.fidelity.render_files("claude_artifact", [str(self.context / "thin-slice.md")], "markdown").content

        with it("should draw each increment as a lane of the stories it delivers"):
            read = WhiteboardStoryMap().copy_of(self.story_map).load_thin_slice(self.board)
            expect(_lanes(read)).to(equal([("Walking skeleton", ["Add Book To Cart", "Submit Order"]), ("Quantities", ["Change Cart Line Quantity"])]))

    with context("whose story map is rendered to drawio"):
        with before.all:
            _written(self)
            self.drawn = self.fidelity.render_files("drawio", [str(self.context / "story-map.md")], "markdown").content

        with it("should draw the story map, not the thin slice's lanes"):
            expect(self.drawn).not_to(contain("inc-lane/"))

    # Seen on main, 2026-11-23: a bullet that said more after its story's name dropped the story from the lane.
    with context("whose story bullet says more after the story's name, rendered to drawio"):
        with before.all:
            _written(self)
            (self.context / "thin-slice.md").write_text(_NOTED_THIN_SLICE, encoding="utf-8")
            self.drawn = self.fidelity.render_files("drawio", [str(self.context / "thin-slice.md")], "markdown").content

        with it("should draw the story in its increment's lane"):
            read = DrawIOStoryMap().copy_of(self.story_map).load_thin_slice(self.drawn)
            expect(_lanes(read)).to(equal([("Walking skeleton", ["Add Book To Cart", "Submit Order"]), ("Quantities", ["Change Cart Line Quantity"])]))

    # Seen on main, 2026-11-23: rendered onto the thin slice drawing a person laid out, the cards kept their places while
    # the sub-epic bars were drawn anew, so cards stood outside the bars that hold them.
    with context("that is rendered to drawio onto the thin slice drawing a person laid out"):
        with before.all:
            _written(self)
            first = self.fidelity.render_files("drawio", [str(self.context / "thin-slice.md")], "markdown").content
            self.drawing = self.context / "thin-slice.drawio"
            self.drawing.write_text(_laid_out_by_a_person(first), encoding="utf-8")
            self.laid_out = self.drawing.read_text(encoding="utf-8")
            (self.context / "thin-slice.md").write_text(_THIN_SLICE.replace("- *Change Cart Line Quantity*", "- *Change Cart Line Quantity*\n- *Add Book To Cart*"), encoding="utf-8")
            saved = RenderedFile(self.drawing, Format("drawio"), Format("markdown"))
            saved.save(self.fidelity.render_files("drawio", [str(self.context / "thin-slice.md")], "markdown", saved.previous))
            self.drawn = self.drawing.read_text(encoding="utf-8")

        with it("should keep the card the person moved where they put it"):
            card = "inc-lane/quantities/change-cart-line-quantity"
            expect(_boxes(self.drawn)[card][1]).to(equal(_boxes(self.laid_out)[card][1]))

        with it("should keep every card under the bar of the sub-epic that holds it"):
            expect(_cards_outside_their_bars(self.drawn)).to(be_empty)

        with it("should lay no card over another"):
            expect(_overlapping_cards(self.drawn)).to(be_empty)

    # Seen on main, 2026-11-23: a sub-epic the drawing did not hold was drawn over the bars to its right, since the save
    # put each of them back where the drawing had it.
    with context("whose story map gained a sub-epic between two the thin slice drawing a person laid out holds"):
        with before.all:
            _written(self)
            first = self.fidelity.render_files("drawio", [str(self.context / "thin-slice.md")], "markdown").content
            self.drawing = self.context / "thin-slice.drawio"
            self.drawing.write_text(_laid_out_by_a_person(first), encoding="utf-8")
            self.laid_out = self.drawing.read_text(encoding="utf-8")
            (self.context / "story-map.md").write_text(_STORY_MAP_WITH_DISCOUNTS, encoding="utf-8")
            (self.context / "thin-slice.md").write_text(_THIN_SLICE.replace("- *Change Cart Line Quantity*", "- *Change Cart Line Quantity*\n- *Apply Discount Code*"), encoding="utf-8")
            saved = RenderedFile(self.drawing, Format("drawio"), Format("markdown"))
            saved.save(self.fidelity.render_files("drawio", [str(self.context / "thin-slice.md")], "markdown", saved.previous))
            self.drawn = self.drawing.read_text(encoding="utf-8")

        with it("should draw the new sub-epic's bar over no other bar"):
            expect(_overlapping_bars(self.drawn)).to(be_empty)

        with it("should keep every card under the bar of the sub-epic that holds it"):
            expect(_cards_outside_their_bars(self.drawn)).to(be_empty)

        with it("should keep the card the person moved, left of the new sub-epic, where they put it"):
            card = "inc-lane/quantities/change-cart-line-quantity"
            expect(_boxes(self.drawn)[card][1]).to(equal(_boxes(self.laid_out)[card][1]))

        with it("should lay no card over another"):
            expect(_overlapping_cards(self.drawn)).to(be_empty)

    with context("that a worker process draws onto a board an earlier render left with its bars over one another, its stamp unsure"):
        with before.all:
            _written(self)
            thin_slice = [str(self.context / "thin-slice.md")]
            self.first = self.fidelity.render_files("claude_artifact", thin_slice, "markdown").content
            board = self.context / "thin-slice.whiteboard"
            board.write_text(_with_its_bars_crowded(self.first), encoding="utf-8")
            StampedFiles(self.fidelity).stamp([board])
            self.before = board.read_text(encoding="utf-8")
            saved = RenderedFile(board, Format("claude_artifact"), Format("markdown"))
            rendered = self.fidelity.render_files("claude_artifact", thin_slice, "markdown", saved.previous)
            saved.save(Rendered.from_data(json.loads(json.dumps(rendered.answer))))
            self.saved = board.read_text(encoding="utf-8")

        with it("should save the board with no bar over another"):
            bars = ("Fill Cart", "Add Books", "Check Out", "Place Order")
            drawn, first = _on_the_board(self.saved), _on_the_board(self.first)
            expect([drawn[bar] for bar in bars]).to(equal([first[bar] for bar in bars]))

        with it("should keep the card a person moved within its lane where they put it"):
            expect(_on_the_board(self.saved)[_MOVED_CARD]).to(equal(_on_the_board(self.before)[_MOVED_CARD]))

    with context("that a worker process draws onto a drawing and a board where a person moved one card a little in its lane and made another wider"):
        with before.all:
            _written(self)
            thin_slice = [str(self.context / "thin-slice.md")]
            self.nudged = []
            for format, name in (("drawio", "thin-slice.drawio"), ("claude_artifact", "thin-slice.whiteboard")):
                first, file = self.fidelity.render_files(format, thin_slice, "markdown").content, self.context / name
                file.write_text(_with_cards_nudged(first), encoding="utf-8")
                before, saved = _drawn_on(file.read_text(encoding="utf-8")), RenderedFile(file, Format(format), Format("markdown"))
                rendered = self.fidelity.render_files(format, thin_slice, "markdown", saved.previous)
                saved.save(Rendered.from_data(json.loads(json.dumps(rendered.answer))))
                self.nudged.append((_drawn_on(first), before, _drawn_on(file.read_text(encoding="utf-8"))))

        with it("should keep the card they moved where they put it"):
            expect([before[_MOVED_CARD] != first[_MOVED_CARD] for first, before, _ in self.nudged]).to(equal([True] * 2))
            expect([after[_MOVED_CARD] for *_, after in self.nudged]).to(equal([before[_MOVED_CARD] for _, before, _ in self.nudged]))

        with it("should keep the card they made wider as wide as they made it in the drawing"):
            expect([after[_WIDENED_CARD] for *_, after in self.nudged]).to(equal([before[_WIDENED_CARD] for _, before, _ in self.nudged]))

        with it("should move no bar and no lane"):
            moved = [{words for words in first if words not in (_MOVED_CARD, _WIDENED_CARD) and after[words] != first[words]} for first, _, after in self.nudged]
            expect(moved).to(equal([set()] * 2))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
