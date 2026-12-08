"""Display Error In Every UI in a real browser, on the Files app served for real (files_app_browser.FilesStack).

Scenarios: display_error_in_every_ui_story.test.md beside this file.

Moved on 2026-12-07 from review-generated-work-in-file-viewer/explore-graph-in-files-app/explore-graph-in-files-app.story.ui_e2e_spec.py, whose notes follow.

Explore Graph In Files App in a real browser: the scenarios only the page and Monaco show, on the Files app served
for real (files_app_browser.FilesStack).

Scenarios: explore_graph_in_files_app_story.test.md. The Python tiers replay the rest from
explore-graph-in-files-app.story.shared.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from files_app_browser import GRAPH_READ_MILLISECONDS, SHOWN_MILLISECONDS, FilesStack
from space.kanban.graph_view_examples import CHECKOUT_FLOW


FIDELITIES = "stories-acceptance-tests,clean-engineering-code"


with description("Story: Show Graph Load Steps In Files App") as self:
    with before.all:
        self.stack = FilesStack()

    with after.all:
        self.stack.close()

    with context("Scenario: A failed load shows the server's reason, ready to copy for the chat"):
        with before.all:
            self.page = self.stack.open(CHECKOUT_FLOW.name, FIDELITIES)
            self.page.get_by_role("button", name="All session files").click()
            self.page.locator(".file-list, .file-tree").first.wait_for(timeout=SHOWN_MILLISECONDS)
            self.stack.cdd.stop()
            self.page.get_by_role("button", name="Graph", exact=True).click()
            # The file view says Choose a file in a note of its own, since the link names no file; the graph's note is
            # the graph view's.
            self.page.locator(".graph-problem").wait_for(timeout=GRAPH_READ_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the graph view shows the server's reason instead of loading forever"):
            expect(self.page.locator(".graph-problem").inner_text()).to(contain("did not read"))

        with it("And offers a copy of it for the chat"):
            expect(self.page.locator(".graph-problem").get_by_role("button", name="Copy for AI").count()).to(equal(1))
