"""Notify Panes Of Change in a real browser, on the master app served for real (guidance_page_browser.GuidancePageStack),
step for step as the walk of 2026-12-19 drove it
(.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/notify-panes-of-change/), with the
same checks: the page's calls counted while a stage is turned on, a story chosen in the Knowledge Graph made the parent,
and a story renamed in the Knowledge Graph and read in every other pane. The walk used the live repository's stories;
here graph-fixes' story Add Book, given one scenario of its own (SCENARIOS), stands in for them.

Scenarios: choose_panes_to_show_story.test.md in the folder above."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect
from guidance_page_browser import GRAPH_READ_MILLISECONDS, GuidancePageStack, epics_shown, turn_panes
from guidance_page_project import EPICS, GRAPH_FIXES, STORY_MAP
from mamba import after, before, context, description, it

STORY = "Add Book"
RENAMED = "Add Books"
SCENARIO = "Add one book"
# The scenarios of graph-fixes' story Add Book, in its sub-epic's folder, where the story map finds them.
SCENARIOS = ("story_tests/fix-graph/fill-cart/fill_cart_story.test.md", f"""# Epic: Fill Cart

## Story: {STORY}

#### Scenario: {SCENARIO}

*Given* the cart is empty
*When* the Customer adds a book
*Then* the cart holds that book
""")
# A wait for something that must not come: longer than a pane takes to read again after a change.
NOTHING_MORE_WITHIN_MILLISECONDS = 3_000


def calls_of(page) -> list[str]:
    """Every call the page sends from now on, by its path, kept in the list returned."""
    calls: list[str] = []
    page.on("request", lambda request: calls.append(request.url.split("?")[0].split("/", 3)[-1]) if request.resource_type in ("fetch", "xhr") else None)
    return calls


def stage(page, title: str) -> None:
    """Turns the stage titled title on or off in the guidance panel and waits until its switch shows it."""
    switch = page.locator(".stage-toggle", has_text=title)
    was = switch.get_attribute("aria-pressed")
    switch.click()
    page.locator(".stage-toggle", has_text=title).and_(page.locator(f'[aria-pressed="{"false" if was == "true" else "true"}"]')).wait_for()


def opened_in_graph(page, *names: str) -> None:
    """Opens each named entry of the Knowledge Graph's Stories tree in turn, from the epic down."""
    epics_shown(page, EPICS[GRAPH_FIXES])
    for name in names:
        closed = page.get_by_role("button", name=f"Expand {name}", exact=True)
        closed.or_(page.get_by_role("button", name=f"Collapse {name}", exact=True)).first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
        if closed.count():
            closed.first.click()


def graph_names(page) -> list[str]:
    return page.locator('section.pane[aria-label="Knowledge Graph"] .tree .node-name').all_inner_texts()


def story_ui(page):
    return page.frame_locator("iframe.story-ui-pane")


def scenarios_in_story_ui(page) -> list[str]:
    return story_ui(page).locator(".scenario-name-input:visible").evaluate_all("inputs => inputs.map(input => input.value)")


with description("Story: Notify Panes Of Change") as self:
    with before.all:
        self.stack = GuidancePageStack()
        file = self.stack.worktree / SCENARIOS[0]
        file.parent.mkdir(parents=True)
        file.write_text(SCENARIOS[1], encoding="utf-8")

    with after.all:
        if getattr(self, "stack", None) is not None:
            self.stack.close()

    with context("Scenario: Tell every pane when a filter changes"):
        with before.all:
            # Given the session filtered to Discovery, showing only Discovery work, with the Story UI and the Knowledge
            # Graph app on, and the story Add Book open in both
            # Graph-fixes stands at Specification: Discovery is turned on, the story opened in both panes while its
            # scenario shows, then Specification turned off, as the walk came to Discovery only from another stage.
            self.page = self.stack.open()
            turn_panes(self.page, on=["Story UI", "Knowledge Graph"])
            stage(self.page, "Discovery")
            opened_in_graph(self.page, EPICS[GRAPH_FIXES], "Fill Cart", STORY)
            self.page.locator('section.pane[aria-label="Knowledge Graph"] .tree .node-name', has_text=SCENARIO).wait_for(timeout=GRAPH_READ_MILLISECONDS)
            story_ui(self.page).get_by_text(STORY).first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
            story_ui(self.page).get_by_role("button", name="Expand All").click()
            story_ui(self.page).locator(".scenario-name-input").first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
            stage(self.page, "Specification")
            # The panes take a few seconds to drop a stage turned off (card 9b39e3b56078); the wait fails past a minute.
            story_ui(self.page).locator(".scenario-name-input").first.wait_for(state="hidden", timeout=GRAPH_READ_MILLISECONDS)
            self.page.wait_for_timeout(NOTHING_MORE_WITHIN_MILLISECONDS)
            self.discovery_only = (SCENARIO in graph_names(self.page), scenarios_in_story_ui(self.page))
            self.calls = calls_of(self.page)
            # When the Person turns the Specification stage on in the guidance panel
            stage(self.page, "Specification")
            self.page.locator('section.pane[aria-label="Knowledge Graph"] .tree .node-name', has_text=SCENARIO).wait_for(timeout=GRAPH_READ_MILLISECONDS)
            story_ui(self.page).locator(".scenario-name-input").first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
            self.page.wait_for_timeout(NOTHING_MORE_WITHIN_MILLISECONDS)

        with it("should show neither pane the story's scenario while only Discovery is chosen"):
            expect(self.discovery_only).to(equal((False, [])))

        with it("should send the filter once, and have the Knowledge Graph read its trees once and the Story UI not at all"):
            told = [call for call in self.calls if "toggle-guidance" in call or "toggle_guidance" in call]
            trees = [call for call in self.calls if "graph-trees" in call or "graph_trees" in call]
            story_map = [call for call in self.calls if "story-map" in call or "open-in-session" in call]
            # The calls named by their last part, so a failure lists what was read: the walk saw one of each.
            expect((len(told), [call.rsplit("/", 1)[-1] for call in trees], len(story_map))).to(equal((1, ["graph-trees"], 0)))

        with it("should show the story's scenario in the Story UI and in the Knowledge Graph, under its open story"):
            expect((SCENARIO in graph_names(self.page), scenarios_in_story_ui(self.page))).to(equal((True, [SCENARIO])))

        with it("should send nothing from one pane to the other"):
            # The panes are of one page: anything one sent the other would cross the page's server as a call of its own.
            between = [call for call in self.calls if "story-ui" in call or "knowledge-graph" in call]
            expect(between).to(equal([]))

    with context("Scenario: Tell the following panes when the parent selects"):
        with before.all:
            # Given the File Explorer and the Knowledge Graph app are on, the Knowledge Graph the parent and the File
            # Explorer following it
            self.page = self.stack.open()
            turn_panes(self.page, on=["Knowledge Graph", "File Explorer"])
            sync = self.page.locator('section.pane[aria-label="Knowledge Graph"] .window-sync-bar')
            for _ in range(3):
                if sync.get_attribute("aria-label") == "Sync this window: Parent":
                    break
                sync.click()
                self.page.wait_for_timeout(300)
            self.parent = sync.get_attribute("aria-label")
            self.follows = self.page.locator('section.pane[aria-label="File Explorer"] .window-sync-bar').get_attribute("aria-label")
            opened_in_graph(self.page, EPICS[GRAPH_FIXES], "Fill Cart")
            # When the Person selects the story Add Book in the Knowledge Graph app, the parent pane
            self.page.locator('section.pane[aria-label="Knowledge Graph"] .tree .node-name', has_text=STORY).first.click()

        with it("should make the Knowledge Graph the parent, and the File Explorer follow it"):
            expect((self.parent, self.follows)).to(equal(("Sync this window: Parent", "Sync this window: Child")))

        with it("should have the File Explorer mark .context/story-map.md, the file that holds Add Book"):
            marked = self.page.locator('section.pane[aria-label="File Explorer"] .file-entry[aria-current="true"]')
            marked.first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
            expect((marked.count(), marked.first.get_attribute("title"))).to(equal((1, STORY_MAP)))

    with context("Scenario: Tell every pane when the graph is edited"):
        with before.all:
            # Given the File Explorer, the Story UI and the Knowledge Graph app are on, each showing the story Add Book
            self.page = self.stack.open()
            turn_panes(self.page, on=["Story UI", "Knowledge Graph", "File Explorer"])
            opened_in_graph(self.page, EPICS[GRAPH_FIXES], "Fill Cart")
            story_ui(self.page).get_by_text(STORY).first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
            # When the Person renames the story Add Book to Add Books, from the Knowledge Graph as the walk did
            self.page.locator('section.pane[aria-label="Knowledge Graph"] .tree .node-name-view', has_text=STORY).first.dblclick()
            name = self.page.get_by_label("New name", exact=True)
            name.fill(RENAMED)
            name.press("Enter")

        with it("should show the story as Add Books in the Knowledge Graph"):
            self.page.locator('section.pane[aria-label="Knowledge Graph"] .tree .node-name', has_text=RENAMED).first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
            expect(graph_names(self.page)).to(contain(RENAMED))

        with it("should show the story as Add Books in the Story UI"):
            # The walk saw the Story UI take 6 to 15 s to show a rename; the wait allows it, and fails past it.
            story_ui(self.page).get_by_text(RENAMED, exact=True).first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
            expect(story_ui(self.page).get_by_text(STORY, exact=True).count()).to(equal(0))

        with it("should write the new name to .context/story-map.md, the file the File Explorer lists"):
            expect((self.stack.worktree / STORY_MAP).read_text(encoding="utf-8")).to(contain(f"Customer --> [{RENAMED}]("))
