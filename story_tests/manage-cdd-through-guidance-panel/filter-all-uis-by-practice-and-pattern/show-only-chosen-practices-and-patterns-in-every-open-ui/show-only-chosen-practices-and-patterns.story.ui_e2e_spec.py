"""Show Only Chosen Practices And Patterns In Every Open UI in a real browser, on the master app served for real
(filter_page_browser.FilterPageStack): the scenarios walked by hand on 2026-12-19
(.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/show-only-chosen-practices-and-patterns-in-every-open-ui/verdicts.md),
step for step with the walk's checks.

A ticket's graph widget opens the guidance page on the ticket's worktree with its session the open one
(EditorAppClient.openOn), so each example opens the page on checkout-flow's session working on that example's practices,
as the walk opened it on graph-fixes, and reads the practice trees the Knowledge Graph and the File Explorer's graph draw.
The board header opens the page on the board's own project, which this stack has no board for: that example is pending,
proven by the story test beside this file.

Scenarios: show_only_chosen_practices_and_patterns_in_every_open_ui_story.test.md beside this file."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import _it, after, before, context, description, it
from filter_page_browser import STORY_MAP, FilterPageStack, files_listed, practices_on, settled, show_files, turn_practice

STORIES_AND_DDD = ("stories", "ddd")
# Seed: a note no practice declares, beside checkout-flow's own files.
NOTES = "notes.md"
STORIES_UX_AND_CLEAN_ENGINEERING = ("stories", "ux", "clean_engineering")
ROOTS = """pane => [...pane.querySelectorAll('ul')].filter(list => !list.parentElement.closest('ul'))
    .flatMap(list => [...list.children].map(entry => entry.querySelector('.node-name')?.textContent))"""


def pane(page, title: str):
    return page.locator(".pane").filter(has=page.locator(".pane-title", has_text=title))


def graph_roots(page) -> list[str]:
    """The practice trees the Knowledge Graph draws, top to bottom."""
    return pane(page, "Knowledge Graph").evaluate(ROOTS)


def files_graph_roots(page) -> list[str]:
    """The practice trees the File Explorer's graph draws, its graph view pressed as a person presses it."""
    files = pane(page, "File Explorer")
    graph_view = files.locator('button.file-bar-view[title="Show the session\'s graph of these files"]')
    if graph_view.get_attribute("aria-pressed") != "true":
        graph_view.click()
    return files.evaluate(ROOTS)


def opened_from_widget(stack: FilterPageStack):
    """The guidance page as a ticket's graph widget opens it: on the session, every file shown."""
    page = stack.open()
    show_files(page, "All files")
    return page


with description("Story: Show Only Chosen Practices And Patterns In Every Open UI") as self:
    with context("Scenario: The graph shows only the practices of what it was opened from | billing-report's graph widget | Stories, DDD"):
        with before.all:
            # Given billing-report has Stories and DDD enabled
            self.stack = FilterPageStack(practices=STORIES_AND_DDD)
            # When the Person opens the knowledge graph from billing-report's graph widget
            self.page = opened_from_widget(self.stack)
            self.in_graph = settled(lambda: graph_roots(self.page), lambda roots: bool(roots))
            self.in_files = settled(lambda: files_graph_roots(self.page), lambda roots: bool(roots))

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()

        with it("Then the graph shows the Stories, DDD trees"):
            expect(self.in_graph).to(equal(list(STORIES_AND_DDD)))

        with it("And it shows no tree of a practice not listed, in the File Explorer's graph either"):
            expect(self.in_files).to(equal(list(STORIES_AND_DDD)))

    with context("Scenario: The graph shows only the practices of what it was opened from | checkout-flow's graph widget | Stories, UX, Clean Engineering"):
        with before.all:
            # Given checkout-flow has Stories, UX and Clean Engineering enabled
            self.stack = FilterPageStack(practices=STORIES_UX_AND_CLEAN_ENGINEERING)
            # When the Person opens the knowledge graph from checkout-flow's graph widget
            self.page = opened_from_widget(self.stack)
            self.in_graph = settled(lambda: graph_roots(self.page), lambda roots: bool(roots))
            self.in_files = settled(lambda: files_graph_roots(self.page), lambda roots: bool(roots))

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()

        with it("Then the graph shows the Stories, UX, Clean Engineering trees"):
            expect(self.in_graph).to(equal(list(STORIES_UX_AND_CLEAN_ENGINEERING)))

        with it("And it shows no tree of a practice not listed, in the File Explorer's graph either"):
            expect(self.in_files).to(equal(list(STORIES_UX_AND_CLEAN_ENGINEERING)))

    with context("Scenario: The graph shows only the practices of what it was opened from | the board header | Stories, DDD, UX, Clean Engineering, BDD"):
        with _it("Then the graph shows every practice's tree (the board header opens the page on the board's own project, which this stack has no board for; the story test proves it)"):
            pass

    with context("Scenario: A practice turned off leaves every open pane"):
        with before.all:
            # Given the guidance page is open on checkout-flow with DDD turned on beside its practices and every file shown
            self.stack = FilterPageStack(practices=STORIES_UX_AND_CLEAN_ENGINEERING)
            self.page = opened_from_widget(self.stack)
            turn_practice(self.page, "DDD", True)
            # And the Knowledge Graph app and the File Explorer's graph both show the DDD tree
            self.before = (settled(lambda: graph_roots(self.page), lambda roots: "ddd" in roots),
                           settled(lambda: files_graph_roots(self.page), lambda roots: "ddd" in roots))
            # When the Person turns DDD off in the guidance panel
            turn_practice(self.page, "DDD", False)

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()

        with it("Then the Knowledge Graph app shows no DDD tree"):
            after_off = settled(lambda: graph_roots(self.page), lambda roots: "ddd" not in roots)
            expect(("ddd" in self.before[0], "ddd" in after_off)).to(equal((True, False)))

        with it("And the File Explorer's graph shows no DDD tree"):
            after_off = settled(lambda: files_graph_roots(self.page), lambda roots: "ddd" not in roots)
            expect(("ddd" in self.before[1], "ddd" in after_off)).to(equal((True, False)))


    with context("Scenario: Every practice turned off lists no file of a practice"):
        with before.all:
            # Given the File Explorer lists checkout-flow's Session files, story-map.md among them
            self.stack = FilterPageStack(more_files={NOTES: "# Notes\n\nWhat the shop's owner said.\n"})
            self.page = self.stack.open()
            show_files(self.page, "Session files")
            self.before = settled(lambda: files_listed(self.page), lambda listed: STORY_MAP in listed)
            # When the Person turns every practice off in the guidance panel
            for practice in practices_on(self.page):
                turn_practice(self.page, practice, False)
            self.after_off = settled(lambda: files_listed(self.page), lambda listed: STORY_MAP not in listed)

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()

        with it("Given the File Explorer lists checkout-flow's Session files, story-map.md among them"):
            expect(STORY_MAP in self.before).to(equal(True))

        with it("Then the File Explorer lists no file of a practice, story-map.md gone"):
            expect((practices_on(self.page), STORY_MAP in self.after_off)).to(equal(([], False)))

        with it("And it lists notes.md, which no practice declares"):
            expect(NOTES in self.after_off).to(equal(True))
