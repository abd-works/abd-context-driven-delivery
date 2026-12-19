"""View Changes In Every UI in a real browser, on the master app served for real
(checkout_flow_changes.CheckoutFlowChanges), step for step as the walk of 2026-12-19 drove it
(.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/view-changes-in-every-ui/), with the same
checks: the File Explorer's orange, read as the colour drawn, in its Folders view with All files chosen, and the Content
Viewer's bar beside each changed line and the lines replaced on hover over the line. The walk changed one line of a file of
this checkout; here checkout-flow's src/order.py lines 12 to 14 and its story map are changed since its last commit, as the
Background says. A scenario the walk found not built is pending, with the walk's reason first.

Scenarios: track_changes_in_git_story.test.md in the folder above."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from checkout_flow_changes import CART, CHANGED_LINES, ORDER, REPLACED_LINE, STAGES, CheckoutFlowChanges
from expects import contain, equal, expect
from filter_page_browser import FOLLOWS_MILLISECONDS, choose_stages, settled, show_files
from guidance_page_browser import turn_panes
from mamba import _context, after, before, context, description, it

FE = 'section.pane[aria-label="File Explorer"]'
CV = 'section.pane[aria-label="Content Viewer"]'
# The colour the File Explorer draws a changed file and folder in, read from the page's own accent.
ACCENT = """() => { const probe = document.createElement('span'); probe.style.color = 'var(--accent)';
    document.querySelector('.files-ui').appendChild(probe); const colour = getComputedStyle(probe).color; probe.remove(); return colour }"""


def colour_of(page, locator) -> str:
    return locator.evaluate("entry => getComputedStyle(entry).color")


def lines_with_change_bar(page) -> list[str]:
    """The line numbers the Content Viewer's editor draws a change bar beside, top to bottom: the bar and the number sit
    in the same margin line."""
    return page.locator(f"{CV} .margin-view-overlays .file-change.is-changed").evaluate_all(
        "bars => bars.map(bar => bar.parentElement.querySelector('.line-numbers')?.textContent.trim()).sort((a, b) => a - b)")


with description("Story: View Changes In Every UI") as self:
    with before.all:
        # Background: Given the session checkout-flow changed src/order.py lines 12 to 14 and the story Place Order in
        # .context/story-map.md since its last commit
        self.changes = CheckoutFlowChanges()

    with after.all:
        self.changes.close()

    with context("Scenario: The File Explorer shows changed files in orange"):
        with before.all:
            self.page = self.changes.stack.open()
            choose_stages(self.page, *STAGES)
            show_files(self.page, "All files")
            # When the File Explorer shows the folder src
            self.page.locator(f"{FE} .file-bar-view", has_text="Folders").click()
            if self.page.locator(f'{FE} .file-entry[title^="{CART}"]').count() == 0:
                self.page.locator(f'{FE} button.file-folder[title="src"]').click()
            self.order = self.page.locator(f'{FE} .file-entry[title^="{ORDER}"]')
            self.cart = self.page.locator(f'{FE} .file-entry[title^="{CART}"]')
            self.cart.wait_for(timeout=FOLLOWS_MILLISECONDS)
            self.accent = self.page.evaluate(ACCENT)

        with after.all:
            self.page.close()

        with it("Then src/order.py shows in orange"):
            expect(settled(lambda: colour_of(self.page, self.order), lambda colour: colour == self.accent)).to(equal(self.accent))

        with it("And the folder src shows in orange, as it holds a changed file"):
            expect(colour_of(self.page, self.page.locator(f'{FE} button.file-folder[title="src"]'))).to(equal(self.accent))

        with it("And src/cart.py, unchanged, shows as before"):
            expect(colour_of(self.page, self.cart) != self.accent).to(equal(True))

    with context("Scenario: The Content Viewer marks each changed line with a bar to its left"):
        with before.all:
            self.page = self.changes.stack.open()
            turn_panes(self.page, on=["Knowledge Graph", "File Explorer", "Content Viewer"])
            choose_stages(self.page, *STAGES)
            show_files(self.page, "All files")
            # When the Person opens src/order.py in the Content Viewer
            self.page.locator(f"{FE} .file-bar-view", has_text="Folders").click()
            folder = self.page.locator(f'{FE} button.file-folder[title="src"]')
            if self.page.locator(f'{FE} .file-entry[title^="{ORDER}"]').count() == 0:
                folder.click()
            self.page.locator(f'{FE} .file-entry[title^="{ORDER}"]').click()
            self.page.locator(f"{CV} .view-lines .view-line").first.wait_for(timeout=FOLLOWS_MILLISECONDS)
            self.bars = settled(lambda: lines_with_change_bar(self.page), lambda lines: lines == ["12", "13", "14"])
            # The walk hovered the changed line itself: the editor shows a decoration's words on its line's text.
            self.page.locator(f"{CV} .view-lines .view-line", has_text=CHANGED_LINES[0].strip()).hover()
            hover = self.page.locator(".monaco-hover-content").first
            hover.wait_for(timeout=FOLLOWS_MILLISECONDS)
            self.hover = hover.inner_text()

        with after.all:
            self.page.close()

        with it("Then lines 12 to 14 show a bar on their left"):
            expect(self.bars).to(equal(["12", "13", "14"]))

        with it("And the lines they replaced show on hover over the bar"):
            expect(self.hover).to(contain(REPLACED_LINE))

    # Pending, not built (walk of 2026-12-19): no change mark exists in the Story UI's presentation
    # (cdd_guidance/practices/stories/web/story_ui), and the Story Explorer is not in the app.
    with _context("Scenario: The Story UI and the Story Explorer mark the changed story"):
        with it("Then the story Place Order shows the changed mark in both"):
            pass

        with it("And the stories beside it show none"):
            pass

    # Pending, not built (walk of 2026-12-19): the Knowledge Graph draws no change mark on any node, in
    # panel/apps/knowledge_graph, the practices' knowledge_graph presentations or the base.
    with _context("Scenario: The Knowledge Graph app marks the changed nodes"):
        with it("Then both nodes show the changed mark"):
            pass
