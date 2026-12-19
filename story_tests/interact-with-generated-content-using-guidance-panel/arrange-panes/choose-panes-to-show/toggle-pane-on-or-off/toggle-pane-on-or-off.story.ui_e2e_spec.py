"""Toggle Pane On Or Off in a real browser, on the master app served for real (guidance_page_browser.GuidancePageStack),
step for step as the walk of 2026-12-19 drove it
(.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/toggle-pane-on-or-off/), with the same
checks. A scenario the walk found not walkable is pending, with the walk's reason first.

Scenarios: choose_panes_to_show_story.test.md in the folder above."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import be_below, equal, expect
from guidance_page_browser import GuidancePageStack, panes_shown, pressed, turn_panes
from mamba import _context, after, before, context, description, it

# A press waited on for a call it must not make: longer than the panel takes to send one.
NO_CALL_WITHIN_MILLISECONDS = 1_000
IN_APP = ["Story UI", "Knowledge Graph", "File Explorer", "Content Viewer", "Node Editor"]


def shares(page) -> list[float]:
    """Each pane's share of the row, left to right, as its width over the row's."""
    widths = [box["width"] for box in sorted((pane.bounding_box() for pane in page.locator("section.pane").all()), key=lambda box: box["x"])]
    return [width / sum(widths) for width in widths]


def spread(values: list[float]) -> float:
    return max(values) - min(values)


with description("Story: Toggle Pane On Or Off") as self:
    with before.all:
        self.stack = GuidancePageStack()

    with after.all:
        if getattr(self, "stack", None) is not None:
            self.stack.close()

    with context("Scenario: Turn a pane on from the panel"):
        with before.all:
            # Given the Story UI and the Knowledge Graph app are on, and the File Explorer, the Content Viewer and the Node
            # Editor off
            self.page = self.stack.open()
            turn_panes(self.page, on=["Story UI", "Knowledge Graph"])
            self.before_turn = panes_shown(self.page)
            # When the Person turns the File Explorer pane on in the guidance panel
            turn_panes(self.page, on=["Story UI", "Knowledge Graph", "File Explorer"])

        with it("should show the File Explorer off before the press"):
            expect(self.before_turn).to(equal(["Story UI", "Knowledge Graph"]))

        with it("should show the File Explorer at the end of the row, after the Knowledge Graph"):
            expect(panes_shown(self.page)).to(equal(["Story UI", "Knowledge Graph", "File Explorer"]))

        with it("should give the three panes an equal share of the row"):
            expect(spread(shares(self.page))).to(be_below(0.01))

        with it("should keep the File Explorer on when the guidance page opens next time"):
            again = self.stack.open()
            again.locator("section.pane").nth(2).wait_for()
            expect(panes_shown(again)).to(equal(["Story UI", "Knowledge Graph", "File Explorer"]))
            again.close()

    with context("Scenario: Turn a pane off from its title"):
        with before.all:
            # Given the Story UI, the Knowledge Graph app and the File Explorer are on, first, second and third
            self.page = self.stack.open()
            turn_panes(self.page, on=["Story UI", "Knowledge Graph", "File Explorer"])
            self.shares_before = shares(self.page)
            # When the Person turns the Story UI pane off from its own title
            self.page.get_by_label("Turn off Story UI", exact=True).click()
            self.page.wait_for_function("() => document.querySelectorAll('section.pane').length === 2")

        with it("should take the Story UI out of the row"):
            expect(panes_shown(self.page)).to(equal(["Knowledge Graph", "File Explorer"]))

        with it("should show the Story UI's switch off"):
            switch = self.page.locator(".pane-toggle", has_text="Story UI")
            expect((switch.get_attribute("aria-pressed"), switch.get_attribute("title"))).to(equal(("false", "Story UI: off, press to show it")))

        with it("should share the row between the Knowledge Graph and the File Explorer in the proportion they had"):
            had = self.shares_before[1] / self.shares_before[2]
            now = shares(self.page)
            expect(abs(now[0] / now[1] - had)).to(be_below(0.02))

    with context("Scenario: Keep a pane whose UI the page does not have yet off"):
        with before.all:
            # Given the CDD Kanban's UI is not in the guidance page's app yet
            self.page = self.stack.open()
            self.page.locator("section.pane").first.wait_for()
            self.calls = []
            # Every call of a pane goes to the page's /pane/<kind>/ routes, turn-on among them (PaneAdapter's routes).
            self.page.on("request", lambda request: self.calls.append(request.url) if "/pane/" in request.url else None)
            # When the Person tries to turn the CDD Kanban pane on in the guidance panel
            self.page.locator(".pane-toggle", has_text="CDD Kanban").click(force=True)
            self.page.wait_for_timeout(NO_CALL_WITHIN_MILLISECONDS)

        with it("should dim the CDD Kanban's switch, saying its UI is not in this application yet"):
            switch = self.page.locator(".pane-toggle", has_text="CDD Kanban")
            expect((switch.is_disabled(), switch.get_attribute("title"))).to(equal((True, "CDD Kanban: not in this application yet")))

        with it("should not ask the pane layout to turn the CDD Kanban on"):
            expect(len(self.calls)).to(equal(0))

        with it("should not show the CDD Kanban"):
            expect(("CDD Kanban" in panes_shown(self.page), "CDD Kanban" in pressed(self.page, "pane"))).to(equal((False, False)))

    with context("Scenario: Keep the panes another page of the repo turned off"):
        with before.all:
            # Given the guidance page of the main checkout shows every pane the page has on
            self.main = self.stack.open(self.stack.repository)
            turn_panes(self.main, on=IN_APP)
            # And a second page on graph-fixes' worktree shows the same panes on
            self.graph_fixes = self.stack.open()
            self.graph_fixes.locator("section.pane").nth(len(IN_APP) - 1).wait_for()
            # And the File Explorer was turned off in the main checkout's page after the second page read the panes
            turn_panes(self.main, on=["Story UI", "Knowledge Graph", "Content Viewer", "Node Editor"])
            self.graph_fixes_before = panes_shown(self.graph_fixes)
            # When the Person turns the Knowledge Graph app pane off in the guidance panel of the graph-fixes page
            self.graph_fixes.locator(".pane-toggle", has_text="Knowledge Graph").click()
            self.graph_fixes.wait_for_function("() => document.querySelectorAll('section.pane').length === 3")

        with it("should show the File Explorer still on in the graph-fixes page before the press"):
            expect(self.graph_fixes_before).to(equal(IN_APP))

        with it("should hold both the File Explorer and the Knowledge Graph off"):
            expect(panes_shown(self.graph_fixes)).to(equal(["Story UI", "Content Viewer", "Node Editor"]))

        with it("should open the main checkout's page and graph-fixes' each with only the Story UI, the Content Viewer and the Node Editor on"):
            pages = [self.stack.open(self.stack.repository), self.stack.open()]
            for page in pages:
                page.locator("section.pane").nth(2).wait_for()
            expect([panes_shown(page) for page in pages]).to(equal([["Story UI", "Content Viewer", "Node Editor"]] * 2))

    # Pending, not walkable (walk of 2026-12-19): the live cdd server answers every pane turned on, and nothing of the app
    # can be made to refuse it; the page-tier story test fakes the refusal.
    with _context("Scenario: Leave a pane as it was when CDD does not turn it on"):
        with it("should keep the File Explorer's switch off and hold the failure on the error icon"):
            pass
