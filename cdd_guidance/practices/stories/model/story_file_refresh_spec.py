"""A refresh of a story test or a scenarios file reads again only the files of the stories it writes: those stories take
their parts again onto the story nodes the graph holds, every other story's nodes stay as they were, and no practice
reads a story test nobody changed. A refresh of the story map reads again only the files of the stories whose headings
it changed: the stories it records again take the parts of every other story as the graph holds them. Each refresh
leaves the graph a whole read of the same files leaves: the same nodes, edges, facts, and rule results."""

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.drawio.nodes import DrawIOStoryMap
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.model.whiteboard.nodes import WhiteboardStoryMap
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
_FILL_CART = "story_tests/fill-cart/"
_CHANGE_QUANTITY = "story_tests/fill-cart/add-books/change_cart_line_quantity_story.test.md"
_CHANGE_QUANTITY_RENAMED = "story_tests/fill-cart/add-books/change_cart_lines_story.test.md"
# A scenarios file holding a story no story map holds.
_UNMAPPED = "story_tests/fill-cart/add-books/wrap_gift_story.test.md"
_UNMAPPED_TEXT = "## Story: Wrap Gift\n\n**Story type:** website\n\n### Scenario: Customer wraps a Book\n\n*When* the Customer wraps the Book\n"
# A scenarios file written under the heading of its sub-epic, which the story map holds.
_VIEW_CART = "story_tests/fill-cart/review-cart/view_cart_story.test.md"
_SUB_EPIC_HEADING = "# Sub-epic: Review Cart\n\n"
_VIEW_CART_TEXT = "## Story: View Cart\n\n### Scenario: Customer views the Cart\n\n*When* the Customer opens the Cart\n"
# A folder no file sits in, for an edit whose refresh reads no story file but the map again.
_NO_FOLDER = "no-such-folder/"
# The drawings a Story UI edit writes beside the story map and its thin slice, which the markdown beside them holds.
_DRAWINGS = (".context/story-map.drawio", ".context/story-map.whiteboard", ".context/thin-slice.drawio", ".context/thin-slice.whiteboard")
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


def _draw(project: BookshopWorkingCopy, old: str = "", new: str = "") -> None:
    """Write each drawing of project's story map again beside it, as a Story UI edit does, with new in place of old when
    a person changed the drawing by hand."""
    story_map = MarkdownStoryMap().parse((project.root / _STORY_MAP).read_text(encoding="utf-8"))
    for name in _DRAWINGS:
        drawn = DrawIOStoryMap() if name.endswith(".drawio") else WhiteboardStoryMap()
        (project.root / name).write_text(drawn.render(story_map).replace(old, new) if old else drawn.render(story_map), encoding="utf-8")


class _RefreshedAfter:
    """One change of the Bookshop working copy's files, made by change and refreshed naming files, with what the graph
    held before and after it and where the refreshed graph differs from a whole read."""

    def __init__(self, project: BookshopWorkingCopy, change, files: list[str]) -> None:
        self.stories_before = _held(project, "stories")
        self.clean_before = _held(project, "clean_engineering")
        change()
        project.graph.refresh(files)
        self.stories_after = _held(project, "stories")
        self.clean_after = _held(project, "clean_engineering")
        self.differences = state_differences(graph_state(project.graph), _whole_read(project))


class _Refreshed(_RefreshedAfter):
    """One edit of a file of the Bookshop working copy, refreshed; the refresh names the files in also with file, as an
    edit of several practices' files does."""

    def __init__(self, project: BookshopWorkingCopy, file: str, old: str, new: str, also: tuple[str, ...] = ()) -> None:
        path = project.root / file
        text = path.read_text(encoding="utf-8")
        assert old in text, f"{file} no longer holds {old!r}"
        super().__init__(project, lambda: path.write_text(text.replace(old, new), encoding="utf-8"), [file, *also])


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

    # Card 277f7e1f10eb: a rename of the sub-epic writes the headings its node keeps, so one a refresh of the scenarios
    # file alone left out kept the sub-epic's old name in that file.
    with context("that adds a scenarios file written under the heading of a sub-epic of the story map"):
        with before.all:
            path = self.project.root / _VIEW_CART

            def added() -> None:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(_SUB_EPIC_HEADING + _VIEW_CART_TEXT, encoding="utf-8")

            self.refreshed = _RefreshedAfter(self.project, added, [_VIEW_CART])

        with it("should keep the nodes of every other story as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _FILL_CART)).to(equal([]))

        with it("should hold what a whole read of the same files holds, the sub-epic headed in the file"):
            expect(self.refreshed.differences).to(equal({}))

        with context("then moves that heading down a line"):
            with before.all:
                self.refreshed = _Refreshed(self.project, _VIEW_CART, _SUB_EPIC_HEADING, "\n" + _SUB_EPIC_HEADING)

            with it("should hold what a whole read of the same files holds, the sub-epic headed at its new line"):
                expect(self.refreshed.differences).to(equal({}))

        with context("then takes that heading out"):
            with before.all:
                self.refreshed = _Refreshed(self.project, _VIEW_CART, _SUB_EPIC_HEADING, "")

            with it("should hold what a whole read of the same files holds, the sub-epic headed in no file"):
                expect(self.refreshed.differences).to(equal({}))

    with context("that changes a story test refreshed with the domain model, whose terms its steps link to"):
        with before.all:
            self.refreshed = _Refreshed(self.project, _PACK_ORDER, "the Shop Clerk packs up the Order", "the Shop Clerk packs the Order", also=(_DOMAIN_MODEL,))

        with it("should keep the nodes of every other story as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _FULFIL_ORDER)).to(equal([]))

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
            self.refreshed = _Refreshed(self.project, _STORY_MAP, "Customer --> Filter Books\n", "Customer --> Filter Books By Price\n")

        with it("should keep the nodes of every story file as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _NO_FOLDER)).to(equal([]))

        with it("should read no story test as code again"):
            expect(_story_tests_read_again(self.refreshed.clean_before, self.refreshed.clean_after)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    with context("that adds a story to the story map"):
        with before.all:
            self.refreshed = _Refreshed(self.project, _STORY_MAP, "Track Shipment\n", "Track Shipment\n## (S) Customer --> Return Order\n")

        with it("should keep the nodes of every story file as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _NO_FOLDER)).to(equal([]))

        with it("should read no story test as code again"):
            expect(_story_tests_read_again(self.refreshed.clean_before, self.refreshed.clean_after)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    with context("that removes a story from the story map"):
        with before.all:
            self.refreshed = _Refreshed(self.project, _STORY_MAP, "### (S) Customer --> Remove Cart Line\n", "")

        with it("should keep the nodes of every story file as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _NO_FOLDER)).to(equal([]))

        with it("should read no story test as code again"):
            expect(_story_tests_read_again(self.refreshed.clean_before, self.refreshed.clean_after)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    with context("that renames a story whose story test names it in the story map"):
        with before.all:
            self.refreshed = _Refreshed(self.project, _STORY_MAP, "Shop Clerk --> Pack Order\n", "Shop Clerk --> Pack Parcel\n")

        with it("should keep the nodes of every other story as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _FULFIL_ORDER)).to(equal([]))

        with it("should read no other story test as code again"):
            others = {key: node for key, node in self.refreshed.clean_before.items() if not (node.source.file or "").startswith(_FULFIL_ORDER)}
            expect(_story_tests_read_again(others, self.refreshed.clean_after)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    # Card 1fe90e0e984f: four drawings changed on disk read every story file of this repository again, over a minute in
    # the cdd server, though the markdown beside them holds all the graph reads of them.
    with context("that changes the drawings beside the story map and its thin slice alone"):
        with before.all:
            # The map read once with its drawings beside it, as the graph of a project that draws them holds it.
            _draw(self.project)
            self.project.graph.refresh([_STORY_MAP, *_DRAWINGS])
            self.refreshed = _RefreshedAfter(self.project, lambda: _draw(self.project, "Pack Parcel", "Pack Box"), list(_DRAWINGS))

        with it("should keep every story node as it was"):
            before, after = self.refreshed.stories_before, self.refreshed.stories_after
            expect(sorted(key for key, node in before.items() if after.get(key) is not node)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    with context("that renames a story in the story map and in the drawings beside it"):
        with before.all:
            path = self.project.root / _STORY_MAP

            def renamed() -> None:
                path.write_text(path.read_text(encoding="utf-8").replace("Pack Parcel\n", "Pack Crate\n"), encoding="utf-8")
                _draw(self.project)

            self.refreshed = _RefreshedAfter(self.project, renamed, [_STORY_MAP, *_DRAWINGS])

        with it("should keep the nodes of every other story as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _FULFIL_ORDER)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    # Card 1fe90e0e984f: a story test that holds a story the map does not made a rename on the map of the story beside it
    # read every story file of this repository again, 75 to 90 seconds, so a person's edit of the map by hand did too.
    with context("that renames a story whose scenarios file also holds a story the story map does not hold"):
        with before.all:
            path = self.project.root / _CHANGE_QUANTITY
            path.write_text(path.read_text(encoding="utf-8") + "\n" + _UNMAPPED_TEXT, encoding="utf-8")
            self.project.graph.refresh([_CHANGE_QUANTITY])
            self.refreshed = _Refreshed(self.project, _STORY_MAP, "Change Cart Line Quantity", "Change How Many Books")

        with after.all:
            path = self.project.root / _CHANGE_QUANTITY
            path.write_text(path.read_text(encoding="utf-8").replace("\n" + _UNMAPPED_TEXT, ""), encoding="utf-8")
            map_file = self.project.root / _STORY_MAP
            map_file.write_text(map_file.read_text(encoding="utf-8").replace("Change How Many Books", "Change Cart Line Quantity"), encoding="utf-8")
            self.project.graph.refresh([_STORY_MAP, _CHANGE_QUANTITY])

        with it("should keep the nodes of every other story as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _FILL_CART)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    # Card 1fe90e0e984f: the sub-epic a story test in code gives where no map names its epic is read from its folder, and
    # stayed beside the map's own once the map named it.
    with context("that takes a story with a story test in code off the story map, then puts it back"):
        with before.all:
            _Refreshed(self.project, _STORY_MAP, "View Order Confirmation", "View The Confirmation")
            self.refreshed = _Refreshed(self.project, _STORY_MAP, "View The Confirmation", "View Order Confirmation")

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    with context("that moves a story with story tests to another sub-epic in the story map"):
        with before.all:
            moved = "### (S) Customer --> View Order Confirmation\n"
            path = self.project.root / _STORY_MAP
            # Taken out of Confirm Order before the refresh, so the refresh reads the move as one edit.
            path.write_text(path.read_text(encoding="utf-8").replace(moved, ""), encoding="utf-8")
            self.refreshed = _Refreshed(self.project, _STORY_MAP, "Authorize Payment\n", "Authorize Payment\n" + moved)

        with it("should keep the nodes of every other story as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _CHECK_OUT)).to(equal([]))

        with it("should read no other story test as code again"):
            others = {key: node for key, node in self.refreshed.clean_before.items() if not (node.source.file or "").startswith(_CHECK_OUT)}
            expect(_story_tests_read_again(others, self.refreshed.clean_after)).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    # Card 89d8cee33bc1: a story file that is gone only gave up its nodes, so a file renamed, the refresh naming only its
    # old place, was not read at its new place until something else read it.
    with context("that renames a scenarios file in its folder, the refresh naming only its old place"):
        with before.all:
            old, new = self.project.root / _CHANGE_QUANTITY, self.project.root / _CHANGE_QUANTITY_RENAMED
            self.refreshed = _RefreshedAfter(self.project, lambda: old.rename(new), [_CHANGE_QUANTITY])

        with it("should keep the nodes of every other story as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _FILL_CART)).to(equal([]))

        with it("should hold what a whole read of the same files holds, the file at its new place read"):
            expect(self.refreshed.differences).to(equal({}))

    # The story the map holds loses the file it was headed in, and with it what that file wrote of it, such as its notes
    # and its domain terms, so every story file is read again, as a read of the map with its story files gives them.
    with context("that deletes a scenarios file, no file taking its place"):
        with before.all:
            self.refreshed = _RefreshedAfter(self.project, (self.project.root / _ADD_BOOK).unlink, [_ADD_BOOK])

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

    with context("that deletes a scenarios file holding a story the story map does not hold"):
        with before.all:
            path = self.project.root / _UNMAPPED
            path.write_text(_UNMAPPED_TEXT, encoding="utf-8")
            self.project.graph.refresh([_UNMAPPED])
            self.refreshed = _RefreshedAfter(self.project, path.unlink, [_UNMAPPED])

        with it("should keep the nodes of every other story as they were"):
            expect(_kept_apart_from(self.refreshed.stories_before, self.refreshed.stories_after, _FILL_CART)).to(equal([]))

        with it("should hold what a whole read of the same files holds, the story gone with its file"):
            expect(self.refreshed.differences).to(equal({}))
