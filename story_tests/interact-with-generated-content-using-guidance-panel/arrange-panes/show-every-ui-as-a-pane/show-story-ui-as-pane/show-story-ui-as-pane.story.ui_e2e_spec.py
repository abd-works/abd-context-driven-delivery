"""Show Story UI As Pane in a real browser, on the master app served for real (guidance_page_browser.GuidancePageStack),
step for step as the walk of 2026-12-19 drove it
(.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/show-story-ui-as-pane/), with the same
checks: the framed Story UI read for its brand, its open file, the epics and its toolbar. A scenario the walk found not
built is pending, with its reason first.

Scenarios: show_every_ui_as_a_pane_story.test.md in the folder above."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from guidance_page_browser import GRAPH_READ_MILLISECONDS, GuidancePageStack, panes_shown, turn_panes
from guidance_page_project import EPICS, GRAPH_FIXES, STORY_MAP
from mamba import _context, after, before, context, description, it

# The toolbar the walk read, in its order.
TOOLBAR = ["Increments", "Expand All", "Collapse All", "Descriptions", "Hug Titles", "Story width"]
# What the Story UI drew on its own and the pane leaves to the guidance panel: a theme switch, the format toggles and the
# ticket scope toggle.
OWN_CONTROLS = re.compile(r"theme|dark|light|markdown|drawio|claude_artifact|executive|engineering|ticket scope", re.IGNORECASE)

with description("Story: Show Story UI As Pane") as self:
    with before.all:
        self.stack = GuidancePageStack()

    with after.all:
        if getattr(self, "stack", None) is not None:
            self.stack.close()

    with context("Scenario: Show the Story UI under the panel without its own filters"):
        with before.all:
            # Given the Story UI pane is on
            earlier = self.stack.open()
            turn_panes(earlier, on=["Story UI", "Knowledge Graph"])
            earlier.close()
            # When the Person opens the guidance page
            self.page = self.stack.open()
            self.story_ui = self.page.frame_locator("iframe.story-ui-pane")
            self.story_ui.get_by_text(EPICS[GRAPH_FIXES]).first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
            self.text = self.story_ui.locator("body").inner_text()

        with it("should show the Story UI first in the row below the guidance panel"):
            expect(panes_shown(self.page)[0]).to(equal("Story UI"))

        with it("should show the toolbar's brand, the open file and the story map's epic"):
            toolbar = self.story_ui.locator(".workspace-toolbar")
            brand = toolbar.locator("img.brand-logo:visible").get_attribute("alt")
            epics = self.story_ui.locator("textarea.node-label").evaluate_all("labels => labels.map(label => label.value)")
            expect((brand, toolbar.locator(".toolbar-file").inner_text(), EPICS[GRAPH_FIXES] in epics)).to(equal(("abd.works", STORY_MAP, True)))

        with it("should show no saving line while no edit is out"):
            expect(re.findall(r"Saving|Not saved", self.text)).to(equal([]))

        with it("should show the toolbar's Increments, Expand All, Collapse All, Descriptions, Hug Titles and Story width"):
            shown = self.story_ui.locator(".workspace-toolbar .toolbar-btn, .workspace-toolbar label").all_inner_texts()
            expect([name.replace("✎", "").strip() for name in shown]).to(equal(TOOLBAR))

        with it("should draw no theme switch, no format toggles, no ticket scope toggle and no failure band of its own"):
            own = [name for name in self.story_ui.get_by_role("button").all_inner_texts() if OWN_CONTROLS.search(name)]
            bands = self.story_ui.locator(".failure-banner, .story-map-failure-banner, [role=alert]").count()
            expect((own, bands)).to(equal(([], 0)))

    # Pending, not built (walk of 2026-12-19): the guidance panel has no Active session only switch.
    with _context("Scenario: Narrow the Story UI to the ticket with Active session only in the panel"):
        with it("should show only the stories in the ticket's scope"):
            pass
