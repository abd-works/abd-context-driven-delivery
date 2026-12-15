"""The story map's links rewritten in place after a move took the story file they link to another place: the graph reads
the links the map writes now, so the next linking of the map, as a refresh of the moved file makes, reports none of the
old links missing (card 89d8cee33bc1, from e208ac102b89)."""

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from expects import be_none, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.fixtures.bookshop_project import BookshopWorkingCopy
from cdd_guidance.practices.stories.model.story_files_moved_in_graph import StoryFilesMovedInGraph, StoryLinksMovedInGraph
from harness.graph.document_links import MISSING_LINKS

_STORY_MAP = ".context/story-map.md"
_OLD = "story_tests/fill-cart/add-books/add_book_to_cart_story.test.md"
_NEW = "story_tests/fill-cart/add-books/add_one_book_story.test.md"
_CODE_TEST = "story_tests/check-out/place-order/submit-order/submit_order_story.test.py"
_CODE_TEST_MOVED = "story_tests/check-out/place-order/send-order/submit_order_story.test.py"


with description("a story map whose link to a story file a move took elsewhere is rewritten in place") as self:
    with before.all:
        self.project = BookshopWorkingCopy()
        story_map = self.project.root / _STORY_MAP
        self.file_node = self.project.graph.practices.named("stories").reading.in_graph.file_node(_STORY_MAP)
        # The map's text, as the graph read it before the move.
        assert f"../{_OLD}" in self.file_node.source.text
        (self.project.root / _OLD).rename(self.project.root / _NEW)
        story_map.write_text(story_map.read_text(encoding="utf-8").replace(f"../{_OLD}", f"../{_NEW}"), encoding="utf-8")
        StoryLinksMovedInGraph(self.project.graph, story_map, {f"../{_OLD}": f"../{_NEW}"}).made()
        self.project.graph.refresh([_OLD, _NEW])

    with after.all:
        self.project = None

    with it("should report none of the map's links missing once the moved file is read at its new place"):
        expect(self.file_node.get_fact(MISSING_LINKS)).to(be_none)


# Card ae5f4f980a07: a move named Stories alone, so it was made beside the views while the rest of a whole read was
# read, on a graph that held none of the code a story test in Python is read into.
with description("a move of story files, and the links to them, taken into the graph in place, naming the practices whose nodes it changes") as self:
    with before.all:
        self.project = BookshopWorkingCopy()
        root = self.project.root
        self.moved = lambda old, new: StoryFilesMovedInGraph(self.project.graph, [(root / old, root / new)], ((root / old).parent, (root / new).parent))

    with after.all:
        self.project = None

    with it("should name Stories and Clean Engineering for a story test in Python"):
        expect(self.moved(_CODE_TEST, _CODE_TEST_MOVED).practices).to(equal(["stories", "clean_engineering"]))

    with it("should name Stories alone for a scenarios file in markdown"):
        expect(self.moved(_OLD, _NEW).practices).to(equal(["stories"]))

    with it("should name each practice that read the story map for its links rewritten"):
        expect(StoryLinksMovedInGraph(self.project.graph, self.project.root / _STORY_MAP, {}).practices).to(equal(["stories"]))
