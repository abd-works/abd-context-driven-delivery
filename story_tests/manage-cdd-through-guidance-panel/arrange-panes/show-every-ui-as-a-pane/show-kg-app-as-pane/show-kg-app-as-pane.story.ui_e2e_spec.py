"""Show KG App As Pane in a real browser, on the master app served for real (guidance_page_browser.GuidancePageStack),
step for step as the walk of 2026-12-19 drove it
(.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/show-kg-app-as-pane/), with the same
checks. graph-fixes stands at Specification, so its story Add Book is given one scenario (SCENARIOS) for the stage to
show, as the live repository's stories have. A scenario the walk found not walkable is pending, with its reason first.

Scenarios: show_every_ui_as_a_pane_story.test.md in the folder above."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect
from guidance_page_browser import GRAPH_READ_MILLISECONDS, GuidancePageStack, epics_shown, turn_panes
from guidance_page_project import EPICS, GRAPH_FIXES, MAIN
from mamba import _context, after, before, context, description, it

SCENARIOS = ("story_tests/fix-graph/fill-cart/fill_cart_story.test.md", """# Epic: Fill Cart

## Story: Add Book

#### Scenario: Add one book

*Given* the cart is empty
*When* the Customer adds a book
*Then* the cart holds that book
""")
GRAPH = 'section.pane[aria-label="Knowledge Graph"]'
# What the Knowledge Graph app draws on its own and the pane leaves to the guidance panel, by the name a person reads.
OWN_CONTROLS = re.compile(r"Filters|Violations|Rules|Connectors|Practices|Patterns|Node types|Source", re.IGNORECASE)

with description("Story: Show KG App As Pane") as self:
    with before.all:
        self.stack = GuidancePageStack()
        file = self.stack.worktree / SCENARIOS[0]
        file.parent.mkdir(parents=True)
        file.write_text(SCENARIOS[1], encoding="utf-8")

    with after.all:
        if getattr(self, "stack", None) is not None:
            self.stack.close()

    with context("Scenario: Show the Knowledge Graph app under the panel with the panel's practices"):
        with before.all:
            # Given the Knowledge Graph app pane is on, graph-fixes with Stories and Clean Engineering on
            earlier = self.stack.open()
            turn_panes(earlier, on=["Knowledge Graph"])
            earlier.close()
            # When the Person opens the guidance page
            self.page = self.stack.open()
            self.page.locator(f"{GRAPH} .tree li").first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
            self.pane = self.page.locator(GRAPH)

        with it("should show the practice trees of Stories and Clean Engineering only, the practices the panel has on"):
            roots = self.pane.locator(".tree > li > * .node-name, .tree > li .node-name").all_inner_texts()
            expect([root for root in roots if root in ("stories", "clean_engineering", "ux", "ddd", "bdd")]).to(equal(["stories", "clean_engineering"]))

        with it("should draw none of the app's own filters, lists, switches or session choice"):
            own = [name for name in self.pane.get_by_role("button").all_inner_texts() if OWN_CONTROLS.search(name)]
            others = (self.pane.locator("nav, select, [role=combobox], .toast, .failure-toast").count(), self.pane.get_by_role("switch").count())
            expect((own, others)).to(equal(([], (0, 0))))

        with it("should draw one sync toggle, the pane header's"):
            expect((self.pane.locator(".window-sync-bar").count(), self.pane.locator(".pane-sync .window-sync-bar").count())).to(equal((1, 1)))

    with context("Scenario: Load the graph of the session the panel switches to"):
        with before.all:
            # Given the Knowledge Graph app pane is on, showing the graph of graph-fixes: its epics, with Discovery turned
            # on beside Specification, as the walk's session showed its stories (at Specification alone the Stories tree
            # has no entry to open, its scenarios files being read only under an opened sub-epic)
            self.page = self.stack.open()
            self.page.locator(".stage-toggle", has_text="Discovery").click()
            self.page.locator('.stage-toggle[aria-pressed="true"]', has_text="Discovery").wait_for()
            self.before_switch = epics_shown(self.page, EPICS[GRAPH_FIXES])
            # When the Person switches to the repo's main session in the guidance panel
            self.page.get_by_label("Session", exact=True).select_option(MAIN)

        with it("should show the graph of graph-fixes until the switch"):
            expect((EPICS[GRAPH_FIXES] in self.before_switch, EPICS[MAIN] in self.before_switch)).to(equal((True, False)))

        with it("should show the graph of the main session, and none of graph-fixes'"):
            shown = epics_shown(self.page, EPICS[MAIN])
            expect(shown).to(contain(EPICS[MAIN]))
            expect(shown).not_to(contain(EPICS[GRAPH_FIXES]))

    # Pending, not walkable (walk of 2026-12-19): moving the served worktree to another commit is a hot deploy of the
    # person's live app, which no robot makes; the spec's own page is served by Vite from this checkout, not a deploy.
    with _context("Scenario: The page loads again in full when the code it is served from changes"):
        with it("should load the page again in full once, after its files stop changing"):
            pass
