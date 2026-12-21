"""Follow Links And Callouts In A File in a real browser, the callouts and links of a rendered page, on the Files app
served for real (files_app_browser.FilesStack).

Scenarios: open_links_in_place_in_content_viewer_story.test.md, in open-links-in-place-in-content-viewer."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it
from files_app_browser import SHOWN_MILLISECONDS, FilesStack, open_files
from space.kanban.graph_view_examples import BOARD_CODE


# Seed: a story map whose story links its scenario file, whose Given links the domain term Book to the domain model's
# Book section and Cart Line to a heading the model does not have. The model links back to the story map, and is long
# enough above and below Book that opening it at Book scrolls Book's heading to the top of its pane.
NOTES = str(Path(BOARD_CODE).with_name("notes").as_posix())


LINKED_MAP = f"{NOTES}/story-map.md"


LINKED_SCENARIOS = f"{NOTES}/add_book_to_cart_story.test.md"


LINKED_MODEL = f"{NOTES}/domain-model.md"


LINKED_FILES = {
    LINKED_MAP: "# Story Map\n\n### (S) Customer --> [Add Book To Cart](add_book_to_cart_story.test.md)\n",
    LINKED_SCENARIOS: "## Story: Add Book To Cart\n\n*Given* the Bookshop sells ++[Book](domain-model.md#book-entity)++ ++Tiny Tales++\n*And* a ++[Cart Line](domain-model.md#cartline-entity)++\n",
    LINKED_MODEL: "# Domain Model\n\nSee the [Story Map](story-map.md).\n\n" + "".join(f"Catalogue note {number}.\n\n" for number in range(1, 81)) + "#### Book <<Entity>>\n\n+ reprice(amount: Money): void\n\n#### Cart <<Aggregate Root>>\n\n" + "".join(f"Cart note {number}.\n\n" for number in range(1, 81)),
}


RENDERED_MARK = ".file-rendered .rendered-callout-mark"


def _pane(page, name: str):
    return page.locator(f'.file-pane[aria-label="{name}"]')


with description("Story: Follow Links And Callouts In A File") as self:
    with before.all:
        self.stack = FilesStack()
        for path, text in LINKED_FILES.items():
            (self.stack.project / path).parent.mkdir(parents=True, exist_ok=True)
            (self.stack.project / path).write_text(text, encoding="utf-8")

    with after.all:
        self.stack.close()

    with context("Scenario: Open a callout in place on a rendered page"):
        with before.all:
            self.page = self.stack.viewing(LINKED_MAP)
            self.story = self.page.locator(RENDERED_MARK, has_text="Add Book To Cart").first
            self.story.wait_for(timeout=SHOWN_MILLISECONDS)
            self.story.click()
            self.scenario = self.page.locator(".file-rendered .callout-section").first
            self.scenario.locator(".rendered-callout-mark", has_text="Book").first.wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the scenario file shows under the story's line, rendered as a page, headed by its file and lines"):
            shown = (self.scenario.locator(".callout-go-to").first.inner_text(), self.scenario.get_by_role("heading", level=2).inner_text())
            expect(shown).to(equal((f"{LINKED_SCENARIOS} lines 1 to 4", "Story: Add Book To Cart")))

        with it("And pressing the mark at the end of the Given's line shows the Book section of the domain model under the Given"):
            self.scenario.locator(".rendered-callout-mark", has_text="Book").first.click()
            expect(self.scenario.locator(".callout-section").get_by_role("heading", level=4).inner_text()).to(equal("Book <<Entity>>"))

        with it("And a second press on the story's mark closes what it opened"):
            self.story.click()
            expect(self.page.locator(".file-rendered .callout-section").count()).to(equal(0))

    with context("Scenario: Follow a link on a rendered page"):
        with before.all:
            self.page = self.stack.viewing(LINKED_MAP)
            self.page.locator(".file-rendered a", has_text="Add Book To Cart").click()
            self.page.locator(f'section.open-file[aria-label="{LINKED_SCENARIOS}"]').wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the Files app opens the scenario file beside the story map"):
            expect(open_files(self.page)).to(equal([LINKED_MAP, LINKED_SCENARIOS]))

    with context("Scenario: Open a linked file beside the file it is linked from"):
        with before.all:
            self.page = self.stack.viewing(LINKED_SCENARIOS)
            self.page.locator(".file-rendered a", has_text="Book").first.click()
            self.linked = _pane(self.page, "Linked file")
            self.linked.get_by_role("heading", name="Book <<Entity>>").wait_for(timeout=SHOWN_MILLISECONDS)
            self.page.wait_for_function("() => document.querySelector('.file-pane[aria-label=\"Linked file\"]').scrollTop > 0", timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the domain model opens in a pane to the right of the scenario"):
            expect(open_files(self.page)).to(equal([LINKED_SCENARIOS, LINKED_MODEL]))

        with it("And its pane is scrolled to the heading Book <<Entity>>"):
            heading_from_top = self.linked.evaluate("pane => pane.querySelector('h4').getBoundingClientRect().top - pane.getBoundingClientRect().top")
            expect(heading_from_top < 120).to(equal(True))

        with it("And scrolling the domain model leaves the scenario's pane where it is"):
            self.linked.evaluate("pane => pane.scrollTo({ top: 0 })")
            expect(_pane(self.page, "Open file").evaluate("pane => pane.scrollTop")).to(equal(0))

        with it("And pressing the domain model's own link opens the story map in the right pane in its place, no third pane opening"):
            self.linked.locator(".file-rendered a", has_text="Story Map").click()
            self.linked.locator(f'section.open-file[aria-label="{LINKED_MAP}"]').wait_for(timeout=SHOWN_MILLISECONDS)
            expect((open_files(self.page), self.page.locator(".file-pane").count())).to(equal(([LINKED_SCENARIOS, LINKED_MAP], 2)))

        with it("And closing the left pane leaves the story map the one file open"):
            self.page.get_by_role("button", name=f"Close {LINKED_SCENARIOS}, leaving {LINKED_MAP} open").click()
            self.page.locator(".file-pane").first.wait_for(state="detached", timeout=SHOWN_MILLISECONDS)
            expect(open_files(self.page)).to(equal([LINKED_MAP]))

    with context("Scenario: Say what is not there for a link to a heading or a file that is missing"):
        with before.all:
            self.page = self.stack.viewing(LINKED_SCENARIOS)
            self.missing = self.page.locator(f"{RENDERED_MARK}.callout-missing")
            self.missing.wait_for(timeout=SHOWN_MILLISECONDS)
            self.missing.click()

        with after.all:
            self.page.close()

        with it("Then the line's mark, opened, says the domain model has no heading #cartline-entity"):
            expect(self.page.locator(".file-rendered .callout-section.callout-missing").inner_text()).to(equal(f"{LINKED_MODEL} has no heading #cartline-entity"))

        with it("And pressing the link opens no file"):
            self.page.locator(".file-rendered a", has_text="Cart Line").click()
            expect(open_files(self.page)).to(equal([LINKED_SCENARIOS]))

        with it("And the source view marks the same lines, the Given's and the missing link's"):
            self.page.get_by_role("button", name="Source", exact=True).click()
            self.page.locator(".callout-mark").first.wait_for(timeout=SHOWN_MILLISECONDS)
            expect(self.page.locator(".callout-mark").count()).to(equal(2))
