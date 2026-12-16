"""A story map's drawings after a rename, drawn by Stories' formats as they say the parts of the map, come out as a
render of the whole map writes them, in every drawn format, for the story map and its thin slice; and a removal's cells
are found from only the part of the map that holds the removed node (card 2f5349326f11)."""

from pathlib import Path
from unittest.mock import patch

from expects import equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.drawn_map import DrawnMap
from cdd_guidance.practices.stories.model.node_links import NodeLinks
from cdd_guidance.practices.stories.model.story_map import Epic, Increment, Story, StoryMap
from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.stories.stories_formats import EpicDrawnAlone, ThinSlicedMap
from harness.annotations.name import Name
from harness.catalog_generator.git_citation import GitCitation
from harness.graph.drawn_again import DrawnAgain
from harness.graph.render_stamps import RenderStamps
from harness.graph.spec_support import GraphOfModel
from harness.guidance.link_target import LinkTarget
from harness.markdown.format import Format
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_SELL, _FILL = "Sell Books", "Fill Cart"
_RENDERS = {
    "the story map in draw.io": ("drawio", False), "the story map on a whiteboard": ("claude_artifact", False),
    "the thin slice in draw.io": ("drawio", True), "the thin slice on a whiteboard": ("claude_artifact", True),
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
    """A bookshop's story map of two epics, sliced into two increments that both deliver Pay; Add Book's card links
    to its heading in the map, as a story the map writes notes under does."""
    top, cart = Name(sell).kebab, f"{Name(sell).kebab}/{Name(fill).kebab}"
    adding, pay = _story(add, "Reader", cart), _story("Pay", "Reader", cart)
    adding.node_links = NodeLinks(entry=LinkTarget(Path("map.md"), Name(add).kebab))
    stock = _story("Count Stock", "Clerk", "stock-books")
    bookshop = StoryMap()
    bookshop.epics.refill([_epic(sell, "", [_story("Browse", "Reader", top)], [_epic(fill, top, [adding, pay])]), _epic("Stock Books", "", [stock])])
    bookshop.increments.refill([Increment("First", 1, [adding, pay]), Increment("Second", 2, [stock, pay])])
    return bookshop


_NAMED = {"a story": "add", "a sub-epic": "fill", "an epic": "sell"}


class _WholeMaps:
    """Stories' formats saying no parts of the map they draw."""

    def part_drawn_alone(self, drawn, path):
        return None

    def __init__(self, formats) -> None:
        self._formats = formats

    def drawn_for(self, format, graph, files):
        return graph.model

    def render(self, request):
        return self._formats.render(request)

    @property
    def draws_over_drawing(self):
        return self._formats.draws_over_drawing

    def drawn_parts(self, drawn):
        return None


class _PartsOfMaps(_WholeMaps):
    """Stories' formats as they are, saying the parts of the map they draw."""

    def drawn_parts(self, drawn):
        return self._formats.drawn_parts(drawn)

    def part_drawn(self, drawn, path):
        return self._formats.part_drawn(drawn, path)

    def part_drawn_alone(self, drawn, path):
        return self._formats.part_drawn_alone(drawn, path)

    def read_back_by(self, format, cell):
        return self._formats.read_back_by(format, cell)

    def render(self, request):
        self.alone += isinstance(request.drawn, EpicDrawnAlone)
        return self._formats.render(request)

    # How many renders drew one epic alone.
    alone = 0


@SPEC_FOLDERS.cleaned
def _drawn_twice(formats: _WholeMaps, format: str, sliced: bool, node: str) -> tuple[list[str], object]:
    """The drawing after node is renamed, and after it is renamed back, and the cells the next edit of node keeps of it
    then (*DrawnBefore* ``of_its_edit``)."""
    was, name, now = _RENAMES[node]
    wrapped = ThinSlicedMap if sliced else lambda story_map: story_map
    root = Path(SPEC_FOLDERS.made())
    file, drawing = root / "map.md", root / f"map.{format}"
    graph = GraphOfModel(wrapped(_bookshop()))
    again = DrawnAgain(RenderStamps(), drawing, Format(format))
    again.drawn_from_graph(formats, graph, [file])
    drawn = []
    for at, to, renamed in ((was, now, _bookshop(**{_NAMED[node]: name})), (now, was, _bookshop())):
        before_edit = again.before(formats, graph, file, root, at)
        graph.model = wrapped(renamed)
        again.renamed(formats, graph, [file], before_edit, to)
        drawn.append(drawing.read_text(encoding="utf-8"))
    return drawn, again.before(formats, graph, file, root, was).of_its_edit().drawn


with description("the part of a story map that holds one story") as self:
    # Card c682c9808a5b: drawn alone without its links, a linked story card's rename was drawn over the whole map.
    with it("should keep the links the story's node gives it"):
        part = DrawnMap(_bookshop(), with_slice=False).part_at("sell-books/fill-cart/add-book")
        expect(part.epics[0].epics[0].stories[0].node_links.entry).to(equal(LinkTarget(Path("map.md"), "add-book")))


with description("a rename of a story, a sub-epic and an epic, in each drawing of a story map") as self:
    with before.all:
        formats = Stories().formats
        self.drawn = {}
        for drawing, (format, sliced) in _RENDERS.items():
            for node in _RENAMES:
                self.drawn[f"{node} on {drawing}"] = (_drawn_twice(_WholeMaps(formats), format, sliced, node), _drawn_twice(_PartsOfMaps(formats), format, sliced, node))

    with it("should write the drawing a render of the whole map writes, renamed and renamed back"):
        expect([what for what, (whole, alone) in self.drawn.items() if alone[0] != whole[0]]).to(equal([]))

    with it("should key the cells the next edit keeps as a render of the whole map does"):
        expect([what for what, (whole, alone) in self.drawn.items() if alone[1] != whole[1]]).to(equal([]))


def _with_story_added() -> StoryMap:
    edited = _bookshop()
    edited.epics[0].epics[0].stories.append(_story("Gift Wrap", "Reader", "sell-books/fill-cart"))
    return edited


def _with_stories_swapped() -> StoryMap:
    edited = _bookshop()
    cart = edited.epics[0].epics[0]
    cart.stories.refill(list(reversed(list(cart.stories))))
    return edited


def _with_actor_changed() -> StoryMap:
    edited = _bookshop()
    edited.epics[1].stories[0].actors = ["Buyer"]
    return edited


# Each edit inside one epic at the top of the map: the map once the edit is made.
_EDITS = {"a story added": _with_story_added, "two stories swapped": _with_stories_swapped, "a story given another actor": _with_actor_changed}


@SPEC_FOLDERS.cleaned
def _drawn_after(formats: _WholeMaps, format: str, edited) -> str:
    """The story map's drawing in format, drawn whole, then drawn again once the map is edited."""
    root = Path(SPEC_FOLDERS.made())
    file, drawing = root / "map.md", root / f"map.{format}"
    graph = GraphOfModel(_bookshop())
    again = DrawnAgain(RenderStamps(), drawing, Format(format))
    again.drawn_from_graph(formats, graph, [file])
    graph.model = edited()
    again.drawn_from_graph(formats, graph, [file])
    return drawing.read_text(encoding="utf-8")


with description("an edit inside one epic at the top of a story map, in each drawing of the story map") as self:
    with before.all:
        formats, self.alone = Stories().formats, _PartsOfMaps(Stories().formats)
        self.drawn = {f"{edit} on {drawing}": (_drawn_after(_WholeMaps(formats), format, edited), _drawn_after(self.alone, format, edited))
                      for drawing, (format, sliced) in _RENDERS.items() if not sliced for edit, edited in _EDITS.items()}

    with it("should write the drawing a render of the whole map writes"):
        expect([what for what, (whole, alone) in self.drawn.items() if alone != whole]).to(equal([]))

    with it("should draw only the epic the edit is inside"):
        expect(self.alone.alone).to(equal(len(self.drawn)))


with description("a removal of a story, a sub-epic and an epic, its cells found from the part of a story map that holds it, in each drawing") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        # What git answers in a folder of no checkout, without starting it for each board drawn.
        self.no_checkout = patch.object(GitCitation, "from_branch", return_value=None)
        self.no_checkout.start()

    with after.each:
        self.no_checkout.stop()
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with it("should find the cells a render of the whole map draws for it"):
        formats, found = Stories().formats, {}
        for drawing, (format, sliced) in _RENDERS.items():
            graph = GraphOfModel(ThinSlicedMap(_bookshop()) if sliced else _bookshop())
            for node, (path, *_) in _RENAMES.items():
                root = Path(SPEC_FOLDERS.made())
                alone, whole = (kept(DrawnAgain(RenderStamps(), root / f"map.{format}", Format(format)), wrapped, GraphOfModel(graph.model), root / "map.md", root, path)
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
