"""An epic or sub-epic removed from its story map takes away its own scenarios files with it: what a sub-epic's file
writes, its heading, domain terms, Examples and Backgrounds, is the sub-epic's, so a file left behind keeps drawing a
sub-epic the map no longer holds, at a path no tool finds (issue 301)."""

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, MAP, PAYING, SCENARIOS, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

CHECK_OUT = "sell-books/check-out"
CHECK_OUT_SCENARIOS = f"story_tests/{CHECK_OUT}/check_out_story.test.md"
# Check Out's own scenarios file, its heading, domain terms and Examples, beside the one story it holds.
CHECK_OUT_OWN = "---\nartifact: [story-scenarios]\n---\n\n# Sub-epic: Check Out\n\n### Domain terms\n\n- order: what the Customer pays for\n\n### Examples\n\n| card |\n| --- |\n| visa |\n"
CHECK_OUT_FILES = {CHECK_OUT_SCENARIOS: CHECK_OUT_OWN + "\n## Story: Pay For Cart\n\n#### Scenario: Pay by card\n\n*When* the Customer pays by card  \n*Then* the order is paid\n"}
RETURN_BOOKS_SCENARIOS = "story_tests/sell-books/return-books/return_books_story.test.md"
RETURN_BOOKS_FILES = {RETURN_BOOKS_SCENARIOS: "# Sub-epic: Return Books\n\n### Domain terms\n\n- return: a Book sent back\n"}
# A sub-epic's file a removal made before this fix left behind: the map holds no Gift Wrap.
GIFT_WRAP_SCENARIOS = "story_tests/sell-books/gift-wrap/gift_wrap_story.test.md"
GIFT_WRAP_FILES = {GIFT_WRAP_SCENARIOS: "# Sub-epic: Gift Wrap\n\n### Domain terms\n\n- wrap: paper round a Book\n"}


def _sub_epics(shop: Shop) -> list[str]:
    return [node.path for node in shop.graph.practices.named("stories").reading.in_graph.nodes("SubEpic")]


with description("an epic removed from its story map") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("a sub-epic whose last story was moved under another, its scenarios file still heading it"):
        with before.all:
            self.shop = Shop({**FILES, **CHECK_OUT_FILES})
            self.shop.answer("story.move_under", file=MAP, read_path=PAYING, parent={"file": MAP, "read_path": "sell-books/fill-cart"})
            self.shop.answer("epic.remove", file=MAP, read_path=CHECK_OUT)

        with it("should leave the story map"):
            expect(self.shop.text(MAP)).not_to(contain("Check Out"))

        with it("should take away its scenarios file, which held only its heading, domain terms and Examples"):
            expect(self.shop.text(CHECK_OUT_SCENARIOS)).to(equal(""))

        with it("should take away its folder, left empty"):
            expect((self.shop.root / CHECK_OUT_SCENARIOS).parent.exists()).to(equal(False))

        with it("should leave no sub-epic of it in the graph"):
            expect(_sub_epics(self.shop)).not_to(contain(CHECK_OUT))

        with it("should keep the scenarios file of a sub-epic the map still holds"):
            expect(self.shop.text(SCENARIOS)).to(contain("# Sub-epic: Fill Cart"))

    with context("a sub-epic with no story, whose scenarios file holds its heading and domain terms"):
        with before.all:
            self.shop = Shop({**FILES, **RETURN_BOOKS_FILES})
            self.shop.answer("epic.remove", file=MAP, read_path="sell-books/return-books")

        with it("should take away its scenarios file and its folder"):
            expect((self.shop.root / RETURN_BOOKS_SCENARIOS).parent.exists()).to(equal(False))

    # The leftovers removals made before the fix are taken away by the next removal, so the person's map is cleared of
    # every one at once, not only of the epic removed.
    with context("a sub-epic removed, a file of another sub-epic the map no longer holds left from an earlier removal"):
        with before.all:
            self.shop = Shop({**FILES, **RETURN_BOOKS_FILES, **GIFT_WRAP_FILES})
            self.shop.answer("epic.remove", file=MAP, read_path="sell-books/return-books")

        with it("should take away the file left from the earlier removal and its folder"):
            expect((self.shop.root / GIFT_WRAP_SCENARIOS).parent.exists()).to(equal(False))

    with context("a top epic removed, its sub-epics' scenarios files emptied of their stories"):
        with before.all:
            sold = FILES[MAP].replace("# (E) Sell Books", "# (E) Sell Gifts\n\n## (E) Wrap Gifts\n\n# (E) Sell Books")
            self.wrap = "story_tests/sell-gifts/wrap-gifts/wrap_gifts_story.test.md"
            self.shop = Shop({**FILES, MAP: sold, self.wrap: "# Sub-epic: Wrap Gifts\n\n### Domain terms\n\n- gift: a Book wrapped\n"})
            self.shop.answer("epic.remove", file=MAP, read_path="sell-gifts")

        with it("should take away the folder of the epic, left empty"):
            expect((self.shop.root / "story_tests/sell-gifts").exists()).to(equal(False))

        with it("should leave the other epics' scenarios files as they were"):
            expect([file for file in (SCENARIOS,) if not self.shop.text(file)]).to(be_empty)
