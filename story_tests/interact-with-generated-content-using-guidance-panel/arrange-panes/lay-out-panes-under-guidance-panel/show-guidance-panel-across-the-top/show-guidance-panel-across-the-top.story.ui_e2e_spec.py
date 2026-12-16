"""Show Guidance Panel Across The Top in a real browser, on the master app served for real
(guidance_page_browser.GuidancePageStack): the scenario whose every step the app has.

Scenarios: lay_out_panes_under_guidance_panel_story.test.md in the folder above."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect
from guidance_page_browser import GuidancePageStack, pressed
from guidance_page_project import GRAPH_FIXES, REPO
from mamba import after, before, context, description, it

with description("Story: Show Guidance Panel Across The Top") as self:
    with before.all:
        self.stack = GuidancePageStack()

    with after.all:
        if getattr(self, "stack", None) is not None:
            self.stack.close()

    with context("Scenario: Keep the panel when every pane is off"):
        with before.all:
            # Given every pane is off, turned off on an earlier page
            earlier = self.stack.open()
            for pane in ("Knowledge Graph", "File Explorer", "Content Viewer"):
                earlier.get_by_label(f"Turn off {pane}").click()
            earlier.locator(".panes-none").wait_for()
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
