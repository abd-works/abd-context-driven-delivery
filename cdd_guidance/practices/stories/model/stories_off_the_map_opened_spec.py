"""The stories only story tests hold, which the story map has no story for, on a graph opened by names: the story map
and the scenarios markdown alone say which stories exist, so the Graph app's page draws none of them, and a story test
only joins a story the map holds. One drawn from a browser test alone could not be removed or renamed, since a story
test is read and never edited (card 60fba6ae794c, issue 291)."""

from typing import Any

from expects import contain, equal, expect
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


# A browser story test left in the folder of the sub-epic Pay For Books while the map holds its story Add Book under Fill
# Cart, as the board's Add Backlog Item test sat in Maintain Tickets' folder (2026-12-18, issue 291).
ASTRAY_TEST = "story_tests/sell-books/pay-for-books/add-book.story.ui.spec.ts"
ASTRAY = {
    ".context/story-map.md": "# Story Map - Bookshop\n\n# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Shopper --> Add Book\n\n## (E) Pay For Books\n\n### (S) Shopper --> Pay By Card\n",
    ADD_BOOK: FILES[ADD_BOOK],
    ASTRAY_TEST: "import { test } from '@playwright/test'\n\ntest.describe('Add Book', () => {\n  test('Add one book from the payment page', async () => {})\n})\n",
}


# A sub-epic's browser story test that writes each story of Fill Cart in a test.describe of its own, one of them Pay By
# Card, which the map holds under Pay For Books since it was moved there, as Maintain Tickets' browser test kept Nest
# Backlog Items once the map put that story under Manage Backlog (2026-12-18).
SUB_EPIC_TEST = "story_tests/sell-books/fill-cart/fill-cart.story.ui.spec.ts"
MOVED_ON_THE_MAP = {
    ".context/story-map.md": "# Story Map - Bookshop\n\n# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Shopper --> Add Book\n\n## (E) Pay For Books\n\n### (S) Shopper --> Pay By Card\n",
    ADD_BOOK: FILES[ADD_BOOK],
    SUB_EPIC_TEST: "import { test } from '@playwright/test'\n\ntest.describe('Add Book', () => {\n  test('Add one book', async () => {})\n})\n\n"
    "test.describe('Pay By Card', () => {\n  test('Pay for one book by card', async () => {})\n})\n",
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


def _names(entry: dict[str, Any]) -> list[str]:
    return [child["node"]["name"] for child in entry["children"]]


with description("a story only its story test holds, on the Graph app's page opened by names") as self:
    with before.all:
        self.page = _Page()
        self.fill_cart = _names(self.page.opened("SubEpic", "sell-books/fill-cart"))
        self.sell_books = _names(self.page.opened("Epic", "sell-books"))
        self.reading = self.page.project.graph.practices.named("stories").reading

    with after.all:
        projects_closed()

    with it("should show under the sub-epic only the stories the story map holds there"):
        expect(self.fill_cart).to(equal(["Add Book", "Empty Cart"]))

    with it("should draw no story a Python, browser or shared tier story test alone holds"):
        expect([node.name for node in self.reading.in_graph.nodes("Story")]).to(equal(["Add Book", "Empty Cart"]))

    with it("should draw no sub-epic only story tests' folders give"):
        expect(self.sell_books).to(equal(["Fill Cart"]))


with description("a browser story test left in another sub-epic's folder, on the Graph app's page opened by names") as self:
    with before.all:
        self.page = _Page(ASTRAY)
        self.page.opened("Epic", "sell-books")
        self.page.opened("SubEpic", "sell-books/fill-cart")
        self.page.opened("SubEpic", "sell-books/pay-for-books")
        self.reading = self.page.project.graph.practices.named("stories").reading

    with after.all:
        projects_closed()

    with it("should draw no second story of the name the story map holds under another sub-epic"):
        expect([node.path for node in self.reading.in_graph.nodes("Story") if node.name == "Add Book"]).to(equal(["sell-books/fill-cart/add-book"]))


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


with description("a sub-epic's browser story test writing a story the map holds under another sub-epic, on the Graph app's page opened by names") as self:
    with before.all:
        self.page = _Page(MOVED_ON_THE_MAP)
        self.page.opened("Epic", "sell-books")
        self.fill_cart = _names(self.page.opened("SubEpic", "sell-books/fill-cart"))
        self.page.opened("SubEpic", "sell-books/pay-for-books")
        self.reading = self.page.project.graph.practices.named("stories").reading

    with after.all:
        projects_closed()

    with it("should show under the sub-epic only the stories the story map holds there"):
        expect(self.fill_cart).to(equal(["Add Book"]))

    with it("should draw the moved story only where the story map holds it"):
        expect([node.path for node in self.reading.in_graph.nodes("Story") if node.name == "Pay By Card"]).to(equal(["sell-books/pay-for-books/pay-by-card"]))


with description("that browser story test read again after it changed, on the Graph app's page opened by names") as self:
    with before.all:
        self.page = _Page(MOVED_ON_THE_MAP)
        self.page.opened("Epic", "sell-books")
        self.page.opened("SubEpic", "sell-books/fill-cart")
        self.page.project.call("graph.refresh", paths=[SUB_EPIC_TEST])
        self.fill_cart = _names(self.page.opened("SubEpic", "sell-books/fill-cart"))
        self.reading = self.page.project.graph.practices.named("stories").reading

    with after.all:
        projects_closed()

    with it("should show under the sub-epic only the stories the story map holds there"):
        expect(self.fill_cart).to(equal(["Add Book"]))

    with it("should draw the moved story only where the story map holds it"):
        expect([node.path for node in self.reading.in_graph.nodes("Story") if node.name == "Pay By Card"]).to(equal(["sell-books/pay-for-books/pay-by-card"]))
