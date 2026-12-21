"""Edit Node In Practice Explorer in a real browser, on the master app served for real (guidance_page_browser.GuidancePageStack):
the scenarios whose When is a press, a drag or a drop on an entry of the Knowledge Graph's tree. Each runs on graph-fixes'
checkout holding the Bookshop's story map and scenarios (edited_bookshop.py), each scenario on a page of its own after
the files are written again. What the chat is told of a hand edit or a failed write is proven by the Python story test
beside this file, which makes the same calls the page's server makes.

Scenarios: edit_nodes_in_practice_windows_story.test.md in the folder above."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import be_below, contain, equal, expect
from guidance_page_browser import GRAPH_READ_MILLISECONDS, GuidancePageStack
from mamba import after, before, context, description, it
from playwright.sync_api import Locator, Page

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, MAP, SCENARIOS


def _written(stack: GuidancePageStack) -> None:
    """The Bookshop's story map and scenarios, as graph-fixes' checkout holds them before each scenario."""
    for file in (MAP, SCENARIOS):
        path = stack.worktree / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(FILES[file], encoding="utf-8")


def _opened(stack: GuidancePageStack) -> Page:
    """A page on graph-fixes' checkout, with every entry of the Stories tree down to the scenarios opened."""
    _written(stack)
    page = stack.open()
    page.locator(".tree li").first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
    # The tree follows the panel's choice of files: Changes holds only the stories of the scenarios file, All files the whole map.
    # A press on the choice already shown goes back to Session files, so a page opened with All files chosen keeps it.
    every = page.get_by_role("button", name="All files", exact=True)
    if every.get_attribute("aria-pressed") != "true":
        every.click()
    for name in ("stories", "Sell Books", "Fill Cart", "Check Out", "Add Book To Cart"):
        closed = page.get_by_role("button", name=f"Expand {name}", exact=True)
        closed.first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
        closed.first.click()
        if name == "Sell Books":
            # The tree reads again for All files; Check Out is there once that read ends.
            page.locator(".tree .node-name", has_text="Check Out").first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
    # The tree reads once more when the files are written again; a drag begun in the middle of that read lands on nothing.
    page.wait_for_timeout(1500)
    return page


def _entry(page: Page, name: str) -> Locator:
    """The tree's entry whose own row names name."""
    return page.locator(f'.tree li:has(> .tree-row .node-name:text-is("{name}"), > section > .tree-row .node-name:text-is("{name}"))').last


def _row(page: Page, name: str) -> Locator:
    return _entry(page, name).locator("> .tree-row, > section > .tree-row")


def _under(page: Page, name: str) -> list[str]:
    """The names of the entries drawn right under the entry called name."""
    return _entry(page, name).locator("> ul > li > .tree-row .node-name, > ul > li > section > .tree-row .node-name").all_inner_texts()


with description("Story: Edit Node In Practice Explorer") as self:
    with before.all:
        self.stack = GuidancePageStack()

    with after.all:
        if getattr(self, "stack", None) is not None:
            self.stack.close()

    with context("Scenario: A node renamed in the Node Editor is renamed in every pane and format"):
        with before.all:
            # Given the Knowledge Graph Explorer shows the epic Sell Books
            self.page = _opened(self.stack)
            # When the Person opens Sell Books in the Node Editor with the pencil on its entry in the Knowledge Graph
            # Explorer, and renames it to Sell Books Online there
            _row(self.page, "Sell Books").locator('[data-testid="node-edit"]').click()
            name = self.page.get_by_role("textbox", name="Rename", exact=True)
            name.fill("Sell Books Online")
            started = self.page.evaluate("performance.now()")
            name.press("Enter")
            _row(self.page, "Sell Books Online").wait_for()
            self.seconds = (self.page.evaluate("performance.now()") - started) / 1000

        with it("should show the epic Sell Books Online within one second of the rename"):
            expect(self.seconds).to(be_below(1.0))

        with it("should hold Sell Books Online in the story map in place of Sell Books"):
            expect((self.stack.worktree / MAP).read_text(encoding="utf-8")).to(contain("# (E) Sell Books Online\n"))

    with context("Scenario: A node dragged before a sibling moves there"):
        with before.all:
            # Given the sub-epic Fill Cart holds the stories Add Book To Cart then Change Quantity
            self.page = _opened(self.stack)
            self.before = _under(self.page, "Fill Cart")[:2]
            # When the Person drags Change Quantity before Add Book To Cart in the Knowledge Graph Explorer
            _row(self.page, "Change Quantity").drag_to(_row(self.page, "Add Book To Cart"))
            self.page.wait_for_function("() => document.querySelector('.tree')?.textContent.indexOf('Change Quantity') < document.querySelector('.tree')?.textContent.indexOf('Add Book To Cart')")

        with it("should list Change Quantity first under Fill Cart"):
            expect((self.before, _under(self.page, "Fill Cart")[:2])).to(equal((["Add Book To Cart", "Change Quantity"], ["Change Quantity", "Add Book To Cart"])))

        with it("should hold Change Quantity before Add Book To Cart in the story map"):
            text = (self.stack.worktree / MAP).read_text(encoding="utf-8")
            expect(text.index("Change Quantity")).to(be_below(text.index("Add Book To Cart")))

    with context("Scenario: A node dropped on another parent moves under it"):
        with before.all:
            # Given the sub-epics Fill Cart and Check Out, with Change Quantity under Fill Cart
            self.page = _opened(self.stack)
            # When the Person drops Change Quantity on Check Out in the Knowledge Graph Explorer
            _row(self.page, "Change Quantity").drag_to(_row(self.page, "Check Out"))
            _entry(self.page, "Check Out").locator(".node-name", has_text="Change Quantity").wait_for()

        with it("should show Change Quantity under Check Out"):
            expect(_under(self.page, "Check Out")).to(contain("Change Quantity"))

        with it("should not show Change Quantity under Fill Cart"):
            expect(_under(self.page, "Fill Cart")).not_to(contain("Change Quantity"))

    with context("Scenario: A node removed goes with every node under it"):
        with before.all:
            # Given the story Add Book To Cart holds the scenario Add one book with its steps, in its scenarios file (this checkout holds no story test of it)
            self.page = _opened(self.stack)
            # When the Person removes Add one book from its entry in the Knowledge Graph Explorer, and says yes when asked
            self.page.once("dialog", lambda dialog: dialog.accept())
            _row(self.page, "Add one book").locator('[data-testid="node-remove"]').click()
            self.page.locator(".tree .node-name", has_text="Add one book").wait_for(state="detached")

        with it("should show neither Add one book nor its steps"):
            names = self.page.locator(".tree .node-name").all_inner_texts()
            expect([name for name in names if name in ("Add one book", "when the Customer adds Tiny Tales")]).to(equal([]))

        with it("should leave them out of the scenarios file of Add Book To Cart"):
            expect((self.stack.worktree / SCENARIOS).read_text(encoding="utf-8")).not_to(contain("Scenario: Add one book"))
