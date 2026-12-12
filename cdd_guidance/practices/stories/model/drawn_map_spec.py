"""A story map's drawings after a rename, drawn from only the part of the map that holds the renamed node, come out as a
render of the whole map writes them, in every drawn format, for the story map and its thin slice (card 2f5349326f11)."""

import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import before, description, it

from cdd_guidance.practices.stories.model.drawn_map import DrawnMap
from cdd_guidance.practices.stories.model.story_map import Epic, Increment, Story, StoryMap
from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.stories.stories_formats import ThinSlicedMap
from harness.annotations.name import Name
from harness.graph.drawn_again import DrawnAgain
from harness.graph.file_texts import FileTexts
from harness.graph.spec_support import GraphOfModel
from harness.markdown.format import Format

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

    def drawn_parts(self, drawn):
        return None


class _PartsOfMaps(_WholeMaps):
    """Stories' formats as they are, counting the parts they draw alone."""

    def drawn_parts(self, drawn):
        return self._formats.drawn_parts(drawn)

    def part_drawn(self, drawn, path):
        self.parts_drawn += 1
        return self._formats.part_drawn(drawn, path)


def _drawn_twice(formats: _WholeMaps, format: str, sliced: bool, node: str) -> tuple[list[str], object]:
    """The drawing after node is renamed, and after it is renamed back, and what the drawing is keyed by then."""
    was, name, now = _RENAMES[node]
    wrapped = ThinSlicedMap if sliced else lambda story_map: story_map
    root = Path(tempfile.mkdtemp())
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


with description("a removal of a story, a sub-epic and an epic, its cells found from the part of a story map that holds it, in each drawing") as self:
    with it("should find the cells a render of the whole map draws for it"):
        formats, found = Stories().formats, {}
        for drawing, (format, sliced) in _RENDERS.items():
            graph = GraphOfModel(ThinSlicedMap(_bookshop()) if sliced else _bookshop())
            for node, (path, *_) in _RENAMES.items():
                root = Path(tempfile.mkdtemp())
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
