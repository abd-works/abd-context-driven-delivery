"""Mamba spec: a render of a story map or thin slice over a drawing a person changed names what it did not keep."""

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
_INCREMENTS = {"Walking Skeleton": ["Add Book", "Pay For Cart", "Print Receipt"], "Quantities": ["Change Quantity", "Empty Cart", "Refund Book", "Restock Book"]}
_FORMATS = ("drawio", "claude_artifact")
_MOVED_IN_THE_MAP = "a story is moved to another sub-epic in the story map itself"


class _Drawing:
    """The bookshop's story map, or its thin slice, drawn in one format through the formats of Stories."""

    _formats = Stories("story_map").formats

    def __init__(self, format: str, is_slice: bool, rendered: "Rendered | None" = None, text: str = "") -> None:
        self._format = format
        self._is_slice = is_slice
        self.rendered = rendered
        self.text = text

    def drawn_again(self, markdown: str = _STORY_MAP) -> "_Drawing":
        """The map markdown writes rendered over this drawing."""
        model = MarkdownStoryMap().parse(markdown)
        for name, stories in _INCREMENTS.items() if self._is_slice else ():
            model.increments.append(model.increment_class(name, len(model.increments) + 1, model.descendants.stories_named(stories)))
        request = RenderRequest(Format(self._format), model, drawn=ThinSlicedMap(model) if self._is_slice else model, previous=self.text)
        rendered = self._formats.render(request)
        return _Drawing(self._format, self._is_slice, rendered, str(rendered.content))

    def changed(self, words: str, right: float = 0, down: float = 0, wider: float = 0) -> "_Drawing":
        """This drawing once the person moved the first card or bar that says words, or made it wider."""
        by = {"x": right, "y": down, "width": wider}
        if self._format == "drawio":
            drawing = DrawioFile.from_text(self.text)
            place = next(cell for cell in drawing.whole.cells if cell.label.strip() == words).element.find("mxGeometry")
            place.attrib.update({side: str(float(place.get(side)) + more) for side, more in by.items()})
            return _Drawing(self._format, self._is_slice, text=drawing.save())
        board = json.loads(self.text)
        element = next(element for element in board["elements"].values() if (element.get("text") or "").endswith(words))
        element.update(x=element["x"] + right, y=element["y"] + down, w=element["w"] + wider)
        return _Drawing(self._format, self._is_slice, text=json.dumps(board))

    @property
    def put_back(self) -> list:
        """The words of each card or bar the render says it put back."""
        return [place.split("'")[1] for place in self.rendered.put_back]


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
            expect([_MOVED_IN_THE_MAP in again.rendered.put_back[0] for again in self.again]).to(equal([True] * 4))

    with context("with a story's card dragged past its neighbours in its own sub-epic, where the drawing is read left to right"):
        with it("should name it with the place it had and the place it has now"):
            held = self.maps[0].changed("Add Book", right=125)
            again = held.drawn_again()
            expect((again.put_back, again.rendered.put_back[0])).to(equal((["Add Book"], "'Add Book' (sell-books/fill-cart/add-book) stood at (150, 345), and is drawn at (25, 345).")))

    with context("with a bar made wider, over the cards of the sub-epic beside it"):
        with before.all:
            self.over = [drawn.changed("Fill Cart", wider=300).drawn_again() for drawn in self.maps]

        with it("should name the bar with the size it had"):
            expect([(again.put_back, width in again.rendered.put_back[0]) for again, width in zip(self.over, ("470 wide and 60 high, and is", "820 wide and 60 high, and is"))]).to(equal([(["Fill Cart"], True)] * 2))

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


with description("a render that put back a card a person moved") as self:
    with before.all:
        made = SPEC_FOLDERS.since()
        self.place = "'Add Book' (add-book) stood at (150, 461), and is drawn at (25, 461)."
        self.rendered = Rendered("drawio", "<mxfile/>", layout_kept=True, put_back=(self.place,))
        file = Path(SPEC_FOLDERS.made(prefix="render-put-back-")) / "story-map.drawio"
        self.saved = data_of(RenderedFile(file, Format("drawio")).save(self.rendered))["migrate"]
        made.remove()

    with it("should name the place in migrate"):
        expect([entry["place_not_kept"] for entry in self.saved]).to(equal([self.place]))

    with it("should tell the agent to tell the person"):
        expect(DECIDE_EACH).to(contain("An entry that names place_not_kept"))

    with it("should read the place back from a worker process's answer"):
        expect(Rendered.from_data(self.rendered.answer).put_back).to(equal((self.place,)))
