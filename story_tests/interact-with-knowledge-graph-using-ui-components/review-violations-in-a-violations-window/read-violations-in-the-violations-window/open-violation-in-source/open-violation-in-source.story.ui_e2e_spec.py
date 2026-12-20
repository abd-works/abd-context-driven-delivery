"""Open Violation In Source in a real browser: a broken rule in the Files app's graph view opening its lines, on the Files
app served for real (files_app_browser.FilesStack), walked by hand in the Files app first.

Scenarios: open_violation_in_source_story.test.md beside this file."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it
from files_app_browser import (
    REVIEW_MAP,
    SHOWN_MILLISECONDS,
    STORY_REVIEW,
    FilesStack,
    chosen_nodes,
    graph_view,
    line,
    markdown_shown,
    open_branches,
)


with description("Story: Open Violation In Source") as self:
    with before.all:
        self.stack = FilesStack()

    with after.all:
        self.stack.close()

    with context("Given the Files app shows story-review's graph, whose story map holds Process Ticket Archive, Handle Ticket Deletion and Delete Ticket"):
        with context("Scenario: Selecting a broken rule marks the lines it names"):
            with before.all:
                self.page = self.stack.open(STORY_REVIEW)
                markdown_shown(self.page)
                graph_view(self.page)
                open_branches(self.page, "stories", "Remove Tickets", "Retire Tickets", "Process Ticket Archive")
                story = self.page.locator('li.graph-entry:has(> .tree-row button.graph-node[title="Story Process Ticket Archive"], > section > .tree-row button.graph-node[title="Story Process Ticket Archive"])')
                story.get_by_role("button", name="Open rules", exact=True).first.click()
                story.locator('button.graph-node[title^="Rule story-name-captures-system-mechanic:"]').click()
                line(self.page, "(S) Person --> Process Ticket Archive").wait_for(timeout=SHOWN_MILLISECONDS)

            with after.all:
                self.page.close()

            with it("Then the Content Viewer shows Process Ticket Archive, from the story map"):
                expect(chosen_nodes(self.page)).to(equal([["Process Ticket Archive", REVIEW_MAP]]))
