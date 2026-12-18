"""The stories only story tests hold, which the story map has no story for, on a graph opened by names: the Graph app's
page shows each under the epic its folders name once that epic is opened, reading those story tests alone, where it
showed none of them until something read their files (card 300fb6bcbc31: 54 such stories on this repository)."""

from typing import Any

from expects import be_empty, contain, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed


def _story_test(name: str) -> str:
    """A story test in Python that writes the story called name with one scenario of one step."""
    return f'from story_test import scenario, story, when\n\n# Story: {name}\nwith story("{name}"):\n    with scenario("{name} once"):\n        with when("the Shopper asks for it"):\n            pass\n'


ADD_BOOK = "story_tests/sell-books/fill-cart/add_book_story.test.md"
# A story only its story test holds, under a sub-epic the map holds.
REMOVE_BOOK = "story_tests/sell-books/fill-cart/remove-book/remove_book_story.test.py"
# A story only its story test holds, under a sub-epic only story tests give, under an epic the map holds.
PAY_BY_CARD = "story_tests/sell-books/pay-for-books/pay-by-card/pay_by_card_story.test.py"
# A story only a browser story test holds, named by its test.describe, under a sub-epic the map holds.
CHECK_OUT = "story_tests/sell-books/fill-cart/check-out/check-out.story.ui.spec.ts"
# Two stories only a shared tier file holds, each named by its @shared_stories.scenario("Story", ...).
SHARED = "story_tests/sell-books/fill-cart/keep-cart/keep-cart.story.shared.py"
FILES = {
    ".context/story-map.md": "# Story Map - Bookshop\n\n# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Shopper --> Add Book\n\n### (S) Shopper --> Empty Cart\n",
    ADD_BOOK: "# Add Book\n\n## Scenario: Add one book\n\n- Given a shopper\n- When the shopper adds a book\n- Then the cart holds one book\n",
    REMOVE_BOOK: _story_test("Remove Book"),
    PAY_BY_CARD: _story_test("Pay By Card"),
    CHECK_OUT: "import { test } from '@playwright/test'\n\ntest.describe('Check Out Cart', () => {\n  test('Check out one book', async () => {})\n})\n",
    SHARED: 'from story_tests.shared_stories import SharedStories\n\nshared_stories = SharedStories("Keep Cart")\n\n\n'
    '@shared_stories.scenario("Save Cart", "Save a cart of one book")\ndef _(s):\n    @s.when("the Shopper saves the cart")\n    def _(world):\n        pass\n\n\n'
    '@shared_stories.scenario("Restore Cart", "Restore a saved cart")\ndef _(s):\n    @s.when("the Shopper opens a saved cart")\n    def _(world):\n        pass\n',
}


# A browser story test one folder too high: in the folder of the sub-epic Gift Wrap, not in the folder of its story Gift
# Wrap, as the board's Move Ticket test was (2026-12-18).
WRAP_GIFTS = "story_tests/sell-books/gift-wrap/wrap-gifts.story.ui.spec.ts"
# What a story taken off the map left in its own folder, Gift Card: its story test with no scenario, and a shared tier
# file whose scenarios name Add Book, the story they were moved to, as Start Backlog Item's folder held (2026-12-18).
GIFT_CARD_TEST = "story_tests/sell-books/fill-cart/gift-card/gift_card_story.test.py"
GIFT_CARD_SHARED = "story_tests/sell-books/fill-cart/gift-card/gift-card.story.shared.py"
LEFT_BEHIND = {
    ".context/story-map.md": "# Story Map - Bookshop\n\n# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Shopper --> Add Book\n\n## (E) Gift Wrap\n\n### (S) Shopper --> Gift Wrap\n",
    ADD_BOOK: FILES[ADD_BOOK],
    WRAP_GIFTS: "import { test } from '@playwright/test'\n\ntest.describe('Gift Wrap', () => {\n  test('Wrap one book', async () => {})\n})\n",
    GIFT_CARD_TEST: 'from story_test import story\n\n# Story: Gift Card\nwith story("Gift Card"):\n    pass\n',
    GIFT_CARD_SHARED: 'from story_tests.shared_stories import SharedStories\n\nshared_stories = SharedStories("Gift Card")\n\n\n'
    '@shared_stories.scenario("Add Book", "Add a book as a gift")\ndef _(s):\n    @s.when("the Shopper adds a book as a gift")\n    def _(world):\n        pass\n',
}


class _Page:
    """The Graph app's page opened on the bookshop, by its names alone."""

    def __init__(self, files: dict[str, str] = FILES) -> None:
        self.project = EditedProject(files, formats=("markdown", "python", "typescript"), is_read=False)
        self.trees = {each["node"]["node_id"].split(":")[0]: each for each in self.project.call("graph.explorer_trees", filter={})}

    def opened(self, node_type: str, path: str) -> dict[str, Any]:
        """The branch of the node of node_type at path, as the page opens it."""
        return self.project.call("graph.explorer_branch", node_id=self.id_of(node_type, path), filter={})

    def id_of(self, node_type: str, path: str) -> str:
        reading = self.project.graph.practices.named("stories").reading
        return next(node.node_id for node in reading.in_graph.nodes_at_path(path) if node.type == node_type)

    def has_read(self, file: str) -> bool:
        return self.project.graph.reads.has_read(self.project.root / file)


def _names(entry: dict[str, Any]) -> list[str]:
    return [child["node"]["name"] for child in entry["children"]]


with description("a story only its story test holds, on the Graph app's page opened by names") as self:
    with before.all:
        self.page = _Page()

    with after.all:
        projects_closed()

    with it("should not be read before the epic above it is opened"):
        expect([self.page.has_read(REMOVE_BOOK), self.page.has_read(PAY_BY_CARD)]).to(equal([False, False]))

    with it("should show under the sub-epic of the map its folder names, once that sub-epic is opened"):
        expect(_names(self.page.opened("SubEpic", "sell-books/fill-cart"))).to(contain("Add Book", "Remove Book"))

    with it("should show the story a browser story test names by its describe, and those a shared tier file names by its scenarios"):
        reading = self.page.project.graph.practices.named("stories").reading
        expect([node.path for node in reading.in_graph.nodes("Story")]).to(contain("sell-books/fill-cart/check-out/check-out-cart", "sell-books/fill-cart/keep-cart/save-cart", "sell-books/fill-cart/keep-cart/restore-cart"))

    with it("should give those stories the ids a whole read gives them"):
        expect([self.page.id_of("Story", "sell-books/fill-cart/check-out/check-out-cart"), self.page.id_of("Story", "sell-books/fill-cart/keep-cart/save-cart")]).to(
            equal([f"stories:Story:{CHECK_OUT}:Check Out Cart", f"stories:Story:{SHARED}:Save Cart"])
        )

    with it("should keep the id a whole read gives it"):
        expect(self.page.id_of("Story", "sell-books/fill-cart/remove-book")).to(equal(f"stories:Story:{REMOVE_BOOK}:Remove Book"))

    with it("should leave the scenarios of the map's stories under it unread"):
        expect(self.page.has_read(ADD_BOOK)).to(equal(False))

    with it("should show the sub-epic only story tests give under the epic of the map, once that epic is opened"):
        expect(_names(self.page.opened("Epic", "sell-books"))).to(contain("Fill Cart", "Pay For Books"))

    with it("should show the story under that sub-epic once it is opened"):
        expect(_names(self.page.opened("SubEpic", "sell-books/pay-for-books"))).to(equal(["Pay By Card"]))

    with it("should hold no story twice"):
        reading = self.page.project.graph.practices.named("stories").reading
        names = [node.name for node in reading.in_graph.nodes("Story")]
        expect([name for name in names if names.count(name) > 1]).to(be_empty)


with description("story tests a story's own folder does not hold, on the Graph app's page opened by names") as self:
    with before.all:
        self.page = _Page(LEFT_BEHIND)
        self.page.opened("Epic", "sell-books")
        self.page.opened("SubEpic", "sell-books/fill-cart")
        self.page.opened("SubEpic", "sell-books/gift-wrap")
        self.reading = self.page.project.graph.practices.named("stories").reading

    with after.all:
        projects_closed()

    with it("should give a browser story test in its sub-epic's folder to the story of the sub-epic's name, not a second story"):
        expect([node.path for node in self.reading.in_graph.nodes("Story") if node.name == "Gift Wrap"]).to(equal(["sell-books/gift-wrap/gift-wrap"]))

    with it("should give the story the scenarios of that browser story test"):
        expect(_names(self.page.opened("Story", "sell-books/gift-wrap/gift-wrap"))).to(contain("Wrap one book"))

    with it("should draw no sub-epic of the folder a story taken off the map left"):
        expect([node.path for node in self.reading.in_graph.nodes("SubEpic")]).not_to(contain("sell-books/fill-cart/gift-card"))

    with it("should draw no second story for the story on the map a scenario left in that folder names"):
        expect([node.path for node in self.reading.in_graph.nodes("Story") if node.name == "Add Book"]).to(equal(["sell-books/fill-cart/add-book"]))
