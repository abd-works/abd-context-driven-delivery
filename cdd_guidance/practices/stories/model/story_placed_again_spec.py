"""A story renamed, moved or taken off the story map by hand is read again from its own files alone, and from the story
tests at the path of a story the map adds; a story only a story test holds is drawn nowhere once a map holds stories
(issue 291), so its story test is not read with them: every other story keeps the scenarios the graph holds for it, and the
graph holds what a whole read of the same files holds. Every story file was read again for the one story, 163 files and
17.2 to 17.7 s on this repository (card 55f0218e9885). ``story_placed_again_heavy_spec`` holds the time it takes."""

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.bookshop_project import BookshopWorkingCopy, StoryFilesRead, map_parts_in_order
from harness.graph.spec_support import graph_state, state_differences

_STORY_MAP = ".context/story-map.md"
_ADD_BOOK = "story_tests/fill-cart/add-books/add_book_to_cart_story.test.md"
_AUTHORIZE = "story_tests/check-out/place-order/authorize-payment/authorize_payment_story.test.py"
_SUBMIT = "story_tests/check-out/place-order/submit-order/submit_order_story.test.py"
# A story only its story test holds, beside Submit Order under the sub-epic Place Order.
_GIFT_CARD = "story_tests/check-out/place-order/pay-by-gift-card/pay_by_gift_card_story.test.py"
# Two stories of a sub-epic only story tests give, under an epic the map gives only stories.
_TAKE_BACK = "story_tests/fulfil-order/handle-returns/take-book-back/take_book_back_story.test.py"
_REFUND = "story_tests/fulfil-order/handle-returns/refund-customer/refund_customer_story.test.py"
# A story of the map and one the map does not hold, written in one story test.
_REVIEW = "story_tests/fill-cart/review-cart/review_cart_story.test.py"


def _story_test(*stories: str) -> str:
    """A story test in Python that writes each of stories with one scenario of one step."""
    written = [f'\n# Story: {name}\nwith story("{name}"):\n    with scenario("{name} once"):\n        with when("the Customer asks for it"):\n            pass\n' for name in stories]
    return "from story_test import scenario, story, when\n" + "\n".join(written)


_WRITTEN = {
    _GIFT_CARD: _story_test("Pay By Gift Card"),
    _TAKE_BACK: _story_test("Take Book Back"),
    _REFUND: _story_test("Refund Customer"),
    _REVIEW: _story_test("View Cart", "Share Cart"),
    "story_tests/browse-books/filter_books_story.test.md": "## Story: Filter Books\n\nBy price, which no scenario says yet.\n",
}


class _PlacedAgain:
    """One edit of the Bookshop's story map by hand, each text of changed put in place of another, and the map refreshed:
    the story files read for it, and where the graph differs from a whole read of the same files, in what it holds and
    in the order of each epic's parts."""

    def __init__(self, project: BookshopWorkingCopy, changed: dict[str, str]) -> None:
        path = project.root / _STORY_MAP
        text = path.read_text(encoding="utf-8")
        for old, new in changed.items():
            assert text.count(old) == 1, f"The story map holds {old!r} {text.count(old)} times"
            text = text.replace(old, new)
        path.write_text(text, encoding="utf-8")
        with StoryFilesRead(project) as read:
            project.graph.refresh([_STORY_MAP])
        self.read = sorted(read.files)
        whole = project.read_whole()
        self.differences = state_differences(graph_state(project.graph), graph_state(whole))
        parts, parts_read_whole = map_parts_in_order(project.graph), map_parts_in_order(whole)
        self.out_of_order = {epic: (held, parts_read_whole.get(epic)) for epic, held in parts.items() if held != parts_read_whole.get(epic)}


with description("a Bookshop working copy whose story map places a story again by hand") as self:
    with before.all:
        self.project = BookshopWorkingCopy(written=_WRITTEN)

    with after.all:
        self.project = None

    with context("with a story renamed whose scenarios file it links"):
        with before.all:
            self.placed = _PlacedAgain(self.project, {"[Add Book To Cart]": "[Put Book In Cart]"})

        with it("should read that scenarios file alone"):
            expect(self.placed.read).to(equal([_ADD_BOOK]))

        with it("should hold what a whole read of the same files holds"):
            expect((self.placed.differences, self.placed.out_of_order)).to(equal(({}, {})))

    with context("with a story renamed whose story test keeps its old name"):
        with before.all:
            self.placed = _PlacedAgain(self.project, {"Customer --> Submit Order": "Customer --> Send Order"})

        with it("should read its story test alone, not the one beside it the map does not hold"):
            expect(self.placed.read).to(equal([_SUBMIT]))

        with it("should hold what a whole read of the same files holds"):
            expect((self.placed.differences, self.placed.out_of_order)).to(equal(({}, {})))

    with context("with that story given its old name back"):
        with before.all:
            self.placed = _PlacedAgain(self.project, {"Customer --> Send Order": "Customer --> Submit Order"})

        with it("should read its story test again, which holds the story at the path the map gives it back"):
            expect(self.placed.read).to(equal([_SUBMIT]))

        with it("should hold what a whole read of the same files holds"):
            expect((self.placed.differences, self.placed.out_of_order)).to(equal(({}, {})))

    with context("with a story moved under another sub-epic"):
        with before.all:
            self.placed = _PlacedAgain(self.project, {"### (S) Customer --> View Cart\n": "", "## (E) Review Cart\n": "### (S) Customer --> View Cart\n\n## (E) Review Cart\n"})

        with it("should read the story test it shares with a story the map does not hold"):
            expect(self.placed.read).to(equal([_REVIEW]))

        with it("should hold what a whole read of the same files holds"):
            expect((self.placed.differences, self.placed.out_of_order)).to(equal(({}, {})))

    with context("with a story no story file writes renamed"):
        with before.all:
            self.placed = _PlacedAgain(self.project, {"Shop Clerk --> Add Book\n": "Shop Clerk --> List Book\n"})

        with it("should read no story file"):
            expect(self.placed.read).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect((self.placed.differences, self.placed.out_of_order)).to(equal(({}, {})))

    with context("with a story added that only a story test held, in a sub-epic of its own"):
        with before.all:
            self.placed = _PlacedAgain(self.project, {"## (S) Customer --> Track Shipment\n": "## (S) Customer --> Track Shipment\n\n## (E) Handle Returns\n\n### (S) Customer --> Take Book Back\n"})

        with it("should read the story test of the story added alone, not the one beside it the map does not hold"):
            expect(self.placed.read).to(equal([_TAKE_BACK]))

        with it("should hold what a whole read of the same files holds"):
            expect((self.placed.differences, self.placed.out_of_order)).to(equal(({}, {})))

    with context("with a sub-epic renamed over a story only a story test holds"):
        with before.all:
            self.placed = _PlacedAgain(self.project, {"## (E) Place Order": "## (E) Order Books"})

        with it("should read the story tests of the stories the map holds in that sub-epic"):
            expect(self.placed.read).to(equal([_AUTHORIZE, _SUBMIT]))

        with it("should hold what a whole read of the same files holds"):
            expect((self.placed.differences, self.placed.out_of_order)).to(equal(({}, {})))

    with context("with a story taken off the map"):
        with before.all:
            self.placed = _PlacedAgain(self.project, {"### (S:system) Payment Provider --> Authorize Payment\n": ""})

        with it("should read no story file, its story test now joining no story of the map"):
            expect(self.placed.read).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect((self.placed.differences, self.placed.out_of_order)).to(equal(({}, {})))
