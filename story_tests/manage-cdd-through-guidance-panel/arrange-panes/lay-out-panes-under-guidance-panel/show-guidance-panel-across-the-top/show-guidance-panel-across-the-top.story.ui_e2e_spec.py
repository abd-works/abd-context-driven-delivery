"""Show Guidance Panel Across The Top in a real browser, on the master app served for real
(guidance_page_browser.GuidancePageStack): both scenarios, step for step as the walk of 2026-12-19 drove them (.sessions/graph-fixes/walks/
interact-with-generated-content-using-guidance-panel/show-guidance-panel-across-the-top/), with the same checks.

Scenarios: lay_out_panes_under_guidance_panel_story.test.md in the folder above."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect
from guidance_page_browser import GuidancePageStack, pressed, turn_panes
from guidance_page_project import EPICS, GRAPH_FIXES, REPO
from mamba import after, before, context, description, it

# The panes the first scenario turns on, in the page's order; every other pane is off, or dimmed as not in the app.
SHOWN = ["Story UI", "Knowledge Graph", "File Explorer"]
PANES_OFF = ["CDD Kanban", "Content Viewer", "Node Editor", "Story Explorer"]
PRACTICES_ON = ["Stories", "CE"]
PRACTICES_OFF = ["UX", "DDD", "BDD"]

with description("Story: Show Guidance Panel Across The Top") as self:
    with before.all:
        self.stack = GuidancePageStack()

    with after.all:
        if getattr(self, "stack", None) is not None:
            self.stack.close()

    with context("Scenario: Open the page with the panel above every pane"):
        with before.all:
            # Given the Story UI, the Knowledge Graph app and the File Explorer are on, and the Content Viewer, the Node
            # Editor and the Story Explorer off, as an earlier page left them
            earlier = self.stack.open()
            turn_panes(earlier, on=SHOWN)
            earlier.close()
            # When the Person opens the guidance page
            self.page = self.stack.open()
            self.page.locator(".pane").first.wait_for()

        with it("should span the full width of the page, above every pane"):
            panel = self.page.locator(".guidance-panel").bounding_box()
            panes = [box for box in (pane.bounding_box() for pane in self.page.locator(".pane").all())]
            expect((panel["x"], panel["y"], panel["width"], all(box["y"] >= panel["y"] + panel["height"] for box in panes))).to(equal((0, 0, 1500, True)))

        with it("should show the repo abd-cdd, its open session graph-fixes and its stage Specification"):
            session = self.page.get_by_label("Session", exact=True).input_value()
            stages = self.page.locator('.stage-toggle[aria-pressed="true"] .stage-name').all_inner_texts()
            expect((self.page.locator(".sessions-repo").inner_text(), session, stages)).to(equal((REPO, GRAPH_FIXES, ["Specification"])))

        with it("should show Stories and Clean Engineering on, and UX, DDD and BDD dimmed"):
            off = self.page.locator('.practice-toggle[aria-pressed="false"]').all_inner_texts()
            expect((sorted(pressed(self.page, "practice")), sorted(off))).to(equal((sorted(PRACTICES_ON), sorted(PRACTICES_OFF))))

        with it("should show the switches of the Story UI, the Knowledge Graph and the File Explorer on, and the others off"):
            off = self.page.locator('.pane-toggle[aria-pressed="false"]').all_inner_texts()
            expect((pressed(self.page, "pane"), off)).to(equal((SHOWN, PANES_OFF)))

        with it("should show the Story UI, the Knowledge Graph and the File Explorer below the panel, left to right"):
            expect(self.page.locator(".pane .pane-title").all_inner_texts()).to(equal(SHOWN))

        with it("should draw no top bar of an app's own in any pane"):
            # The Story UI is framed: its map shows before its bar is looked for, so an empty frame cannot pass.
            framed = self.page.frame_locator("iframe.story-ui-pane")
            framed.get_by_text(EPICS[GRAPH_FIXES]).first.wait_for()
            inside = self.page.locator(".panes")
            bars = (inside.get_by_label("Session", exact=True).count(), inside.locator(".practice-toggle, .stage-toggle").count(),
                    framed.get_by_label("Session", exact=True).count(), framed.locator(".practice-toggle, .stage-toggle").count())
            expect(bars).to(equal((0, 0, 0, 0)))

    with context("Scenario: Keep the panel when every pane is off"):
        with before.all:
            # Given every pane is off, turned off on an earlier page
            earlier = self.stack.open()
            turn_panes(earlier, on=[])
            earlier.close()
            # When the Person opens the guidance page
            self.page = self.stack.open()

        with it("should span the top of the page with abd-cdd and graph-fixes"):
            box = self.page.locator(".guidance-panel").bounding_box()
            session = self.page.get_by_label("Session", exact=True).input_value()
            expect((box["x"], box["y"], box["width"], self.page.locator(".sessions-repo").inner_text(), session)).to(equal((0, 0, 1500, REPO, GRAPH_FIXES)))

        with it("should show the stage Specification, with Stories and Clean Engineering on"):
            stages = self.page.locator('.stage-toggle[aria-pressed="true"] .stage-name').all_inner_texts()
            expect((stages, len(pressed(self.page, "practice")))).to(equal((["Specification"], 2)))

        with it("should show the switches of all seven panes off"):
            expect((self.page.locator(".pane-toggle").count(), pressed(self.page, "pane"))).to(equal((7, [])))

        with it("should say below the panel that no pane is on"):
            expect(self.page.locator(".panes-none").inner_text()).to(contain("Every pane is off"))
