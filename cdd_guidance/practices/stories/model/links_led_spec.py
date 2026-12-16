"""The relative links of one markdown document led to where the files and the headings they reach are now."""

from pathlib import Path

from expects import be_empty, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.links_led import FilesMoved, HeadingsMoved, anchors_followed, links_led
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_OLD, _NEW = "story_tests/sell/fill-cart", "story_tests/shop/basket/fill-cart"
_FILE = "fill_cart_story.test.md"
LINKS = (f"### (S) Shopper --> [Add Book](../{_OLD}/{_FILE}#story-add-book)\n"
         f"Its [file](../{_OLD}/{_FILE}), [here](#story-add-book).\n"
         "### (S) Shopper --> [Pay By Card](../story_tests/sell/pay/pay_story.test.md#story-add-book)\n")


# Card eadf8b9128b7: the story map links each story to the file that writes its scenarios.
with description("the links of a document in another folder") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.root = Path(SPEC_FOLDERS.made()).resolve()

    with after.all:
        self.made.remove()

    with context("to a folder that moved, its files not yet at the new place"):
        with it("should be left as they are"):
            expect(links_led(LINKS, self.root / ".context", FilesMoved(self.root / _OLD, self.root / _NEW))).to(equal((LINKS, {})))

    with context("to a folder that moved"):
        with before.all:
            (self.root / _NEW).mkdir(parents=True)
            (self.root / _NEW / _FILE).write_text("# Sub-epic: Fill Cart\n", encoding="utf-8")
            self.text, self.rewritten = links_led(LINKS, self.root / ".context", FilesMoved(self.root / _OLD, self.root / _NEW))

        with it("should lead to each file at its new place, its anchor kept, every other link as it was"):
            expect(self.text).to(equal(LINKS.replace(_OLD, _NEW)))

        with it("should name each target it rewrote, old to new"):
            expect(self.rewritten).to(equal({f"../{_OLD}/{_FILE}{anchor}": f"../{_NEW}/{_FILE}{anchor}" for anchor in ("#story-add-book", "")}))

    with context("to a heading another file holds now"):
        with it("should lead there, a link to the file itself left where it was"):
            moved = HeadingsMoved(self.root / _OLD / _FILE, self.root / _NEW / _FILE, {"story-add-book": "story-add-book-1"})
            expect(links_led(LINKS, self.root / ".context", moved)[0]).to(equal(LINKS.replace(f"{_OLD}/{_FILE}#story-add-book", f"{_NEW}/{_FILE}#story-add-book-1")))


with description("the anchors of a section that went to another file"):
    with before.all:
        self.left = "## Story: Pay\n\n#### Scenario: Pay\n\n## Story: Add\n\n### Behaviors\n\n#### Scenario: Pay\n\n## Story: Empty\n"

    with it("should be those its headings have there, one added to it there passed over"):
        now = "#### Scenario: Pay\n\n## Story: Add\n\n### Domain terms\n\n### Behaviors\n\n#### Scenario: Pay\n"
        expect(anchors_followed(self.left, 5, now, 3)).to(equal({"story-add": "story-add", "behaviors": "behaviors", "scenario-pay-1": "scenario-pay-1"}))

    with it("should be none for a heading that is not there"):
        expect(anchors_followed(self.left, 5, "## Another\n", 1)).to(be_empty)
