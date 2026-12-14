"""Mamba spec: the map an edit to a Stories file writes back, as the Stories reading of the knowledge graph reads it
(*MapsAsRead*): the file read by itself in its format's classes, keeping the lines the graph keeps no node for, so a save
changes only what the edit changes. The Story UI asks the reading for it; no view reads a Stories file itself."""

from pathlib import Path

from expects import be_none, be_true, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.story_map import Epic, StoryMap
from cdd_guidance.practices.stories.model.whiteboard.nodes import WhiteboardStoryMap
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.rule_fixture import RuleFixture
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_STORY_MAP = """# Story Map — Bookshop

Notes above the first epic, which the graph keeps no node for.

# (E) Fill Cart
## (E) Add Books
### (S) Customer --> Add Book To Cart
"""

_SCENARIOS = """# Sub-epic: Add Books

## Story: Add Book To Cart

### Scenario: Add a first book

*Given* the Cart is empty
*When* the Customer adds Tiny Tales
*Then* the Cart holds Tiny Tales
"""

_STORY_TEST = """from story_test import given, scenario, story, when

with story("Add Book To Cart"):
    with scenario("Add a first book"):
        with given("the Cart is empty"):
            pass
"""


with description("the maps as read the Stories reading keeps") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()

    with before.all:
        self.fixture = RuleFixture(Stories, {
            ".context/story-map.md": _STORY_MAP,
            "story_tests/fill-cart/add-books/add_book_to_cart_story.test.md": _SCENARIOS,
            "story_tests/fill-cart/add-books/add-book-to-cart/add_book_to_cart_story.test.py": _STORY_TEST,
        })
        self.maps = self.fixture.practice.reading.maps_as_read
        self.root = self.fixture.root

    with context("of a markdown story map"):
        with before.all:
            self.read = self.maps.of(self.root / ".context" / "story-map.md", self.root)

        with it("should hold the map's epics"):
            expect([epic.name for epic in self.read.epics]).to(equal(["Fill Cart"]))

        with it("should keep the lines above the first epic, which an edit writes back"):
            expect("Notes above the first epic" in self.read.description_text).to(be_true)

    with context("of a scenarios file"):
        with before.all:
            self.read = self.maps.of(self.root / "story_tests/fill-cart/add-books/add_book_to_cart_story.test.md", self.root)

        with it("should keep the scenarios document it was read as"):
            expect(self.read.scenario_document is not None).to(be_true)

    with context("of a story test in code"):
        with before.all:
            self.read = self.maps.of(self.root / "story_tests/fill-cart/add-books/add-book-to-cart/add_book_to_cart_story.test.py", self.root)

        with it("should hold the test's story on its map"):
            expect([story.name for story in self.read.descendants.stories()]).to(equal(["Add Book To Cart"]))

    with context("of a story map saved as a whiteboard file"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            story_map = StoryMap()
            story_map.epics.append(Epic("Move Work On Board", 1))
            board = Path(SPEC_FOLDERS.made()) / "story-map.whiteboard"
            board.write_text(WhiteboardStoryMap().render(story_map), encoding="utf-8")
            self.read = self.maps.of(board, board.parent)

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should hold the epics the whiteboard draws"):
            expect([epic.name for epic in self.read.epics]).to(equal(["Move Work On Board"]))

    with after.each:
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
