"""A story a scenarios file specifies that the story map does not hold, read with the map: placed under the epic or
sub-epic the file's folders under ``story_tests`` name, marked as not on the story map, and left out when the map is
written, since only the scenarios file writes it (issue 296, the person's choice A, 2026-12-19)."""

import shutil
import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.model.story_map import NOT_ON_STORY_MAP

_MAP = "# (E) Sell Books\n\n## (E) Take Orders\n\n### (S) Customer --> Place Order\n\n### (S) Customer --> Pay Order\n"
_GIFT = "# Sub-epic: Take Orders\n\n## Story: Gift Order\n\n#### Scenario: Gift an order\n\n*When* the Customer gifts the order\n"
_SHIP = "# Sub-epic: Ship Orders\n\n## Story: Ship Order\n\n#### Scenario: Ship an order\n\n*When* the order ships\n"
_ELSEWHERE = "## Story: Lend Book\n\n#### Scenario: Lend a book\n\n*When* the Customer lends a book\n"


def _project(files: dict[str, str]) -> Path:
    root = Path(tempfile.mkdtemp(prefix="off-the-map-"))
    for file, text in files.items():
        (root / file).parent.mkdir(parents=True, exist_ok=True)
        (root / file).write_text(text, encoding="utf-8")
    return root


def _stories(story_map: MarkdownStoryMap) -> list[tuple[str, str, bool]]:
    return [(story.name, story.path_by(None), bool(story.get_fact(NOT_ON_STORY_MAP))) for story in story_map.descendants.stories()]


with description("a story a scenarios file specifies that the story map does not hold") as self:
    with before.all:
        self.root = _project({
            ".context/story-map.md": _MAP,
            "story_tests/sell-books/take-orders/take_orders_story.test.md": _GIFT,
            "story_tests/sell-books/ship-orders/ship_orders_story.test.md": _SHIP,
            "story_tests/lend-books/lend_books_story.test.md": _ELSEWHERE,
        })
        self.read = MarkdownStoryMap().read_folder(self.root, self.root)

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("read with the map"):
        with it("should be placed under the sub-epic its file's folders name, or the nearest epic above them the map holds, marked as off the map"):
            expect(_stories(self.read)).to(equal([
                ("Ship Order", "sell-books/ship-order", True),
                ("Place Order", "sell-books/take-orders/place-order", False),
                ("Pay Order", "sell-books/take-orders/pay-order", False),
                ("Gift Order", "sell-books/take-orders/gift-order", True),
            ]))

        with it("should be kept under no epic when its file's folders name none the map holds"):
            expect([(story.name, story.path_by(None)) for story in self.read.unplaced_stories]).to(equal([("Lend Book", "lend-book")]))

    with context("once the map is written"):
        with it("should be left out, the map written as it was read"):
            expect(MarkdownStoryMap().render(self.read).rstrip("\n")).to(equal(_MAP.rstrip("\n")))
