"""The story files of one format moved from the folder under story_tests an epic's old path names to the folder its new
path names, a markdown file's relative links rewritten to reach what they reached from its old folder (card
c2d6d17c39bf)."""

import shutil
from pathlib import Path

from expects import be_false, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.story_folder_moved import StoryFolderMoved, links_to_moved_files
from harness.graph.file_texts import FileTexts
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# A scenarios file that links a model document above story_tests, a scenarios file of another sub-epic, and one beside it.
SCENARIOS = (
    "# Sub-epic: Fill Cart\n"
    "\n"
    "- [Repo](../../../space/repo/.context/repo-model.md#repo) — the clone.\n"
    "- [Pay](../pay/pay_story.test.md) — the sub-epic after it.\n"
    "- [Notes](notes.md) — beside it.\n"
    "- [Story](#fill-cart) — in the file.\n"
)


with description("story files moved to the folder an epic's new path names"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        self.story_tests = self.root / "story_tests"
        for file, text in (("sell/fill-cart/fill_cart_story.test.md", SCENARIOS), ("sell/fill-cart/notes.md", "notes\n")):
            (self.story_tests / file).parent.mkdir(parents=True, exist_ok=True)
            (self.story_tests / file).write_text(text, encoding="utf-8")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("moved one level deeper, under another epic's sub-epic"):
        with before.each:
            self.moved = StoryFolderMoved(self.story_tests, "sell/fill-cart", "shop/basket/fill-cart", ".md", FileTexts())
            self.pairs = self.moved.moved()

        with it("should rewrite each relative link to reach from the new folder what it reached from the old one"):
            expect((self.story_tests / "shop/basket/fill-cart/fill_cart_story.test.md").read_text(encoding="utf-8")).to(equal(SCENARIOS.replace(
                "../../../space/", "../../../../space/").replace("../pay/pay_story.test.md", "../../../sell/pay/pay_story.test.md")))

        with it("should name each link it rewrote, old target to new, by the file's new place"):
            expect(self.moved.links_rewritten).to(equal({self.story_tests / "shop/basket/fill-cart/fill_cart_story.test.md": {
                "../../../space/repo/.context/repo-model.md": "../../../../space/repo/.context/repo-model.md",
                "../pay/pay_story.test.md": "../../../sell/pay/pay_story.test.md",
            }}))

        with it("should answer each file's old and new place"):
            expect(sorted((old.relative_to(self.story_tests).as_posix(), new.relative_to(self.story_tests).as_posix()) for old, new in self.pairs)).to(equal([
                ("sell/fill-cart/fill_cart_story.test.md", "shop/basket/fill-cart/fill_cart_story.test.md"),
                ("sell/fill-cart/notes.md", "shop/basket/fill-cart/notes.md"),
            ]))

        with it("should take away the folders the move emptied"):
            expect((self.story_tests / "sell").exists()).to(be_false)

    with context("moved to a folder of the same depth"):
        with before.each:
            self.moved = StoryFolderMoved(self.story_tests, "sell/fill-cart", "shop/fill-cart", ".md", FileTexts())
            self.moved.moved()

        with it("should rewrite only the link that reached another sub-epic's folder"):
            expect(self.moved.links_rewritten).to(equal({self.story_tests / "shop/fill-cart/fill_cart_story.test.md": {"../pay/pay_story.test.md": "../../sell/pay/pay_story.test.md"}}))

    with context("its story test in TypeScript moved one level deeper (card c13e024f9ee0)"):
        with before.each:
            self.test = 'import { scenario, story } from "../../story-test";\nimport { cart } from "./cart-examples";\nimport { pay } from "../pay/pay-steps";\n'
            (self.story_tests / "sell/fill-cart/fill_cart_story.test.ts").write_text(self.test, encoding="utf-8")
            StoryFolderMoved(self.story_tests, "sell/fill-cart", "shop/basket/fill-cart", ".ts", FileTexts()).moved()

        with it("should import each module by a path reaching it from the new folder, one the move took beside it as it was"):
            expect((self.story_tests / "shop/basket/fill-cart/fill_cart_story.test.ts").read_text(encoding="utf-8")).to(equal(self.test.replace(
                '"../../story-test"', '"../../../story-test"').replace('"../pay/pay-steps"', '"../../../sell/pay/pay-steps"')))

    # Card eadf8b9128b7: the story map links each story to the file that writes its scenarios.
    with context("linked to from the story map beside story_tests"):
        with before.each:
            self.map_folder = self.story_tests.parent / ".context"
            self.links = ("### (S) Shopper --> [Add Book](../story_tests/sell/fill-cart/fill_cart_story.test.md#story-add-book)\n"
                          "### (S) Shopper --> [Pay By Card](../story_tests/sell/pay/pay_story.test.md#story-pay-by-card)\n")

        with context("that the move took to the new folder"):
            with before.each:
                StoryFolderMoved(self.story_tests, "sell/fill-cart", "shop/basket/fill-cart", ".md", FileTexts()).moved()
                self.text, self.rewritten = links_to_moved_files(self.links, self.map_folder, self.story_tests / "sell/fill-cart", self.story_tests / "shop/basket/fill-cart")

            with it("should lead each link to a moved file to its new place, its anchor kept"):
                expect(self.text.splitlines()[0]).to(equal("### (S) Shopper --> [Add Book](../story_tests/shop/basket/fill-cart/fill_cart_story.test.md#story-add-book)"))

            with it("should leave a link to a file the move left where it was"):
                expect(self.text.splitlines()[1]).to(equal("### (S) Shopper --> [Pay By Card](../story_tests/sell/pay/pay_story.test.md#story-pay-by-card)"))

            with it("should answer each target it rewrote, old to new"):
                expect(self.rewritten).to(equal({"../story_tests/sell/fill-cart/fill_cart_story.test.md": "../story_tests/shop/basket/fill-cart/fill_cart_story.test.md"}))

        with context("that no file is at the new folder for"):
            with it("should leave the link where it was"):
                expect(links_to_moved_files(self.links, self.map_folder, self.story_tests / "sell/fill-cart", self.story_tests / "shop/basket/fill-cart")[0]).to(equal(self.links))
