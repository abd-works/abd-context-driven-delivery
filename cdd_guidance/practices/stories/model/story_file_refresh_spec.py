"""A refresh of a story test or a scenarios file reads again only the files of the stories it writes: those stories take
their parts again onto the story nodes the graph holds, every other story's nodes stay as they were, and no practice
reads a story test nobody changed. A refresh of the story map reads again only the files of the stories whose headings
it changed: the stories it records again take the parts of every other story as the graph holds them. Each refresh
leaves the graph a whole read of the same files leaves: the same nodes, edges, facts, and rule results."""

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.bookshop_project import PRACTICES, BookshopWorkingCopy
from harness.graph.graph import Graph
from harness.graph.spec_support import graph_state, state_differences

_PACK_ORDER = "story_tests/fulfil-order/pack-order/pack_order_story.test.py"
_ADD_BOOK = "story_tests/fill-cart/add-books/add_book_to_cart_story.test.md"
_STORY_MAP = ".context/story-map.md"
# Files of other practices a refresh may name with a story file: the domain model, whose terms the steps link to, and
# a UX map kept as JSON, which no Stories format reads.
_DOMAIN_MODEL = ".context/domain-model.md"
_UX_MAP = ".context/ux/ux.json"
_FULFIL_ORDER = "story_tests/fulfil-order/"
_CHECK_OUT = "story_tests/check-out/"
# A folder no file sits in, for an edit whose refresh reads no story file but the map again.
_NO_FOLDER = "no-such-folder/"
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

    def __init__(self, project: BookshopWorkingCopy, file: str, old: str, new: str, also: tuple[str, ...] = ()) -> None:
        path = project.root / file
        text = path.read_text(encoding="utf-8")
        assert old in text, f"{file} no longer holds {old!r}"
        self.stories_before = _held(project, "stories")
        self.clean_before = _held(project, "clean_engineering")
        path.write_text(text.replace(old, new), encoding="utf-8")
        # The refresh names the files in also with file, as an edit of several practices' files does.
        project.graph.refresh([file, *also])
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

    with context("that changes a story test refreshed with the domain model, whose terms its steps link to"):
        with before.all:
            self.refreshed = _Refreshed(self.project, _PACK_ORDER, "the Shop Clerk packs up the Order", "the Shop Clerk packs the Order", also=(_DOMAIN_MODEL,))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    with context("that changes a story test refreshed with a UX map's JSON of another practice"):
        with before.all:
            ux = self.project.root / _UX_MAP
            ux.parent.mkdir(parents=True, exist_ok=True)
            ux.write_text('{"screens": [{"name": "Cart", "stories": ["Add Book To Cart"]}]}\n', encoding="utf-8")
            self.refreshed = _Refreshed(self.project, _PACK_ORDER, "the Shop Clerk packs the Order", "the Shop Clerk packs up the Order", also=(_UX_MAP,))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    with context("that changes an epic's description in the story map"):
        with before.all:
            self.refreshed = _Refreshed(self.project, _STORY_MAP, "A Customer finds a Book to buy.", "A Customer finds a Book they want.")

        with it("should keep the nodes of every story file as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _NO_FOLDER)).to(equal([]))

        with it("should read no story test as code again"):
            expect(_story_tests_read_again(self.refreshed.clean_before, self.refreshed.clean_after)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    with context("that renames a story with no story files in the story map"):
        with before.all:
            self.refreshed = _Refreshed(self.project, _STORY_MAP, "Customer --> Filter Books <!--", "Customer --> Filter Books By Price <!--")

        with it("should keep the nodes of every story file as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _NO_FOLDER)).to(equal([]))

        with it("should read no story test as code again"):
            expect(_story_tests_read_again(self.refreshed.clean_before, self.refreshed.clean_after)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    with context("that adds a story to the story map"):
        with before.all:
            self.refreshed = _Refreshed(self.project, _STORY_MAP, "Track Shipment <!-- id:st-bipnp0 -->\n", "Track Shipment <!-- id:st-bipnp0 -->\n## (S) Customer --> Return Order\n")

        with it("should keep the nodes of every story file as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _NO_FOLDER)).to(equal([]))

        with it("should read no story test as code again"):
            expect(_story_tests_read_again(self.refreshed.clean_before, self.refreshed.clean_after)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    with context("that removes a story from the story map"):
        with before.all:
            self.refreshed = _Refreshed(self.project, _STORY_MAP, "### (S) Customer --> Remove Cart Line <!-- id:st-gpewyq -->\n", "")

        with it("should keep the nodes of every story file as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _NO_FOLDER)).to(equal([]))

        with it("should read no story test as code again"):
            expect(_story_tests_read_again(self.refreshed.clean_before, self.refreshed.clean_after)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    with context("that renames a story whose story test names it in the story map"):
        with before.all:
            self.refreshed = _Refreshed(self.project, _STORY_MAP, "Shop Clerk --> Pack Order <!--", "Shop Clerk --> Pack Parcel <!--")

        with it("should keep the nodes of every other story as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _FULFIL_ORDER)).to(equal([]))

        with it("should read no other story test as code again"):
            others = {key: node for key, node in self.refreshed.clean_before.items() if not (node.source.file or "").startswith(_FULFIL_ORDER)}
            expect(_story_tests_read_again(others, self.refreshed.clean_after)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    with context("that moves a story with story tests to another sub-epic in the story map"):
        with before.all:
            moved = "### (S) Customer --> View Order Confirmation <!-- id:st-rx1ob4 -->\n"
            path = self.project.root / _STORY_MAP
            # Taken out of Confirm Order before the refresh, so the refresh reads the move as one edit.
            path.write_text(path.read_text(encoding="utf-8").replace(moved, ""), encoding="utf-8")
            self.refreshed = _Refreshed(self.project, _STORY_MAP, "Authorize Payment <!-- id:st-f0yqqa -->\n", "Authorize Payment <!-- id:st-f0yqqa -->\n" + moved)

        with it("should keep the nodes of every other story as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _CHECK_OUT)).to(equal([]))

        with it("should read no other story test as code again"):
            others = {key: node for key, node in self.refreshed.clean_before.items() if not (node.source.file or "").startswith(_CHECK_OUT)}
            expect(_story_tests_read_again(others, self.refreshed.clean_after)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))
