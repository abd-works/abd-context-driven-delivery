"""Show File Explorer And Content Viewer As Panes in a real browser, on the master app served for real
(guidance_page_browser.GuidancePageStack), step for step as the walk of 2026-12-19 drove it
(.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/show-file-explorer-and-content-viewer-as-panes/),
with the same checks. The walk used this repository's stories in place of the Bookshop's; here graph-fixes' story map
links its story Add Book to a scenarios file of two scenarios, and the checkout holds one code file (SEED), so each
scenario has the nodes, callout and formats it needs. A scenario the walk did not walk is pending, with its reason first.

Scenarios: show_every_ui_as_a_pane_story.test.md in the folder above."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from guidance_page_browser import GRAPH_READ_MILLISECONDS, GuidancePageStack, epics_shown, panes_shown, turn_panes
from guidance_page_project import EPICS, GRAPH_FIXES, STORY_MAP
from mamba import _context, after, before, context, description, it
from playwright.sync_api import TimeoutError as PlaywrightTimeout

SCENARIOS_FILE = "story_tests/fix-graph/fill-cart/fill_cart_story.test.md"
CODE_FILE = "cart/cart.py"
FIRST, SECOND = "Add one book", "Add a second book"
SEED = {
    STORY_MAP: f"""# (E) Fix Graph

## (E) Fill Cart

### (S) Customer --> [Add Book](../{SCENARIOS_FILE}#story-add-book)

### (S) Customer --> Remove Book

## (E) Pay

### (S) Customer --> Pay By Card
""",
    SCENARIOS_FILE: f"""# Epic: Fill Cart

Evidence the domain terms come from, long enough that the file is taller than the Content Viewer, so opening it at a
scenario scrolls:

- term 1: a word of the bookshop's domain, as its owner uses it
- term 2: a word of the bookshop's domain, as its owner uses it
- term 3: a word of the bookshop's domain, as its owner uses it
- term 4: a word of the bookshop's domain, as its owner uses it
- term 5: a word of the bookshop's domain, as its owner uses it
- term 6: a word of the bookshop's domain, as its owner uses it
- term 7: a word of the bookshop's domain, as its owner uses it
- term 8: a word of the bookshop's domain, as its owner uses it
- term 9: a word of the bookshop's domain, as its owner uses it
- term 10: a word of the bookshop's domain, as its owner uses it
- term 11: a word of the bookshop's domain, as its owner uses it
- term 12: a word of the bookshop's domain, as its owner uses it
- term 13: a word of the bookshop's domain, as its owner uses it
- term 14: a word of the bookshop's domain, as its owner uses it
- term 15: a word of the bookshop's domain, as its owner uses it
- term 16: a word of the bookshop's domain, as its owner uses it
- term 17: a word of the bookshop's domain, as its owner uses it
- term 18: a word of the bookshop's domain, as its owner uses it
- term 19: a word of the bookshop's domain, as its owner uses it
- term 20: a word of the bookshop's domain, as its owner uses it
- term 21: a word of the bookshop's domain, as its owner uses it
- term 22: a word of the bookshop's domain, as its owner uses it
- term 23: a word of the bookshop's domain, as its owner uses it
- term 24: a word of the bookshop's domain, as its owner uses it
- term 25: a word of the bookshop's domain, as its owner uses it
- term 26: a word of the bookshop's domain, as its owner uses it
- term 27: a word of the bookshop's domain, as its owner uses it
- term 28: a word of the bookshop's domain, as its owner uses it
- term 29: a word of the bookshop's domain, as its owner uses it
- term 30: a word of the bookshop's domain, as its owner uses it
- term 31: a word of the bookshop's domain, as its owner uses it
- term 32: a word of the bookshop's domain, as its owner uses it
- term 33: a word of the bookshop's domain, as its owner uses it
- term 34: a word of the bookshop's domain, as its owner uses it
- term 35: a word of the bookshop's domain, as its owner uses it
- term 36: a word of the bookshop's domain, as its owner uses it
- term 37: a word of the bookshop's domain, as its owner uses it
- term 38: a word of the bookshop's domain, as its owner uses it
- term 39: a word of the bookshop's domain, as its owner uses it
- term 40: a word of the bookshop's domain, as its owner uses it
- term 41: a word of the bookshop's domain, as its owner uses it
- term 42: a word of the bookshop's domain, as its owner uses it
- term 43: a word of the bookshop's domain, as its owner uses it
- term 44: a word of the bookshop's domain, as its owner uses it
- term 45: a word of the bookshop's domain, as its owner uses it
- term 46: a word of the bookshop's domain, as its owner uses it
- term 47: a word of the bookshop's domain, as its owner uses it
- term 48: a word of the bookshop's domain, as its owner uses it
- term 49: a word of the bookshop's domain, as its owner uses it
- term 50: a word of the bookshop's domain, as its owner uses it
- term 51: a word of the bookshop's domain, as its owner uses it
- term 52: a word of the bookshop's domain, as its owner uses it
- term 53: a word of the bookshop's domain, as its owner uses it
- term 54: a word of the bookshop's domain, as its owner uses it
- term 55: a word of the bookshop's domain, as its owner uses it
- term 56: a word of the bookshop's domain, as its owner uses it
- term 57: a word of the bookshop's domain, as its owner uses it
- term 58: a word of the bookshop's domain, as its owner uses it
- term 59: a word of the bookshop's domain, as its owner uses it
- term 60: a word of the bookshop's domain, as its owner uses it

## Story: Add Book

#### Scenario: {FIRST}

*Given* the cart is empty
*When* the Customer adds a book
*Then* the cart holds that book

#### Scenario: {SECOND}

*Given* the cart holds one book
*When* the Customer adds another book
*Then* the cart holds two books

## Story: Remove Book

Text below the last scenario, long enough that the file can scroll its second scenario to the top:

- note 1: what the bookshop's owner said about taking a book out
- note 2: what the bookshop's owner said about taking a book out
- note 3: what the bookshop's owner said about taking a book out
- note 4: what the bookshop's owner said about taking a book out
- note 5: what the bookshop's owner said about taking a book out
- note 6: what the bookshop's owner said about taking a book out
- note 7: what the bookshop's owner said about taking a book out
- note 8: what the bookshop's owner said about taking a book out
- note 9: what the bookshop's owner said about taking a book out
- note 10: what the bookshop's owner said about taking a book out
- note 11: what the bookshop's owner said about taking a book out
- note 12: what the bookshop's owner said about taking a book out
- note 13: what the bookshop's owner said about taking a book out
- note 14: what the bookshop's owner said about taking a book out
- note 15: what the bookshop's owner said about taking a book out
- note 16: what the bookshop's owner said about taking a book out
- note 17: what the bookshop's owner said about taking a book out
- note 18: what the bookshop's owner said about taking a book out
- note 19: what the bookshop's owner said about taking a book out
- note 20: what the bookshop's owner said about taking a book out
- note 21: what the bookshop's owner said about taking a book out
- note 22: what the bookshop's owner said about taking a book out
- note 23: what the bookshop's owner said about taking a book out
- note 24: what the bookshop's owner said about taking a book out
- note 25: what the bookshop's owner said about taking a book out
- note 26: what the bookshop's owner said about taking a book out
- note 27: what the bookshop's owner said about taking a book out
- note 28: what the bookshop's owner said about taking a book out
- note 29: what the bookshop's owner said about taking a book out
- note 30: what the bookshop's owner said about taking a book out
- note 31: what the bookshop's owner said about taking a book out
- note 32: what the bookshop's owner said about taking a book out
- note 33: what the bookshop's owner said about taking a book out
- note 34: what the bookshop's owner said about taking a book out
- note 35: what the bookshop's owner said about taking a book out
- note 36: what the bookshop's owner said about taking a book out
- note 37: what the bookshop's owner said about taking a book out
- note 38: what the bookshop's owner said about taking a book out
- note 39: what the bookshop's owner said about taking a book out
- note 40: what the bookshop's owner said about taking a book out
""",
    CODE_FILE: "class Cart:\n    def add(self, book: str) -> None:\n        pass\n",
}
KG = 'section.pane[aria-label="Knowledge Graph"]'
FE = 'section.pane[aria-label="File Explorer"]'
CV = 'section.pane[aria-label="Content Viewer"]'


def made_parent(page, pane: str) -> str:
    """Presses pane's sync toggle round, Parent, Child, Off, until a press of its own leaves it at Parent, so the pane
    layout is told this pane leads (Pane.make_parent) whatever a page before left; answers what it reads."""
    sync = page.locator(f'section.pane[aria-label="{pane}"] .window-sync-bar')
    for _ in range(4):
        sync.click()
        page.wait_for_timeout(500)
        if sync.get_attribute("aria-label") == "Sync this window: Parent":
            break
    return sync.get_attribute("aria-label")


def stages_on(page, *titles: str) -> None:
    """Turns each stage of titles on in the guidance panel, leaving the others as they are."""
    for title in titles:
        switch = page.locator(".stage-toggle", has_text=title)
        if switch.get_attribute("aria-pressed") != "true":
            switch.click()
            page.locator('.stage-toggle[aria-pressed="true"]', has_text=title).wait_for()


def opened_in_graph(page, *names: str) -> None:
    epics_shown(page, EPICS[GRAPH_FIXES])
    for name in names:
        closed = page.get_by_role("button", name=f"Expand {name}", exact=True)
        closed.or_(page.get_by_role("button", name=f"Collapse {name}", exact=True)).first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
        if closed.count():
            closed.first.click()


def pressed_in_graph(page, name: str, modifiers: list[str] | None = None) -> None:
    page.locator(f"{KG} .tree .node-name", has_text=name).first.click(modifiers=modifiers or [])


def parts(page) -> list[str]:
    """The chosen nodes the Content Viewer shows, in its order, once it shows one and has read each one's file: a part
    is drawn with its name first, then its file's name, rules and lines once they are read."""
    page.locator(f"{CV} .chosen-node-part").first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
    page.wait_for_function(f"""() => [...document.querySelectorAll('{CV} .chosen-node-part')].every(part =>
        part.querySelector('.chosen-node-path')?.textContent && part.querySelector('.file-source'))""", timeout=GRAPH_READ_MILLISECONDS)
    return page.locator(f"{CV} .chosen-node-part").evaluate_all("parts => parts.map(part => part.getAttribute('aria-label'))")


def marked_in_graph(page) -> list[str]:
    return page.locator(f"{KG} .tree button.selected .node-name").all_inner_texts()


def a_page_with(stack, panes: list[str], parent: str = "Knowledge Graph"):
    """A page of graph-fixes with panes on, Discovery on beside Specification so the story map's nodes show, and parent
    the pane the others follow."""
    page = stack.open()
    turn_panes(page, on=panes)
    stages_on(page, "Discovery")
    made_parent(page, parent)
    return page


with description("Story: Show File Explorer And Content Viewer As Panes") as self:
    with before.all:
        self.stack = GuidancePageStack()
        for path, text in SEED.items():
            file = self.stack.worktree / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text, encoding="utf-8")

    with after.all:
        if getattr(self, "stack", None) is not None:
            self.stack.close()

    with context("Scenario: Show the file list and the open files as two panes"):
        with before.all:
            # Given the Knowledge Graph the parent, the File Explorer and the Content Viewer on, as the walk's layout
            # When the Person opens the guidance page again
            a_page_with(self.stack, ["Knowledge Graph", "File Explorer", "Content Viewer"]).close()
            self.page = self.stack.open()
            self.page.locator(f"{FE} .files-kind").wait_for()

        with it("should show the File Explorer's title, its List, Folders and Graph views and the checkout's folders, opening no file"):
            views = self.page.locator(f"{FE} .file-bar-view").all_inner_texts()
            folders = self.page.locator(f"{FE} .files-side").inner_text()
            expect((self.page.locator(f"{FE} .files-subject").inner_text().split(" · ")[:2], views, ".context" in folders)).to(equal((["abd-cdd", GRAPH_FIXES], ["List", "Folders", "Graph"], True)))

        with it("should show the Content Viewer beside it with only 'Choose a file.'"):
            expect((panes_shown(self.page)[1:], self.page.locator(f"{CV} .pane-ui").inner_text().strip())).to(equal((["File Explorer", "Content Viewer"], "Choose a file.")))

        with it("should draw in neither pane a stage, practice, format, files shown or Rules toggle, nor a session choice"):
            for_either = self.page.locator(f"{FE}, {CV}").locator(".stage-toggle, .practice-toggle, .format-toggle, .files-shown-toggle, .rules-toggle, select")
            expect(for_either.count()).to(equal(0))

        with it("should keep each pane's own sync toggle and close button in its header"):
            heads = [self.page.locator(f"{pane} .pane-head").locator(".window-sync-bar, .pane-off").count() for pane in (FE, CV)]
            expect(heads).to(equal([2, 2]))

    with context("Scenario: Show the node chosen in the Knowledge Graph app"):
        with before.all:
            # Given the Knowledge Graph the parent and the Content Viewer a child, Add Book opened
            self.page = a_page_with(self.stack, ["Knowledge Graph", "Content Viewer"])
            opened_in_graph(self.page, EPICS[GRAPH_FIXES], "Fill Cart", "Add Book")
            # When the Person presses the scenario Add one book in the Knowledge Graph app
            pressed_in_graph(self.page, FIRST)
            self.parts = parts(self.page)

        with it("should show that scenario alone, with its file's name, Edit, Whole file and Rendered pressed, then its lines rendered"):
            part = self.page.locator(f"{CV} .chosen-node-part")
            heads = part.locator(".chosen-node-head").inner_text()
            rendered = part.locator(".file-rendered").inner_text()
            pressed = part.locator('.file-render-toggle [aria-pressed="true"]').inner_text()
            expect((self.parts, SCENARIOS_FILE in heads, "Edit" in heads, "Whole file" in heads, pressed, "Given the cart is empty" in rendered)).to(equal(([FIRST], True, True, True, "Rendered", True)))

        with it("should show the rules the scenario runs above its lines"):
            rules = self.page.locator(f"{CV} .source-rules .source-rule").count()
            above = self.page.locator(f"{CV} .source-rules").bounding_box()["y"] < self.page.locator(f"{CV} .file-source").bounding_box()["y"]
            expect((rules > 0, above)).to(equal((True, True)))

        with it("should mark the scenario in the Knowledge Graph, which draws no source of its own"):
            expect((marked_in_graph(self.page), self.page.locator(f"{KG} .file-source, {KG} .file-rendered").count())).to(equal(([FIRST], 0)))

    with context("Scenario: Show several chosen nodes, each as a part of its own"):
        with before.all:
            self.page = a_page_with(self.stack, ["Knowledge Graph", "Content Viewer"])
            opened_in_graph(self.page, EPICS[GRAPH_FIXES], "Fill Cart", "Add Book")
            pressed_in_graph(self.page, FIRST)
            parts(self.page)
            # When the Person presses Add a second book with Ctrl held
            pressed_in_graph(self.page, SECOND, ["Control"])
            self.page.locator(f"{CV} .chosen-node-part").nth(1).wait_for(timeout=GRAPH_READ_MILLISECONDS)
            self.both = parts(self.page)
            self.paths = self.page.locator(f"{CV} .chosen-node-path").all_inner_texts()
            # And then presses the first without Ctrl
            pressed_in_graph(self.page, FIRST)
            self.page.wait_for_function(f"() => document.querySelectorAll('{CV} .chosen-node-part').length === 1", timeout=GRAPH_READ_MILLISECONDS)

        with it("should show both scenarios, the first first, each with its own file's name"):
            expect((self.both, self.paths)).to(equal(([FIRST, SECOND], [SCENARIOS_FILE, SCENARIOS_FILE])))

        with it("should show the first alone once it is pressed without Ctrl"):
            expect(parts(self.page)).to(equal([FIRST]))

    with context("Scenario: Open the whole file of a node"):
        with before.all:
            self.page = a_page_with(self.stack, ["Knowledge Graph", "Content Viewer"])
            opened_in_graph(self.page, EPICS[GRAPH_FIXES], "Fill Cart", "Add Book")
            pressed_in_graph(self.page, SECOND)
            parts(self.page)
            # When the Person presses Whole file
            self.page.locator(f"{CV} .chosen-node-head").get_by_role("button", name="Whole file").click()
            self.page.locator(f"{CV} .chosen-node-part").wait_for(state="detached", timeout=GRAPH_READ_MILLISECONDS)
            self.page.locator(f"{CV} .file-rendered h4", has_text=SECOND).wait_for(timeout=GRAPH_READ_MILLISECONDS)
            # The scenario is scrolled to once the file is drawn; its place is read once it is at the top, or after 5 s.
            view = self.page.locator(f"{CV} .pane-ui").bounding_box()
            for _ in range(10):
                if self.page.locator(f"{CV} .file-rendered h4", has_text=SECOND).bounding_box()["y"] - view["y"] < view["height"] / 4:
                    break
                self.page.wait_for_timeout(500)

        with it("should show the whole scenarios file rendered, with that scenario at the top"):
            view = self.page.locator(f"{CV} .pane-ui").bounding_box()
            rendered = self.page.locator(f"{CV} .file-rendered")
            heading = rendered.locator("h4", has_text=SECOND).bounding_box()
            text = rendered.inner_text()
            expect((FIRST in text, SECOND in text, round(heading["y"] - view["y"]) in range(0, round(view["height"] / 4)))).to(equal((True, True, True)))

    with context("Scenario: Choose a file after a node"):
        with before.all:
            self.page = a_page_with(self.stack, ["Knowledge Graph", "File Explorer", "Content Viewer"])
            opened_in_graph(self.page, EPICS[GRAPH_FIXES], "Fill Cart", "Add Book")
            pressed_in_graph(self.page, FIRST)
            parts(self.page)
            # When the Person presses .context/story-map.md in the File Explorer's folders
            self.page.locator(f"{FE} .file-bar-view", has_text="Folders").click()
            context_folder = self.page.locator(f"{FE} .files-side").get_by_text(".context", exact=True)
            context_folder.first.click()
            self.page.locator(f'{FE} .file-entry[title="{STORY_MAP}"]').first.click()
            self.page.locator(f"{CV} .chosen-node-part").wait_for(state="detached", timeout=GRAPH_READ_MILLISECONDS)
            self.page.locator(f"{CV} .file-rendered").first.wait_for(timeout=GRAPH_READ_MILLISECONDS)

        with it("should show the whole of story-map.md, rendered"):
            text = self.page.locator(f"{CV} .file-rendered").inner_text()
            expect(all(part in text for part in ("(E) Fix Graph", "(E) Fill Cart", "(E) Pay"))).to(equal(True))

        with it("should no longer show the scenario, and neither tree mark a node, the File Explorer marking the file"):
            current = self.page.locator(f'{FE} .file-entry[aria-current="true"]').evaluate_all("entries => entries.map(entry => entry.title)")
            # The marks follow the choice within a few seconds; read them once they have had that time.
            self.page.wait_for_timeout(5_000)
            current = self.page.locator(f'{FE} .file-entry[aria-current="true"]').evaluate_all("entries => entries.map(entry => entry.title)")
            expect((self.page.locator(f"{CV} .chosen-node-part").count(), marked_in_graph(self.page), current)).to(equal((0, [], [STORY_MAP])))

    with context("Scenario: Show everything below a chosen epic or story"):
        with before.all:
            self.page = a_page_with(self.stack, ["Knowledge Graph", "Content Viewer"])
            opened_in_graph(self.page, EPICS[GRAPH_FIXES])
            # When the Person presses the sub-epic Fill Cart in the Knowledge Graph app
            pressed_in_graph(self.page, "Fill Cart")
            parts(self.page)
            self.epic = self.page.locator(f"{CV} .file-rendered").inner_text()
            self.callouts = self.page.locator(f"{CV} .rendered-callout-mark").all_inner_texts()
            # And then the story Add Book
            opened_in_graph(self.page, "Fill Cart")
            pressed_in_graph(self.page, "Add Book")
            self.page.locator(f'{CV} .chosen-node-part[aria-label="Add Book"]').wait_for(timeout=GRAPH_READ_MILLISECONDS)
            self.story = self.page.locator(f"{CV} .file-rendered").inner_text()

        with it("should show the story map from Fill Cart's heading up to the next epic, rendered"):
            shown = [part for part in ("(E) Fill Cart", "Add Book", "Remove Book", "(E) Pay", "Pay By Card") if part in self.epic]
            expect(shown).to(equal(["(E) Fill Cart", "Add Book", "Remove Book"]))

        with it("should carry the callout of each story with a link in it"):
            expect(self.callouts).to(equal(["Add Book"]))

        with it("should show only the story's own line for a story"):
            expect(("Add Book" in self.story, "Remove Book" in self.story, "(E) Fill Cart" in self.story)).to(equal((True, False, False)))

    with context("Scenario: Open a callout on a chosen node's line"):
        with before.all:
            self.page = a_page_with(self.stack, ["Knowledge Graph", "Content Viewer"])
            opened_in_graph(self.page, EPICS[GRAPH_FIXES], "Fill Cart")
            pressed_in_graph(self.page, "Add Book")
            self.page.locator(f'{CV} .chosen-node-part[aria-label="Add Book"]').wait_for(timeout=GRAPH_READ_MILLISECONDS)
            self.line = self.page.locator(f"{CV} .file-rendered").inner_text()
            # When the Person presses the callout on the line
            self.page.locator(f"{CV} .rendered-callout-mark", has_text="Add Book").click()
            self.page.locator(f"{CV} .file-rendered").get_by_text(FIRST).first.wait_for(timeout=GRAPH_READ_MILLISECONDS)

        with it("should show the line rendered, with its callout"):
            expect(("Customer" in self.line, self.page.locator(f"{CV} .rendered-callout-mark").all_inner_texts())).to(equal((True, ["Add Book"])))

        with it("should open the section it names in place under the line, with its path"):
            opened = self.page.locator(f"{CV} .file-rendered").inner_text()
            expect((FIRST in opened, SECOND in opened, SCENARIOS_FILE in self.page.locator(f"{CV} .pane-ui").inner_text())).to(equal((True, True, True)))

    with context("Scenario: Turn the Content Viewer on for a chosen node"):
        with before.all:
            self.page = a_page_with(self.stack, ["Knowledge Graph", "Content Viewer"])
            # Given the Content Viewer turned off from its title
            self.page.get_by_label("Turn off Content Viewer", exact=True).click()
            self.page.wait_for_function("() => document.querySelectorAll('section.pane').length === 1")
            opened_in_graph(self.page, EPICS[GRAPH_FIXES], "Fill Cart", "Add Book")
            # When the Person presses a scenario in the Knowledge Graph, the parent
            pressed_in_graph(self.page, SECOND)

        with it("should turn the Content Viewer on at the end of the row, showing that scenario"):
            expect((parts(self.page), panes_shown(self.page))).to(equal(([SECOND], ["Knowledge Graph", "Content Viewer"])))

    with context("Scenario: Show the node chosen in the File Explorer's graph list"):
        with before.all:
            # Given the File Explorer the Parent, in its Graph view, and the Content Viewer on beside it
            self.page = a_page_with(self.stack, ["Knowledge Graph", "File Explorer", "Content Viewer"], parent="File Explorer")
            self.page.locator(f"{FE} .file-bar-view", has_text="Graph").click()
            for name in ("stories", "Story Map", EPICS[GRAPH_FIXES], "Fill Cart", "Add Book"):
                twist = self.page.locator(f"{FE} .graph-tree").get_by_role("button", name=f"Open {name}", exact=True)
                twist.or_(self.page.locator(f"{FE} .graph-tree").get_by_role("button", name=f"Close {name}", exact=True)).first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
                if twist.count():
                    twist.first.click()
            # When the Person presses the scenario Add one book there
            self.page.locator(f"{FE} .graph-tree .graph-node", has_text=FIRST).first.click()

        with it("should show it in the Content Viewer as the scenario pressed in the Knowledge Graph shows"):
            part = self.page.locator(f"{CV} .chosen-node-part")
            expect((parts(self.page), part.locator(".chosen-node-path").inner_text(), part.locator(".source-rule").count() > 0)).to(equal(([FIRST], SCENARIOS_FILE, True)))

        with it("should mark it as the one chosen in both trees"):
            opened_in_graph(self.page, EPICS[GRAPH_FIXES], "Fill Cart", "Add Book")
            in_files = self.page.locator(f'{FE} .graph-tree .graph-node[aria-pressed="true"] .node-name').all_inner_texts()
            self.page.locator(f"{KG} .tree button.selected").first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
            expect((in_files, marked_in_graph(self.page))).to(equal(([FIRST], [FIRST])))

    with context("Scenario: Choose several formats while the File Explorer is the parent"):
        with before.all:
            # Given Specification and Implementation on, Session files shown, the File Explorer the parent and markdown
            # alone chosen, as the walk set them
            self.page = a_page_with(self.stack, ["Knowledge Graph", "File Explorer", "Content Viewer"], parent="File Explorer")
            stages_on(self.page, "Specification", "Implementation")
            self.page.get_by_label("Session files", exact=True).click()
            self.page.locator(f"{FE} .file-bar-view", has_text="List").click()
            self.markdown_alone = self.page.locator('.format-toggle[aria-pressed="true"]').evaluate_all("chips => chips.map(chip => chip.getAttribute('aria-label'))")
            # When the Person presses code in the guidance panel
            self.page.locator(".format-toggle", has_text="</>").click()
            self.page.locator('.format-toggle[aria-pressed="true"]', has_text="</>").wait_for()
            self.page.locator(f'{FE} .file-entry[title="{CODE_FILE}"]').wait_for(timeout=GRAPH_READ_MILLISECONDS)

        with it("should show markdown and code both chosen in the panel"):
            chosen = self.page.locator('.format-toggle[aria-pressed="true"]').all_inner_texts()
            expect((self.markdown_alone[0].split(":")[0], sorted(chosen))).to(equal(("markdown", sorted(["M↓", "</>"]))))

        with it("should list the session's markdown files and its code files in the File Explorer"):
            listed = self.page.locator(f"{FE} .file-entry").evaluate_all("entries => entries.map(entry => entry.title)")
            expect((STORY_MAP in listed, SCENARIOS_FILE in listed, CODE_FILE in listed)).to(equal((True, True, True)))

    with context("Scenario: Choose one format at a time while another pane is the parent"):
        with before.all:
            # Given the Knowledge Graph the parent, markdown alone chosen
            # Specification and Implementation, as the walk had them.
            self.page = a_page_with(self.stack, ["Knowledge Graph", "File Explorer", "Content Viewer"])
            stages_on(self.page, "Specification", "Implementation")
            for title in ("Discovery",):
                self.page.locator(".stage-toggle", has_text=title).click()
                self.page.locator('.stage-toggle[aria-pressed="false"]', has_text=title).wait_for()
            self.page.locator(f"{FE} .file-bar-view", has_text="List").click()
            self.syncs = [self.page.locator(f"{pane} .window-sync-bar").get_attribute("aria-label") for pane in (KG, FE)]
            # While another pane is the parent a format pressed while off is chosen alone, and one pressed while on is set
            # off: markdown alone is reached from what the scenario before left.
            code = self.page.locator(".format-toggle", has_text="</>")
            chips = "() => [...document.querySelectorAll('.format-toggle[aria-pressed=\"true\"]')].map(chip => chip.getAttribute('aria-label').split(':')[0]).join(',')"
            for _ in range(4):
                chosen = self.page.evaluate(chips)
                if chosen == "markdown":
                    break
                self.page.locator(".format-toggle", has_text="</>" if "markdown" in chosen.split(",") else "M↓").click()
                self.page.wait_for_function(f"was => ({chips})() !== was", arg=chosen, timeout=10_000)
            self.page.locator(f'{FE} .file-entry[title="{CODE_FILE}"]').wait_for(state="detached", timeout=GRAPH_READ_MILLISECONDS)
            self.markdown_alone = [label.split(":")[0] for label in self.page.locator('.format-toggle[aria-pressed="true"]').evaluate_all("chips => chips.map(chip => chip.getAttribute('aria-label'))")]
            # When the Person presses code in the guidance panel
            code.click()
            # Waited for, not required: the Thens say what the panel and the list show when it never comes.
            try:
                self.page.locator(f'{FE} .file-entry[title="{CODE_FILE}"]').wait_for(timeout=GRAPH_READ_MILLISECONDS)
            except PlaywrightTimeout:
                pass

        with it("should show code chosen and markdown no longer chosen"):
            chosen = [label.split(":")[0] for label in self.page.locator('.format-toggle[aria-pressed="true"]').evaluate_all("chips => chips.map(chip => chip.getAttribute('aria-label'))")]
            expect((self.syncs, self.markdown_alone, chosen)).to(equal((["Sync this window: Parent", "Sync this window: Child"], ["markdown"], ["code"])))

        with it("should list the session's code files only"):
            listed = self.page.locator(f"{FE} .file-entry").evaluate_all("entries => entries.map(entry => entry.title)")
            expect(([path for path in listed if path.endswith(".md")], CODE_FILE in listed)).to(equal(([], True)))

    # Pending, not walked (walk of 2026-12-19): the person keeps Rules off, so no rule is broken on any node shown, and
    # turning Rules on starts a check of the whole working copy on the shared cdd server.
    with _context("Scenario: Mark the lines a broken rule names on a chosen node"):
        with it("should mark the lines the broken rule names"):
            pass

    # Pending: walked on the live repository's UX map (ux.json, a screen shown as source with no Rendered toggle, met);
    # the spec's project holds no UX map yet to show it.
    with _context("Scenario: Show part of a file that renders only whole"):
        with it("should show the node's lines in the source view, with no Rendered toggle"):
            pass

    # Pending, not walked (walk of 2026-12-19): the chat bar is drawn in Claude Code, outside the browser tab.
    with _context("Scenario: Choose one format at a time on the chat bar while another pane is the parent"):
        with it("should choose the pressed format alone"):
            pass
