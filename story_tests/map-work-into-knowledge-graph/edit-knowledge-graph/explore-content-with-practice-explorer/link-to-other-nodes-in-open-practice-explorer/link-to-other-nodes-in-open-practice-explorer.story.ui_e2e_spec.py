"""Link To Other Nodes In Open Practice Explorer in a real browser: a scenario selected in the Files app's graph view
opening only its own lines, on the Files app served for real (files_app_browser.FilesStack).

Scenarios: link_to_other_nodes_in_open_practice_explorer_story.test.md beside this file."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it

from files_app_browser import (
    DELETE_TICKET_BRANCHES,
    SHOWN_MILLISECONDS,
    FilesStack,
    chosen_nodes,
    graph_view,
    open_branches,
    select,
    settled,
)
from space.kanban.graph_view_examples import CHECKOUT_FLOW, STEP_STORY


with description("Story: Link To Other Nodes In Open Practice Explorer") as self:
    with before.all:
        self.stack = FilesStack()

    with after.all:
        self.stack.close()

    with context("Scenario: Selecting a scenario opens only its own lines, not the examples module its example comes from"):
        with before.all:
            self.page = self.stack.open(CHECKOUT_FLOW.name)
            graph_view(self.page)
            open_branches(self.page, "stories", *DELETE_TICKET_BRANCHES)
            select(self.page, "Scenario a ticket on the board is deleted")
            self.page.locator(".chosen-node-part").first.wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the Content Viewer shows the scenario alone, in its story test"):
            expect(settled(lambda: [path for _, path in chosen_nodes(self.page)], lambda shown: shown == [STEP_STORY])).to(equal([STEP_STORY]))
