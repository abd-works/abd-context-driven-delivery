"""Mamba spec: a render of a story map or thin slice over a drawing a person changed names what it did not keep."""

import copy
import functools
import json
from pathlib import Path

from expects import be_empty, contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.actions.render.render_result import DECIDE_EACH
from cdd_guidance.actions.render.rendered_file import RenderedFile
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.stories.stories_formats import ThinSlicedMap
from harness.installation.data_class import data_of
from harness.drawio import DrawioFile
from harness.graph.drawn_again import DrawnAgain
from harness.graph.drawn_mark import DrawnMark
from harness.graph.drawn_places import MAY_HAVE_BEEN_PUT_BACK, DrawnPlaces
from harness.graph.render_stamps import RenderStamps
from harness.guidance.cells_placed import CellsPlaced, PlacedCell
from harness.guidance.practice_formats import Rendered, RenderRequest
from harness.markdown.format import Format
from harness.whiteboard import Box
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_STORY_MAP = """# (E) Sell Books
## (E) Fill Cart
### (S) Customer --> Add Book
### (S) Customer --> Change Quantity
### (S) Customer --> Empty Cart
## (E) Check Out
### (S) Customer --> Pay For Cart
### (S) Customer --> Print Receipt
## (E) Return Books
### (S) Clerk --> Refund Book
### (S) Clerk --> Restock Book
"""
_NEW_SUB_EPIC = _STORY_MAP.replace("## (E) Check Out\n", "## (E) Wrap Gifts\n### (S) Clerk --> Wrap Gift\n## (E) Check Out\n")
_CHECK_OUT = "## (E) Check Out\n### (S) Customer --> Pay For Cart\n### (S) Customer --> Print Receipt\n"
_CHECK_OUT_FIRST = _STORY_MAP.replace(_CHECK_OUT, "").replace("## (E) Fill Cart\n", f"{_CHECK_OUT}## (E) Fill Cart\n")
_INCREMENTS = {"Walking Skeleton": ["Add Book", "Pay For Cart", "Print Receipt"], "Quantities": ["Change Quantity", "Empty Cart", "Refund Book", "Restock Book"]}
_FORMATS = ("drawio", "claude_artifact")
_MOVED_IN_THE_MAP = "a story is moved to another sub-epic in the story map itself"


def _drawn_at(across: float) -> str:
    """A drawing of one bar, and the card under it this far across."""
    drawing = DrawioFile()
    page = drawing.add_page("Story Map", "story-map")
    page.add("fill-cart", "Fill Cart", "", Box(20, 300, 110, 60))
    page.add("add-book", "Add Book", "", Box(across, 461, 50, 50))
    return drawing.save()


class _Drawing:
    """The bookshop's story map, or its thin slice, drawn in one format through the formats of Stories."""

    _formats = Stories("story_map").formats

    def __init__(self, format: str, is_slice: bool, text: str = "", places: "DrawnPlaces | None" = None, told: tuple = ()) -> None:
        self._format = format
        self._is_slice = is_slice
        self.text = text
        # Where CDD last drew each cell, which each drawing made from this one is told apart from by a copy of its own.
        self._places = places or DrawnPlaces()
        self.told = told

    @property
    def _file(self) -> Path:
        return Path("story-map").with_suffix(Format(self._format).extension)

    def drawn_again(self, markdown: str = _STORY_MAP) -> "_Drawing":
        """The map markdown writes rendered over this drawing, and its places kept as a save keeps them."""
        model = MarkdownStoryMap().parse(markdown)
        for name, stories in _INCREMENTS.items() if self._is_slice else ():
            model.increments.append(model.increment_class(name, len(model.increments) + 1, model.descendants.stories_named(stories)))
        request = RenderRequest(Format(self._format), model, drawn=ThinSlicedMap(model) if self._is_slice else model, previous=self.text)
        rendered = self._formats.render(request)
        text, places = str(rendered.content), copy.deepcopy(self._places)
        return _Drawing(self._format, self._is_slice, text, places, places.redrawn(self._file, self.text, text, rendered.placed))

    def with_no_record(self) -> "_Drawing":
        """This drawing as a session that never drew it finds it, as in a new clone."""
        return _Drawing(self._format, self._is_slice, self.text)

    def brought_over(self, held: "_Drawing") -> "_Drawing":
        """This drawing, a tool's draw on another checkout, once git brought it over held, whose record stays here."""
        return _Drawing(self._format, self._is_slice, DrawnMark(self.text).marked, held._places)

    def changed(self, words: str, right: float = 0, down: float = 0, wider: float = 0) -> "_Drawing":
        """This drawing once the person moved the first card or bar that says words, or made it wider."""
        by = {"x": right, "y": down, "width": wider}
        if self._format == "drawio":
            drawing = DrawioFile.from_text(self.text)
            place = next(cell for cell in drawing.whole.cells if cell.label.strip() == words).element.find("mxGeometry")
            place.attrib.update({side: str(float(place.get(side)) + more) for side, more in by.items()})
            return _Drawing(self._format, self._is_slice, drawing.save(), self._places)
        board = json.loads(self.text)
        element = next(element for element in board["elements"].values() if (element.get("text") or "").endswith(words))
        element.update(x=element["x"] + right, y=element["y"] + down, w=element["w"] + wider)
        return _Drawing(self._format, self._is_slice, json.dumps(board), self._places)

    @property
    def put_back(self) -> list:
        """The words of each card or bar the render says it put back."""
        return [place.split("'")[1] if place.startswith("'") else place for place in self.told]


with description("a story map or thin slice rendered over a drawing a person changed by hand") as self:
    with before.all:
        self.maps = [_Drawing(format, False).drawn_again() for format in _FORMATS]
        self.slices = [_Drawing(format, True).drawn_again() for format in _FORMATS]

    with context("with a story's card dragged under another sub-epic"):
        with before.all:
            self.again = [drawn.changed("Add Book", right=right, down=20).drawn_again() for drawn, right in zip([*self.maps, *self.slices], (280, 1056, 280, 500))]

        with it("should name that card alone as put back"):
            expect([again.put_back for again in self.again]).to(equal([["Add Book"]] * 4))

        with it("should say a story is moved in the story map itself"):
            expect([_MOVED_IN_THE_MAP in again.told[0] for again in self.again]).to(equal([True] * 4))

    with context("with a story's card dragged past its neighbours in its own sub-epic, where the drawing is read left to right"):
        with it("should name it with the place it had and the place it has now"):
            held = self.maps[0].changed("Add Book", right=125)
            again = held.drawn_again()
            expect((again.put_back, again.told[0])).to(equal((["Add Book"], "'Add Book' (sell-books/fill-cart/add-book) stood at (150, 345), and is drawn at (25, 345).")))

    with context("with a bar made wider, over the cards of the sub-epic beside it"):
        with before.all:
            self.over = [drawn.changed("Fill Cart", wider=300).drawn_again() for drawn in self.maps]

        with it("should name the bar with the size it had"):
            expect([(again.put_back, width in again.told[0]) for again, width in zip(self.over, ("470 wide and 60 high, and is", "820 wide and 60 high, and is"))]).to(equal([(["Fill Cart"], True)] * 2))

        with it("should draw no card over another"):
            cards = [Box(*(element[side] for side in "xywh")) for name, element in json.loads(self.over[1].text)["elements"].items() if name.startswith("story.")]
            expect([one for at, one in enumerate(cards) for other in cards[at + 1:] if one.overlaps(other)]).to(be_empty)

    with context("with a thin slice card moved out of its lane, or a header out of its row"):
        with it("should name it, and none of the cards that shifted"):
            changed = [drawn.changed(words, **by).drawn_again().put_back for drawn in self.slices for words, by in (("Print Receipt", {"down": 600}), ("Check Out", {"right": 30, "down": -60}), ("Sell Books", {"right": 30, "down": -60}))]
            expect(changed).to(equal([["Print Receipt"], ["Check Out"], ["Sell Books"]] * 2))

    with context("with a card moved where the render keeps it"):
        with it("should name nothing"):
            kept = [drawn.changed("Print Receipt", right=4, down=6).drawn_again().put_back for drawn in [*self.maps, *self.slices]]
            expect(kept).to(equal([[]] * 4))

    with context("with a card moved where the render keeps it, and a sub-epic added that moves what is right of it"):
        with it("should name nothing"):
            shifted = [drawn.changed("Print Receipt", right=4, down=6).drawn_again(_NEW_SUB_EPIC).put_back for drawn in [*self.maps, *self.slices]]
            expect(shifted).to(equal([[]] * 4))

    with context("with nothing changed by hand, and a sub-epic added"):
        with it("should name nothing"):
            expect([drawn.drawn_again(_NEW_SUB_EPIC).put_back for drawn in [*self.maps, *self.slices]]).to(equal([[]] * 4))

    with context("with every card of a sub-epic dragged together out of its column"):
        with it("should name each card, and not their bar"):
            dragged = [drawn.changed("Pay For Cart", right=right).changed("Print Receipt", right=right).drawn_again().put_back for drawn, right in zip([*self.maps, *self.slices], (120, 360, 120, 360))]
            expect(dragged).to(equal([["Pay For Cart", "Print Receipt"]] * 4))

        with it("should say of one its bar caught up with that it is drawn at its own place under it"):
            again = self.maps[0].changed("Print Receipt", right=60).drawn_again(_NEW_SUB_EPIC)
            expect((again.put_back, again.told[0].endswith("it is drawn at its own place under it."))).to(equal((["Print Receipt"], True)))

    with context("with two sub-epics swapped in the story map, and nothing changed by hand"):
        with it("should name nothing"):
            expect([drawn.drawn_again(_CHECK_OUT_FIRST).put_back for drawn in [*self.maps, *self.slices]]).to(equal([[]] * 4))

    with context("with nothing changed by hand, once git brought a tool's draw made on another checkout"):
        with it("should name nothing"):
            brought = [drawn.drawn_again(_CHECK_OUT_FIRST).brought_over(drawn) for drawn in [*self.maps, *self.slices]]
            expect([drawn.drawn_again(markdown).put_back for drawn in brought for markdown in (_STORY_MAP, _NEW_SUB_EPIC)]).to(equal([[]] * 8))

    with context("with cards a person placed that a first render kept, and their sub-epic moved in the story map after it"):
        with it("should name them once the move puts them back"):
            arranged = [drawn.changed("Pay For Cart", down=down).drawn_again() for drawn, down in zip(self.maps, (120, 360))]
            expect([(kept.put_back, kept.drawn_again(_CHECK_OUT_FIRST).put_back) for kept in arranged]).to(equal([([], ["Pay For Cart"])] * 2))

        with it("should name none of them again after that"):
            arranged = [drawn.changed("Pay For Cart", down=down).drawn_again().drawn_again(_CHECK_OUT_FIRST) for drawn, down in zip(self.maps, (120, 360))]
            expect([moved.drawn_again(_STORY_MAP).put_back for moved in arranged]).to(equal([[]] * 2))

    with context("with a bar drawn narrower, or wider, than its cards need, which the render draws at its own width"):
        with it("should name the bar"):
            sized = [self.maps[0].changed("Check Out", wider=-40).drawn_again().put_back, self.maps[0].changed("Check Out", wider=60).drawn_again(_CHECK_OUT_FIRST).put_back]
            expect(sized).to(equal([["Check Out"]] * 2))

    with context("with a whole sub-epic dragged past the last one, and a sub-epic added before it"):
        with it("should name the bar dragged, and none that only made room"):
            whole = [functools.reduce(lambda held, words: held.changed(words, right=500), ("Check Out", "Pay For Cart", "Print Receipt"), drawn) for drawn in (self.maps[0], self.slices[0])]
            expect([drawn.drawn_again(_NEW_SUB_EPIC).put_back for drawn in whole]).to(equal([["Check Out"]] * 2))

    with context("with a thin slice's top bar moved straight up"):
        with it("should name it"):
            expect([drawn.changed("Sell Books", down=-60).drawn_again().put_back for drawn in self.slices]).to(equal([["Sell Books"]] * 2))

    with context("with no record of where CDD last drew it"):
        with it("should say once that places may have been put back when cards moved apart from their bars"):
            first = [drawn.changed("Add Book", right=right, down=20).with_no_record().drawn_again() for drawn, right in zip([*self.maps, *self.slices], (280, 1056, 280, 500))]
            again = [drawn.changed("Change Quantity", right=right, down=20).drawn_again().put_back for drawn, right in zip(first, (280, 1056, 280, 500))]
            expect(([drawn.put_back for drawn in first], again)).to(equal(([[MAY_HAVE_BEEN_PUT_BACK]] * 4, [["Change Quantity"]] * 4)))

        with it("should say so when a whole sub-epic dragged together, or a bar made wider, is put back"):
            whole = [functools.reduce(lambda held, words: held.changed(words, right=right), ("Check Out", "Pay For Cart", "Print Receipt"), drawn) for drawn, right in zip(self.maps, (400, 1200))]
            wider = [drawn.changed("Check Out", wider=wider) for drawn, wider in zip(self.maps, (60, 180))]
            expect([drawn.with_no_record().drawn_again(_CHECK_OUT_FIRST).put_back for drawn in [*whole, *wider]]).to(equal([[MAY_HAVE_BEEN_PUT_BACK]] * 4))
            expect([drawn.with_no_record().drawn_again(_NEW_SUB_EPIC).put_back for drawn in whole]).to(equal([[MAY_HAVE_BEEN_PUT_BACK]] * 2))

        with it("should say nothing when a bar made wider stays as wide"):
            expect([drawn.changed("Check Out", wider=wider).with_no_record().drawn_again(_NEW_SUB_EPIC).put_back for drawn, wider in zip(self.maps, (60, 180))]).to(equal([[]] * 2))

        with it("should say nothing of one that stood as a render lays it out"):
            expect([drawn.with_no_record().drawn_again(markdown).put_back for drawn in [*self.maps, *self.slices] for markdown in (_NEW_SUB_EPIC, _CHECK_OUT_FIRST)]).to(equal([[]] * 8))

        with it("should say so at the first render that moves them, when an earlier one moved nothing"):
            held = [drawn.changed("Pay For Cart", down=down).with_no_record().drawn_again() for drawn, down in zip(self.maps, (120, 360))]
            expect([(drawn.put_back, drawn.drawn_again(_CHECK_OUT_FIRST).put_back) for drawn in held]).to(equal([([], [MAY_HAVE_BEEN_PUT_BACK])] * 2))


with description("a story map's drawing an edit draws again") as self:
    with before.all:
        made = SPEC_FOLDERS.since()
        self.told = {}
        formats = Stories("story_map").formats
        for format in _FORMATS:
            drawing = (Path(SPEC_FOLDERS.made(prefix="edit-put-back-")) / "story-map").with_suffix(Format(format).extension)
            told = self.told[format] = []
            stamps = RenderStamps(put_back=lambda put_back, told=told: told.append(put_back.said))
            DrawnAgain(stamps, drawing, Format(format)).drawn(formats, MarkdownStoryMap().parse(_STORY_MAP), None, [drawing.with_suffix('.md')])
            dragged = _Drawing(format, False, drawing.read_text(encoding="utf-8")).changed("Add Book", right=2700).text
            drawing.write_bytes(dragged.encode("utf-8"))
            stamps.stamp(drawing, dragged)
            DrawnAgain(stamps, drawing, Format(format)).drawn(formats, MarkdownStoryMap().parse(_NEW_SUB_EPIC), None, [drawing.with_suffix('.md')])
        made.remove()

    with it("should tell the card the edit's draw put back"):
        expect([(len(told), "'Add Book'" in told[0]) for told in self.told.values()]).to(equal([(1, True)] * 2))


with description("a render that put back a card a person moved") as self:
    with before.all:
        made = SPEC_FOLDERS.since()
        self.place = "'Add Book' (add-book) stood at (150, 461), and is drawn at (25, 461)."
        self.placed = CellsPlaced((PlacedCell("add-book", "Add Book", "fill-cart", "fill-cart"),))
        file, places = Path(SPEC_FOLDERS.made(prefix="render-put-back-")) / "story-map.drawio", DrawnPlaces()
        drawn, dragged = (Rendered("drawio", _drawn_at(across), layout_kept=True, placed=self.placed) for across in (25, 150))
        RenderedFile(file, Format("drawio")).save(drawn, places)
        file.write_text(str(dragged.content), encoding="utf-8")
        self.rendered = drawn
        self.saved = data_of(RenderedFile(file, Format("drawio")).save(drawn, places))["migrate"]
        made.remove()

    with it("should name the place in migrate"):
        expect([entry["place_not_kept"] for entry in self.saved]).to(equal([self.place]))

    with it("should tell the agent to tell the person"):
        expect(DECIDE_EACH).to(contain("An entry that names place_not_kept"))

    with it("should read the cells placed back from a worker process's answer"):
        expect(Rendered.from_data(json.loads(json.dumps(self.rendered.answer))).placed).to(equal(self.placed))
