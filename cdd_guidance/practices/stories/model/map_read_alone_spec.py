"""A refresh of the story map alone records again only the epics and stories the edit changed: every other keeps its node
and its edges, moved onto the lines the map writes it on now, and the map is parsed once. Each refresh leaves the graph a
whole read of the same files leaves, with the parts of each epic in the map's order."""

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.bookshop_project import PRACTICES, BookshopWorkingCopy
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from harness.graph.graph import Graph
from harness.graph.spec_support import graph_state, state_differences

_STORY_MAP = ".context/story-map.md"
_THIN_SLICE = ".context/thin-slice.md"
_THIN_SLICE_TEXT = "# Thin Slice\n\n## Increment 1: Buy One Book\n\nA Customer buys one Book.\n\n- Search Books\n- Submit Order\n"
_SUBMIT_ORDER = "The Cart becomes an Order the moment the Customer submits it."
# A story test whose sub-epic the story map does not hold, under an epic the map gives only stories.
_RETURNS = "story_tests/fulfil-order/handle-returns/take_book_back_story.test.py"
_RETURNS_TEXT = """from story_test import scenario, story, when

# Epic: Fulfil Order
# Sub-epic: Handle Returns

# Story: Take Book Back
with story("Take Book Back"):
    with scenario("Take back one Book"):
        with when("the Customer returns the Book"):
            pass
"""
_FROM_THE_MAP = ("Epic", "SubEpic", "Story")


def _of_the_map(graph: Graph) -> dict:
    """The node of each epic, sub-epic and story read from the story map, by its name."""
    nodes = graph.practices.named("stories").reading.in_graph.nodes()
    return {node.name: node for node in nodes if node.type in _FROM_THE_MAP and node.source.file == _STORY_MAP}


def _parts_in_order(graph: Graph) -> dict[str, list[str]]:
    """The ids of the parts under the practice's root and under each epic and sub-epic, in the order the graph holds them."""
    part = graph.practices.named("stories").reading.in_graph
    holders = [part.root, *(node for node in part.nodes() if node.type in ("Epic", "SubEpic"))]
    return {node.node_id: [child.node_id for child in graph.edges.direct_children(node) if child.type in _FROM_THE_MAP] for node in holders}


class _MapEdited:
    """One edit of the Bookshop story map by hand, refreshed alone: the names of the epics and stories recorded again,
    how many times the map was parsed, and where the refreshed graph differs from a whole read of the same files."""

    def __init__(self, project: BookshopWorkingCopy, old: str, new: str) -> None:
        path, graph = project.root / _STORY_MAP, project.graph
        text = path.read_text(encoding="utf-8")
        assert text.count(old) == 1, f"The story map holds {old!r} {text.count(old)} times"
        before = _of_the_map(graph)
        path.write_text(text.replace(old, new), encoding="utf-8")
        parsed, parse = [], MarkdownStoryMap.parse
        MarkdownStoryMap.parse = lambda story_map, *arguments, **named: (parsed.append(True), parse(story_map, *arguments, **named))[1]
        try:
            graph.refresh([_STORY_MAP])
        finally:
            MarkdownStoryMap.parse = parse
        self.maps_parsed = len(parsed)
        self.held = _of_the_map(graph)
        self.recorded_again = [name for name, node in _of_the_map(graph).items() if before.get(name) is not node]
        whole = Graph()
        whole.load_working_copy(str(project.root), {key: str(project.root) for key in PRACTICES}, force=True)
        self.differences = state_differences(graph_state(graph), graph_state(whole))
        self.parts, self.parts_read_whole = _parts_in_order(graph), _parts_in_order(whole)


# Card 6a49c46a2354: one description changed by hand recorded all 900 epics and stories of this repository's map again
# and parsed the map three times.
with description("a Bookshop working copy whose story map is edited by hand and refreshed alone") as self:
    with before.all:
        self.project = BookshopWorkingCopy()
        (self.project.root / _THIN_SLICE).write_text(_THIN_SLICE_TEXT, encoding="utf-8")
        self.project.graph.refresh([_THIN_SLICE])

    with after.all:
        self.project = None

    with context("with a story's description changed, over one more line"):
        with before.all:
            self.edited = _MapEdited(self.project, _SUBMIT_ORDER, f"{_SUBMIT_ORDER}\nIt holds each Cart Line as it was.")

        with it("should record only that story again"):
            expect(self.edited.recorded_again).to(equal(["Submit Order"]))

        with it("should parse the map once"):
            expect(self.edited.maps_parsed).to(equal(1))

        with it("should hold what a whole read of the same files holds"):
            expect(self.edited.differences).to(equal({}))

        with it("should keep each epic's parts in the map's order"):
            expect(self.edited.parts).to(equal(self.edited.parts_read_whole))

        # A view is sent an epic with its stories, and a story left under the map it was parsed in would keep every
        # object of that map in memory.
        with it("should hold the story read again among the stories of the sub-epic kept"):
            sub_epic, story = self.edited.held["Place Order"], self.edited.held["Submit Order"]
            expect((any(held is story for held in sub_epic.stories), story.parent is sub_epic)).to(equal((True, True)))

    with context("with an epic's description changed"):
        with before.all:
            self.edited = _MapEdited(self.project, "A Customer finds a Book to buy.", "A Customer finds a Book they want.")

        with it("should record only that epic again"):
            expect(self.edited.recorded_again).to(equal(["Browse Books"]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.edited.differences).to(equal({}))

        with it("should keep each epic's parts in the map's order"):
            expect(self.edited.parts).to(equal(self.edited.parts_read_whole))

    with context("with a story given to another actor"):
        with before.all:
            self.edited = _MapEdited(self.project, "Customer --> Track Shipment", "Shop Clerk --> Track Shipment")

        with it("should record only that story again"):
            expect(self.edited.recorded_again).to(equal(["Track Shipment"]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.edited.differences).to(equal({}))

    with context("with a story made a system story"):
        with before.all:
            self.edited = _MapEdited(self.project, "(S) Shop Clerk --> Create Shipment", "(S:system) Shop Clerk --> Create Shipment")

        with it("should record that story again"):
            expect(self.edited.recorded_again).to(contain("Create Shipment"))

        with it("should hold what a whole read of the same files holds"):
            expect(self.edited.differences).to(equal({}))

    with context("with a story moved before its sibling"):
        with before.all:
            self.edited = _MapEdited(
                self.project,
                "## (S) Customer --> Search Books\n## (S) Customer --> View Book\n",
                "## (S) Customer --> View Book\n## (S) Customer --> Search Books\n",
            )

        with it("should hold what a whole read of the same files holds"):
            expect(self.edited.differences).to(equal({}))

        with it("should keep each epic's parts in the map's order"):
            expect(self.edited.parts).to(equal(self.edited.parts_read_whole))

    with context("with a story renamed"):
        with before.all:
            self.edited = _MapEdited(self.project, "Customer --> Filter Books", "Customer --> Filter Books By Price")

        with it("should hold what a whole read of the same files holds"):
            expect(self.edited.differences).to(equal({}))

        with it("should keep each epic's parts in the map's order"):
            expect(self.edited.parts).to(equal(self.edited.parts_read_whole))

    with context("with the description of a story holding scenarios added"):
        with before.all:
            self.edited = _MapEdited(self.project, "add_book_to_cart_story.test.md)\n", "add_book_to_cart_story.test.md)\n\nOne Cart Line for each Book.\n\n")

        with it("should record only that story again"):
            expect(self.edited.recorded_again).to(equal(["Add Book To Cart"]))

        with it("should hold what a whole read of the same files holds, its scenarios under it"):
            expect(self.edited.differences).to(equal({}))

    with context("with the description of an epic changed that holds a sub-epic only a story test holds"):
        with before.all:
            path = self.project.root / _RETURNS
            path.parent.mkdir(parents=True)
            path.write_text(_RETURNS_TEXT, encoding="utf-8")
            self.project.graph.refresh([_RETURNS])
            _MapEdited(self.project, "# (E) Fulfil Order\n", "# (E) Fulfil Order\n\nThe Shop Clerk sends the Books.\n")
            self.edited = _MapEdited(self.project, "The Shop Clerk sends the Books.", "The Shop Clerk sends the Books paid for.")

        with it("should record only that epic again"):
            expect(self.edited.recorded_again).to(equal(["Fulfil Order"]))

        with it("should hold what a whole read of the same files holds, the epic sized by its sub-epic"):
            expect(self.edited.differences).to(equal({}))
