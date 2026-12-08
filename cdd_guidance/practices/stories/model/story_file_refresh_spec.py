"""A refresh of a story test, a scenarios file, or the story map reads again only the files it must: the stories a story
test or a scenarios file writes take their scenarios again onto the story nodes the graph holds, and every other story's
nodes stay as they were; no practice reads a story test nobody changed. Each refresh leaves the graph a whole read of the
same files leaves: the same nodes, edges, facts, and rule results."""

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.bookshop_project import PRACTICES, BookshopWorkingCopy
from harness.graph.graph import Graph
from harness.graph.spec_support import graph_state, state_differences

_PACK_ORDER = "story_tests/fulfil-order/pack-order/pack_order_story.test.py"
_ADD_BOOK = "story_tests/fill-cart/add-books/add_book_to_cart_story.test.md"
_STORY_MAP = ".context/story-map.md"
# Every story test in code, which Clean Engineering reads as code too.
_CODE_SUFFIXES = (".py", ".ts")


def _whole_read(project: BookshopWorkingCopy) -> dict:
    """The state a whole read of project's files as they are now leaves, from nothing."""
    graph = Graph()
    graph.load_working_copy(str(project.root), {key: str(project.root) for key in PRACTICES}, force=True)
    return graph_state(graph)


def _held(project: BookshopWorkingCopy, practice: str) -> dict:
    """Each node practice holds, by its id."""
    return {node.node_id: node for node in project.graph.practices.named(practice).reading.in_graph.nodes()}


def _kept_apart_from(before: dict, after: dict, folder: str) -> list[str]:
    """The ids of the nodes read from files outside folder, and from no story map, that the refresh read again: each
    node held before and after that is no longer the same node."""
    return sorted(
        key
        for key, node in before.items()
        if not (node.source.file or "").startswith(folder) and node.source.file != _STORY_MAP and key in after and after[key] is not node
    )


def _story_tests_read_again(before: dict, after: dict) -> list[str]:
    """The ids of Clean Engineering's nodes of story tests in code the refresh read again."""
    return sorted(
        key
        for key, node in before.items()
        if (node.source.file or "").startswith("story_tests/") and (node.source.file or "").endswith(_CODE_SUFFIXES) and key in after and after[key] is not node
    )


class _Refreshed:
    """One edit of the Bookshop working copy, refreshed, with what the graph held before and after it and where the
    refreshed graph differs from a whole read."""

    def __init__(self, project: BookshopWorkingCopy, file: str, old: str, new: str) -> None:
        path = project.root / file
        text = path.read_text(encoding="utf-8")
        assert old in text, f"{file} no longer holds {old!r}"
        self.stories_before = _held(project, "stories")
        self.clean_before = _held(project, "clean_engineering")
        path.write_text(text.replace(old, new), encoding="utf-8")
        project.graph.refresh([file])
        self.stories_after = _held(project, "stories")
        self.clean_after = _held(project, "clean_engineering")
        self.differences = state_differences(graph_state(project.graph), _whole_read(project))


# The Bookshop working copy is read whole once; each context edits it further, refreshes, and compares the refreshed
# graph with a whole read of the files as they are then.
with description("a Bookshop working copy whose story files are refreshed after an edit") as self:
    with before.all:
        self.project = BookshopWorkingCopy()

    with after.all:
        self.project = None

    with context("that changes a step of a story test in Python"):
        with before.all:
            self.refreshed = _Refreshed(self.project, _PACK_ORDER, "the Shop Clerk packs the Order", "the Shop Clerk packs up the Order")

        with it("should keep the nodes of every other story as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, "story_tests/fulfil-order/")).to(equal([]))

        with it("should read no other story test as code again"):
            others = {key: node for key, node in self.refreshed.clean_before.items() if not (node.source.file or "").startswith("story_tests/fulfil-order/")}
            expect(_story_tests_read_again(others, self.refreshed.clean_after)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    with context("that changes a step of a scenarios file in markdown"):
        with before.all:
            self.refreshed = _Refreshed(self.project, _ADD_BOOK, "the Customer has ++[Cart]", "the Customer holds ++[Cart]")

        with it("should keep the nodes of every other story as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, "story_tests/fill-cart/add-books/")).to(equal([]))

        with it("should read no story test as code again"):
            expect(_story_tests_read_again(self.refreshed.clean_before, self.refreshed.clean_after)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    with context("that changes the story map"):
        with before.all:
            self.refreshed = _Refreshed(self.project, _STORY_MAP, "A Customer finds a Book to buy.", "A Customer finds a Book they want.")

        with it("should read no story test as code again"):
            expect(_story_tests_read_again(self.refreshed.clean_before, self.refreshed.clean_after)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))
