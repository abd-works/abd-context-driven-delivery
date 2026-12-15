"""A refresh of a story test whose story the story map does not hold reads that story again alone: from the files of the
stories only story tests hold under the same top epic, put back under the epics its folders name, each epic above it
counted again. Each refresh leaves the graph a whole read of the same files leaves, the parts of each epic in order."""

from pathlib import Path

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.bookshop_project import BookshopWorkingCopy, map_parts_in_order
from harness.graph.spec_support import graph_state, state_differences


def _story_test(*stories: str, step: str = "the Customer asks for it") -> str:
    """A story test in Python that writes each of stories with one scenario of one step."""
    written = [f'\n# Story: {name}\nwith story("{name}"):\n    with scenario("{name} once"):\n        with when("{step}"):\n            pass\n' for name in stories]
    return "from story_test import scenario, story, when\n" + "\n".join(written)


# Two stories of a sub-epic only story tests give, under an epic the map gives only stories.
_TAKE_BACK = "story_tests/fulfil-order/handle-returns/take-book-back/take_book_back_story.test.py"
_REFUND = "story_tests/fulfil-order/handle-returns/refund-customer/refund_customer_story.test.py"
# A story only its story test holds, under a sub-epic the map holds.
_GIFT_CARD = "story_tests/check-out/place-order/pay-by-gift-card/pay_by_gift_card_story.test.py"
# The same story written in TypeScript too, which the graph holds as a story of its own.
_GIFT_CARD_IN_TYPESCRIPT = "story_tests/check-out/place-order/pay-by-gift-card/pay_by_gift_card_story.test.ts"
_TYPESCRIPT_STORY_TEST = """import {{ scenario, story, when }} from '../../../story-test'

// Story: Pay By Gift Card
story('Pay By Gift Card', () => {{
  scenario('Pay By Gift Card once', () => {{
    when('{step}', () => {{}})
  }})
}})
"""
_SUBMIT_ORDERS = "story_tests/check-out/place-order/submit-orders/submit_orders_story.test.py"
# A story test that writes a story of the map and one the map does not hold.
_SHARED = "story_tests/fill-cart/review-cart/review_cart_story.test.py"
# The one story of a top epic only its story test gives.
_OPEN_SHOP = "story_tests/run-shop/open-the-shop/open-shop/open_shop_story.test.py"
_WRITTEN = {
    _TAKE_BACK: _story_test("Take Book Back"),
    _REFUND: _story_test("Refund Customer"),
    _GIFT_CARD: _story_test("Pay By Gift Card"),
    _SHARED: _story_test("View Cart", "Share Cart"),
    _OPEN_SHOP: _story_test("Open Shop"),
}


def _bookshop(written: dict[str, str]) -> BookshopWorkingCopy:
    """The Bookshop with the story tests written in it before its graph reads it whole."""
    return BookshopWorkingCopy(written=written)


class _Refreshed:
    """One change of the Bookshop's files, refreshed by the names of the files changed alone: the story files Stories
    read for it, and where its part of the graph differs from a whole read of the same files, in what it holds and in the order of
    each epic's parts. A file changed to None is deleted."""

    def __init__(self, project: BookshopWorkingCopy, **changed) -> None:
        self._project = project
        files = {Path(file): text for file, text in changed["files"].items()}
        for file, text in files.items():
            path = project.root / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.unlink() if text is None else path.write_text(text, encoding="utf-8")
        reading = project.graph.practices.named("stories").reading
        read = reading.read_with([(project.root / file).resolve() for file in files])
        self.read = sorted(Path(found).resolve().relative_to(project.root).as_posix() for found in read)
        project.graph.refresh([file.as_posix() for file in files])
        whole = project.read_whole()
        self.differences = state_differences(graph_state(project.graph), graph_state(whole)).get("stories", {})
        parts, parts_read_whole = map_parts_in_order(project.graph), map_parts_in_order(whole)
        self.out_of_order = {epic: held for epic, held in parts.items() if held != parts_read_whole.get(epic)}

    def child_count_of(self, epic: str) -> int:
        """How many parts the graph counts under epic."""
        return next(node.get_fact("child_count") for kind in ("Epic", "SubEpic") for node in self._project.node_named(kind, epic))


# Card 277f7e1f10eb: the refresh read every story file again, 18.9 to 20.8 s on this repository.
with description("a Bookshop working copy with stories only story tests hold") as self:
    with before.all:
        self.project = _bookshop(_WRITTEN)

    with after.all:
        self.project = None

    with context("with a step of one of them reworded, under a sub-epic the map holds"):
        with before.all:
            self.refreshed = _Refreshed(self.project, files={_GIFT_CARD: _story_test("Pay By Gift Card", step="the Customer pays by gift card")})

        with it("should read that story test alone"):
            expect(self.refreshed.read).to(equal([_GIFT_CARD]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

        with it("should keep each epic's parts in the order a whole read gives them"):
            expect(self.refreshed.out_of_order).to(equal({}))

    with context("with a step reworded of one under a sub-epic only story tests give"):
        with before.all:
            self.refreshed = _Refreshed(self.project, files={_TAKE_BACK: _story_test("Take Book Back", step="the Customer returns the Book")})

        with it("should read the story tests of that sub-epic alone"):
            expect(self.refreshed.read).to(equal([_REFUND, _TAKE_BACK]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

        with it("should keep each epic's parts in the order a whole read gives them"):
            expect(self.refreshed.out_of_order).to(equal({}))

    with context("with a step reworded of a story of the map whose story test writes one of them too"):
        with before.all:
            self.refreshed = _Refreshed(self.project, files={_SHARED: _story_test("View Cart", "Share Cart", step="the Customer opens the Cart")})

        with it("should read that story test alone"):
            expect(self.refreshed.read).to(equal([_SHARED]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

        with it("should keep each epic's parts in the order a whole read gives them"):
            expect(self.refreshed.out_of_order).to(equal({}))

    with context("with a step reworded of one under a top epic only its story test gives"):
        with before.all:
            self.refreshed = _Refreshed(self.project, files={_OPEN_SHOP: _story_test("Open Shop", step="the Shop Clerk opens the shop")})

        with it("should read that story test alone"):
            expect(self.refreshed.read).to(equal([_OPEN_SHOP]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

        with it("should keep each epic's parts in the order a whole read gives them"):
            expect(self.refreshed.out_of_order).to(equal({}))

    with context("with one of them renamed to nearly the name of a story of its sub-epic on the map"):
        with before.all:
            self.refreshed = _Refreshed(self.project, files={_GIFT_CARD: None, _SUBMIT_ORDERS: _story_test("Submit Orders")})

        with it("should hold what a whole read of the same files holds, the two names found near"):
            expect(self.refreshed.differences).to(equal({}))

        with it("should keep each epic's parts in the order a whole read gives them"):
            expect(self.refreshed.out_of_order).to(equal({}))

    with context("with one more written in a new story test"):
        with before.all:
            added = "story_tests/fulfil-order/handle-returns/inspect-book/inspect_book_story.test.py"
            self.refreshed = _Refreshed(self.project, files={added: _story_test("Inspect Book")})

        with it("should read no story test but those of its sub-epic"):
            expect([file for file in self.refreshed.read if "/handle-returns/" not in file]).to(equal([]))

        with it("should count it among its sub-epic's stories"):
            expect(self.refreshed.child_count_of("Handle Returns")).to(equal(3))

        with it("should hold what a whole read of the same files holds"):
            expect(self.refreshed.differences).to(equal({}))

        with it("should keep each epic's parts in the order a whole read gives them"):
            expect(self.refreshed.out_of_order).to(equal({}))

    with context("with the story test of one under a sub-epic of the map deleted"):
        with before.all:
            self.refreshed = _Refreshed(self.project, files={_SUBMIT_ORDERS: None})

        with it("should hold what a whole read of the same files holds, its sub-epic counted without it"):
            expect(self.refreshed.differences).to(equal({}))

        with it("should keep each epic's parts in the order a whole read gives them"):
            expect(self.refreshed.out_of_order).to(equal({}))

    with context("with the story test of a top epic only it gives deleted"):
        with before.all:
            self.refreshed = _Refreshed(self.project, files={_OPEN_SHOP: None})

        with it("should hold what a whole read of the same files holds, the epic gone with it"):
            expect(self.refreshed.differences).to(equal({}))


# Card 277f7e1f10eb: on this repository the second of two story tests that write one such story was read as the first.
with description("a Bookshop working copy where two story tests write one story the map does not hold") as self:
    with before.all:
        self.project = _bookshop({_GIFT_CARD: _story_test("Pay By Gift Card"), _GIFT_CARD_IN_TYPESCRIPT: _TYPESCRIPT_STORY_TEST.format(step="the Customer asks for it")})

    with after.all:
        self.project = None

    with context("with a step reworded in one of the two"):
        with before.all:
            self.refreshed = _Refreshed(self.project, files={_GIFT_CARD_IN_TYPESCRIPT: _TYPESCRIPT_STORY_TEST.format(step="the Customer pays by gift card")})

        with it("should hold what a whole read of the same files holds, the story of each story test found near the other"):
            expect(self.refreshed.differences).to(equal({}))

        with it("should keep each epic's parts in the order a whole read gives them"):
            expect(self.refreshed.out_of_order).to(equal({}))




# Card 277f7e1f10eb: a graph held such a sub-epic once, and each edit that refreshed a story test failed on it.
with description("a Bookshop graph that holds a sub-epic only story tests give under no epic") as self:
    with before.all:
        self.project = _bookshop({_TAKE_BACK: _story_test("Take Book Back"), _REFUND: _story_test("Refund Customer")})
        practices = self.project.graph.practices
        [sub_epic] = self.project.node_named("SubEpic", "Handle Returns")
        practices.part_of(sub_epic.practice).edge_index.drop_touching_where({id(sub_epic)}, lambda edge: edge.child is sub_epic)
        self.read = practices.named("stories").reading.read_with([(self.project.root / _TAKE_BACK).resolve()])

    with after.all:
        self.project = None

    with it("should read the story tests of that sub-epic together"):
        expect([path.relative_to(self.project.root).as_posix() for path in self.read]).to(equal([_REFUND, _TAKE_BACK]))


_STORY_MAP = Path(__file__).parent / "fixtures/bookshop/.context/story-map.md"
# A scenarios file under the heading of a sub-epic whose name the map writes with a comma its folder leaves out.
_REVIEW_HEADED = "story_tests/fill-cart/review-cart/review_cart_story.test.md"
_REVIEW_HEADED_TEXT = "# Sub-epic: Review, Cart\n\n## Story: View Cart\n\n### Scenario: View the Cart\n\n*When* the Customer opens the Cart\n"


# Card 277f7e1f10eb: on this repository the sub-epic "Build, Expand, Rearrange And Plan Story Map" and the one its
# folder's story tests give have one path, and a refresh gave both the heading a whole read gives the map's alone.
with description("a Bookshop working copy whose story tests give a sub-epic at the path of one the map holds") as self:
    with before.all:
        map_text = _STORY_MAP.read_text(encoding="utf-8").replace("## (E) Review Cart", "## (E) Review, Cart")
        self.project = _bookshop({".context/story-map.md": map_text, _SHARED: _story_test("Share Cart"), _REVIEW_HEADED: _REVIEW_HEADED_TEXT})

    with after.all:
        self.project = None

    with context("with a step reworded in the scenarios file written under the heading of the map's sub-epic"):
        with before.all:
            self.refreshed = _Refreshed(self.project, files={_REVIEW_HEADED: _REVIEW_HEADED_TEXT.replace("opens", "looks at")})

        with it("should hold what a whole read of the same files holds, the heading on the map's sub-epic alone"):
            expect(self.refreshed.differences).to(equal({}))


with description("a Bookshop working copy whose epic holds one sub-epic, which only a story test gives") as self:
    with before.all:
        self.project = _bookshop({_TAKE_BACK: _story_test("Take Book Back")})

    with after.all:
        self.project = None

    with context("with that story test deleted"):
        with before.all:
            self.refreshed = _Refreshed(self.project, files={_TAKE_BACK: None})

        with it("should hold what a whole read of the same files holds, the epic sized by its stories alone"):
            expect(self.refreshed.differences).to(equal({}))

    with context("with that story test written again"):
        with before.all:
            self.refreshed = _Refreshed(self.project, files={_TAKE_BACK: _story_test("Take Book Back")})

        with it("should read that story test alone"):
            expect(self.refreshed.read).to(equal([_TAKE_BACK]))

        with it("should hold what a whole read of the same files holds, the epic sized by its sub-epic"):
            expect(self.refreshed.differences).to(equal({}))

        with it("should keep the sub-epic before the epic's stories, as a whole read does"):
            expect(self.refreshed.out_of_order).to(equal({}))

        with it("should hold the story among the parts of its sub-epic"):
            held = self.project.node_named("Epic", "Fulfil Order")[0]
            expect([epic.name for epic in held.epics]).to(contain("Handle Returns"))
