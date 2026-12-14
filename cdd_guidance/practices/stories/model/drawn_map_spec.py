"""A story map's drawings after a rename, drawn from only the part of the map that holds the renamed node, come out as a
render of the whole map writes them, in every drawn format, for the story map and its thin slice; and after a story is
added, moved or given another actor or kind, drawn from the epic at the top of the map that holds it alone (card
2f5349326f11)."""

import json
import re
from pathlib import Path

from expects import equal, expect
from mamba import before, description, it

from cdd_guidance.practices.stories.model.drawn_map import DrawnMap
from cdd_guidance.practices.stories.model.story_map import Epic, Increment, Story, StoryMap, StoryType
from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.stories.stories_formats import EpicDrawnAlone, ThinSlicedMap
from harness.annotations.name import Name
from harness.graph.drawn_again import DrawnAgain
from harness.graph.file_texts import FileTexts
from harness.graph.spec_support import GraphOfModel
from harness.markdown.format import Format
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_SELL, _FILL = "Sell Books", "Fill Cart"
_RENDERS = {
    "the story map in draw.io": ("drawio", False), "the story map on a whiteboard": ("whiteboard", False),
    "the thin slice in draw.io": ("drawio", True), "the thin slice on a whiteboard": ("whiteboard", True),
}
# Each rename: the node's path, its new name and its new path.
_RENAMES = {
    "a story": ("sell-books/fill-cart/add-book", "Add Book To Cart", "sell-books/fill-cart/add-book-to-cart"),
    "a sub-epic": ("sell-books/fill-cart", "Load Cart", "sell-books/load-cart"),
    "an epic": ("sell-books", "Trade Books", "trade-books"),
}


def _story(name: str, actor: str, above: str) -> Story:
    story = Story(name, 1)
    story.actors, story.read_path = [actor], f"{above}/{Name(name).kebab}"
    return story


def _epic(name: str, above: str, stories: list[Story] = (), epics: list[Epic] = ()) -> Epic:
    epic = Epic(name, 1)
    epic.read_path = f"{above}/{Name(name).kebab}".lstrip("/")
    epic.stories, epic.epics = list(stories), list(epics)
    return epic


def _bookshop(sell: str = _SELL, fill: str = _FILL, add: str = "Add Book") -> StoryMap:
    """A bookshop's story map of two epics, sliced into two increments that both deliver Pay."""
    top, cart = Name(sell).kebab, f"{Name(sell).kebab}/{Name(fill).kebab}"
    adding, pay = _story(add, "Reader", cart), _story("Pay", "Reader", cart)
    stock = _story("Count Stock", "Clerk", "stock-books")
    bookshop = StoryMap()
    bookshop.epics.refill([_epic(sell, "", [_story("Browse", "Reader", top)], [_epic(fill, top, [adding, pay])]), _epic("Stock Books", "", [stock])])
    bookshop.increments.refill([Increment("First", 1, [adding, pay]), Increment("Second", 2, [stock, pay])])
    return bookshop


_NAMED = {"a story": "add", "a sub-epic": "fill", "an epic": "sell"}


class _WholeMaps:
    """Stories' formats drawing each rename by rendering the whole map."""

    def __init__(self, formats) -> None:
        self._formats = formats
        self.parts_drawn = 0

    def drawn_for(self, format, graph, files):
        return graph.model

    def render(self, request):
        return self._formats.render(request)

    @property
    def draws_over_drawing(self):
        return self._formats.draws_over_drawing

    def drawn_parts(self, drawn):
        return None

    def part_drawn_alone(self, drawn, path):
        return None


class _PartsOfMaps(_WholeMaps):
    """Stories' formats as they are, counting the parts they draw alone."""

    def drawn_parts(self, drawn):
        return self._formats.drawn_parts(drawn)

    def part_drawn_alone(self, drawn, path):
        alone = self._formats.part_drawn_alone(drawn, path)
        self.parts_drawn += alone is not None
        return alone

    def part_drawn(self, drawn, path):
        self.parts_drawn += 1
        return self._formats.part_drawn(drawn, path)


def _drawn_twice(formats: _WholeMaps, format: str, sliced: bool, node: str) -> tuple[list[str], object]:
    """The drawing after node is renamed, and after it is renamed back, and what the drawing is keyed by then."""
    was, name, now = _RENAMES[node]
    wrapped = ThinSlicedMap if sliced else lambda story_map: story_map
    root = Path(SPEC_FOLDERS.made())
    file, drawing = root / "map.md", root / f"map.{format}"
    graph = GraphOfModel(wrapped(_bookshop()))
    again = DrawnAgain(FileTexts(), drawing, Format(format))
    again.drawn_from_graph(formats, graph, [file])
    drawn = []
    for at, to, renamed in ((was, now, _bookshop(**{_NAMED[node]: name})), (now, was, _bookshop())):
        before_edit = again.before(formats, graph, file, root, at)
        graph.model = wrapped(renamed)
        again.renamed(formats, graph, [file], before_edit, to)
        drawn.append(drawing.read_text(encoding="utf-8"))
    return drawn, again.before(formats, graph, file, root, was).drawn


with description("a rename of a story, a sub-epic and an epic, drawn from the part of a story map that holds it, in each drawing") as self:
    with before.all:
        formats = Stories().formats
        self.drawn = {}
        for drawing, (format, sliced) in _RENDERS.items():
            for node in _RENAMES:
                parts = _PartsOfMaps(formats)
                whole, alone = _drawn_twice(_WholeMaps(formats), format, sliced, node), _drawn_twice(parts, format, sliced, node)
                self.drawn[f"{node} on {drawing}"] = (whole, alone, parts.parts_drawn)

    with it("should write the drawing a render of the whole map writes, renamed and renamed back"):
        expect([what for what, (whole, alone, _) in self.drawn.items() if alone[0] != whole[0]]).to(equal([]))

    with it("should key the drawing's cells as a render of the whole map does, for the next edit"):
        expect([what for what, (whole, alone, _) in self.drawn.items() if alone[1] != whole[1]]).to(equal([]))

    with it("should draw each rename from that part alone"):
        expect({what: parts for what, (*_, parts) in self.drawn.items()}).to(equal({what: 2 for what in self.drawn}))


def _added(bookshop: StoryMap) -> None:
    bookshop.epics[0].epics[0].stories.append(_story("Wrap Book", "Reader", "sell-books/fill-cart"))


def _actor(bookshop: StoryMap) -> None:
    bookshop.epics[0].epics[0].stories[0].actors = ["Clerk"]


def _kind(bookshop: StoryMap) -> None:
    bookshop.epics[0].epics[0].stories[0].story_type = StoryType.SYSTEM


def _moved(bookshop: StoryMap) -> None:
    stories = bookshop.epics[0].epics[0].stories
    stories[:] = [stories[1], stories[0]]


def _moved_to_another_epic(bookshop: StoryMap) -> None:
    moved = bookshop.epics[0].stories.pop()
    moved.read_path = f"stock-books/{Name(moved.name).kebab}"
    bookshop.epics[1].stories.append(moved)


# Each edit inside an epic, made on the bookshop's map, then the one after it made as well.
_EDITS = {"a story added": (_added, _actor), "a story given another actor": (_actor, _kind), "a story given another kind": (_kind, _moved), "a story moved": (_moved, _added)}


def _edited(*edits) -> StoryMap:
    bookshop = _bookshop()
    for edit in edits:
        edit(bookshop)
    return bookshop


def _as_drawn(drawings: list[str]) -> list[object]:
    """Each of drawings as what it draws: a board's elements by their values, so a place written 558 is the place a
    render that read it back writes 558.0."""
    return [json.loads(text) if text.lstrip().startswith("{") else text for text in drawings]


def _drawn_after_edits(formats: _WholeMaps, format: str, edits: tuple, spread: bool = True) -> list[str]:
    """The story map's drawing in format after the first of edits, then after both; Stock Books moved right by a person
    first when spread, leaving Sell Books room to grow."""
    root = Path(SPEC_FOLDERS.made())
    file, drawing = root / "map.md", root / f"map.{format}"
    graph = GraphOfModel(_bookshop())
    again = DrawnAgain(FileTexts(), drawing, Format(format))
    again.drawn_from_graph(formats, graph, [file])
    if spread:
        drawing.write_text(_moved_right(drawing.read_text(encoding="utf-8")), encoding="utf-8")
        again.drawn_from_graph(formats, graph, [file])
    drawn = []
    for upto in range(1, len(edits) + 1):
        graph.model = _edited(*edits[:upto])
        again.drawn_from_graph(formats, graph, [file])
        drawn.append(drawing.read_text(encoding="utf-8"))
    return drawn


def _moved_right(drawing: str) -> str:
    """drawing with every card of Stock Books moved 600 to the right, as a person drags them."""
    if drawing.lstrip().startswith("{"):
        board = json.loads(drawing)
        for element in board["elements"].values():
            if any(name in str(element.get("text", "")) for name in ("Stock Books", "Count Stock")):
                element["x"] += 600
        return json.dumps(board, indent=1, ensure_ascii=False)
    return re.sub(r'(id="stock-books[^"]*"[^>]*>(?:<mxCell[^>]*>)?<mxGeometry x=")([\d.]+)', lambda found: f"{found.group(1)}{float(found.group(2)) + 600:g}", drawing)


class _CountedMaps(_PartsOfMaps):
    """Stories' formats as they are, counting the renders of the whole map."""

    def __init__(self, formats) -> None:
        super().__init__(formats)
        self.whole_renders = 0

    def render(self, request):
        self.whole_renders += not isinstance(request.drawn, EpicDrawnAlone)
        return super().render(request)


with description("an edit inside one epic of a story map, drawn from that epic alone, in each drawing of the story map") as self:
    with before.all:
        formats = Stories().formats
        self.drawn = {}
        cases = {**{edit: (edits, True) for edit, edits in _EDITS.items()}, "a story moved to another epic": ((_moved_to_another_epic,), True), "a story added that crowds the epic after it": ((_added,), False)}
        for drawing, (format, sliced) in _RENDERS.items():
            if sliced:
                continue
            for edit, (edits, spread) in cases.items():
                counted = _CountedMaps(formats)
                whole, alone = _drawn_after_edits(_WholeMaps(formats), format, edits, spread), _drawn_after_edits(counted, format, edits, spread)
                self.drawn[f"{edit} on {drawing}"] = (whole, alone, counted.whole_renders - 2 * spread - (not spread))

    def whole_renders(self, which) -> dict[str, int]:
        return {what: renders for what, (*_, renders) in self.drawn.items() if which(what)}

    with it("should write the drawing a render of the whole map writes, after the edit and after the one after it"):
        expect([what for what, (whole, alone, _) in self.drawn.items() if _as_drawn(alone) != _as_drawn(whole)]).to(equal([]))

    with it("should draw each edit from its epic alone"):
        inside = self.whole_renders(lambda what: "another epic" not in what and "crowds" not in what)
        expect(inside).to(equal({what: 0 for what in inside}))

    with it("should draw a story moved to another epic from the whole map"):
        moved = self.whole_renders(lambda what: "another epic" in what)
        expect(moved).to(equal({what: 1 for what in moved}))

    with it("should draw a story added that crowds the epic after it from the whole map"):
        crowding = self.whole_renders(lambda what: "crowds" in what)
        expect(crowding).to(equal({what: 1 for what in crowding}))


with description("a removal of a story, a sub-epic and an epic, its cells found from the part of a story map that holds it, in each drawing") as self:
    with it("should find the cells a render of the whole map draws for it"):
        formats, found = Stories().formats, {}
        for drawing, (format, sliced) in _RENDERS.items():
            graph = GraphOfModel(ThinSlicedMap(_bookshop()) if sliced else _bookshop())
            for node, (path, *_) in _RENAMES.items():
                root = Path(SPEC_FOLDERS.made())
                alone, whole = (kept(DrawnAgain(FileTexts(), root / f"map.{format}", Format(format)), wrapped, GraphOfModel(graph.model), root / "map.md", root, path)
                                for kept, wrapped in ((DrawnAgain.before_removal, _PartsOfMaps(formats)), (DrawnAgain.before, _WholeMaps(formats))))
                found[f"{node} on {drawing}"] = (alone.of_its_node(), whole.of_its_node())
        expect([what for what, (alone, whole) in found.items() if alone != whole]).to(equal([]))


with description("the parts of a story map drawn as a thin slice") as self:
    with it("should hold no story an increment does not name, which the thin slice does not show"):
        undelivered = _story("Return Book", "Buyer", "sell-books/fill-cart")
        with_one_more = _bookshop()
        with_one_more.epics[0].epics[0].stories.append(undelivered)
        expect(DrawnMap(with_one_more, with_slice=True).parts()).to(equal(DrawnMap(_bookshop(), with_slice=True).parts()))


with description("the part of a story map that holds the node at a path") as self:
    with before.each:
        self.part = DrawnMap(_bookshop(), with_slice=True).part_at("sell-books/fill-cart/add-book")

    with it("should hold the node and the epics above it"):
        expect([(epic.name, [sub.name for sub in epic.epics], [story.name for story in epic.epics[0].stories]) for epic in self.part.epics]).to(
            equal([("Sell Books", ["Fill Cart"], ["Add Book"])]))

    with it("should keep every increment, with the stories of the part each delivers"):
        expect([(each.name, [story.name for story in each.stories]) for each in self.part.increments]).to(equal([("First", ["Add Book"]), ("Second", [])]))
