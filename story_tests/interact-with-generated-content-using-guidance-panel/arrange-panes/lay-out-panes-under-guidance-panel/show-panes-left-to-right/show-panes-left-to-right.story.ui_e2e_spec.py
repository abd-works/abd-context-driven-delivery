"""Show Panes Left To Right in a real browser, on the master app served for real
(guidance_page_browser.GuidancePageStack), step for step as the walk of 2026-12-19 drove it
(.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/show-panes-left-to-right/), with the
same checks. A Then the walk found not walkable is pending, with the walk's reason first.

Scenarios: lay_out_panes_under_guidance_panel_story.test.md in the folder above."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from guidance_page_browser import GuidancePageStack, panes_shown, pressed, turn_panes
from mamba import _context, _it, after, before, context, description, it

# The panes the page has, in the panes' order; the CDD Kanban and the Story Explorer are not in the app yet.
IN_APP = ["Story UI", "Knowledge Graph", "File Explorer", "Content Viewer", "Node Editor"]
NOT_IN_APP = ["CDD Kanban", "Story Explorer"]

with description("Story: Show Panes Left To Right") as self:
    with before.all:
        self.stack = GuidancePageStack()

    with after.all:
        if getattr(self, "stack", None) is not None:
            self.stack.close()

    # First, while the stack's repository has a pane layout nobody chose.
    with context("Scenario: Show every pane the page has when nobody chose which are on"):
        with before.all:
            # Given nobody has turned a pane on or off on that repo's guidance page: the stack's repository is new
            # When the Person opens the guidance page
            self.page = self.stack.open()
            self.page.locator("section.pane").nth(len(IN_APP) - 1).wait_for()

        with it("should show the Story UI, the Knowledge Graph, the File Explorer, the Content Viewer and the Node Editor left to right"):
            expect(panes_shown(self.page)).to(equal(IN_APP))

        with it("should keep the CDD Kanban and the Story Explorer off, dimmed as not in the app yet"):
            dimmed = self.page.locator(".pane-toggle[disabled]").all_inner_texts()
            expect((dimmed, [name for name in pressed(self.page, "pane") if name in NOT_IN_APP])).to(equal((NOT_IN_APP, [])))

    with context("Scenario: Lay out the panes that are on in their order"):
        with before.all:
            # Given the Story UI, the Knowledge Graph app and the File Explorer are on, first, second and third, turned on
            # in that order on an earlier page
            earlier = self.stack.open()
            turn_panes(earlier, on=[])
            turn_panes(earlier, on=["Story UI"])
            turn_panes(earlier, on=["Story UI", "Knowledge Graph"])
            turn_panes(earlier, on=["Story UI", "Knowledge Graph", "File Explorer"])
            earlier.close()
            # When the Person opens the guidance page
            self.page = self.stack.open()
            self.page.locator("section.pane").nth(2).wait_for()

        with it("should show the Story UI, the Knowledge Graph and the File Explorer left to right"):
            expect(panes_shown(self.page)).to(equal(["Story UI", "Knowledge Graph", "File Explorer"]))

        # Pending, not walkable (walk of 2026-12-19): no operation of Increment 1 gives a pane a share of the row (Resize
        # Pane is not in the increment; pane-layout.show answered width 0.0 for every pane), so each takes a third.
        with _it("should give the Story UI 0.4 of the row, the Knowledge Graph 0.3 and the File Explorer 0.3"):
            pass

    # Pending, not walkable (walk of 2026-12-19): no operation of Increment 1 sets a pane's share of the row, so the
    # Given's 0.4 and 0.3 cannot be made.
    with _context("Scenario: Share the row among the panes still on"):
        with it("should give the Story UI 4/7 of the row and the Knowledge Graph 3/7"):
            pass

    with context("Scenario: Keep each pane in its own place in the row whenever it was turned on"):
        with before.all:
            # Given the Story UI, the Knowledge Graph app and the Content Viewer are on, the File Explorer and the Node
            # Editor off, as the walk had them
            self.page = self.stack.open()
            turn_panes(self.page, on=["Story UI", "Knowledge Graph", "Content Viewer"])
            self.before_turn = panes_shown(self.page)
            # When the Person turns the File Explorer pane on in the guidance panel
            turn_panes(self.page, on=["Story UI", "Knowledge Graph", "File Explorer", "Content Viewer"])

        with it("should show the File Explorer off before the press"):
            expect(self.before_turn).to(equal(["Story UI", "Knowledge Graph", "Content Viewer"]))

        with it("should show the Story UI, the Knowledge Graph, the File Explorer and the Content Viewer left to right"):
            expect(panes_shown(self.page)).to(equal(["Story UI", "Knowledge Graph", "File Explorer", "Content Viewer"]))

    # Pending, not walkable (walk of 2026-12-19): the live cdd server answers the read of the pane layout, and nothing of
    # the app can be made to refuse it; the page-tier story test fakes the refusal.
    with _context("Scenario: Show no pane while the panes cannot be read"):
        with it("should show no pane, not say every pane is off, and hold the failure on the error icon"):
            pass
