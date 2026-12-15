"""Open Linked Sections In Place in a real browser: a callout opened and closed from its mark beside the line, on the
Files app served for real (files_app_browser.FilesStack).

Scenarios: open_links_in_place_in_content_viewer_story.test.md, in open-links-in-place-in-content-viewer."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it

from files_app_browser import (
    CODE_FIDELITIES,
    SHOWN_MILLISECONDS,
    FilesStack,
    graph_view,
    line,
    mark_on,
    marks_laid_out,
    open_branches,
    select,
    settled,
)
from space.kanban.graph_view_examples import CHECKOUT_FLOW


def callout_state(page) -> tuple[int, int]:
    """How many fold-outs are open, and how many closed labels show."""
    return (page.locator(".callout-block").count(), page.locator(".callout-label").count())


with description("Story: Open Linked Sections In Place") as self:
    with before.all:
        self.stack = FilesStack()

    with after.all:
        self.stack.close()

    # The seed's checkout-flow has no story map, so the callout here is a call's, which the same mark opens and closes; a
    # call carries no label, so the label hidden and brought back is left to the Graph app's own spec (space/guidance_panel/app/knowledge-graph/knowledge-graph-pane.test.tsx).
    with context("Scenario: A callout opens and closes from its mark beside the line"):
        with before.all:
            self.page = self.stack.open(CHECKOUT_FLOW.name, CODE_FIDELITIES)
            graph_view(self.page)
            open_branches(self.page, "clean_engineering", "space/kanban", "Ticket")
            select(self.page, "Operation delete")
            line(self.page, "self.close()").wait_for(timeout=SHOWN_MILLISECONDS)
            marks_laid_out(self.page, "self.close()")
            self.closed = callout_state(self.page)
            mark_on(self.page, "self.close()").click()
            self.opened = settled(lambda: callout_state(self.page), lambda shown: shown[0] == 1)
            mark_on(self.page, "self.close()").click()
            self.closed_again = settled(lambda: callout_state(self.page), lambda shown: shown == self.closed)

        with after.all:
            self.page.close()

        with it("Then the call's lines show under it"):
            expect(self.opened[0]).to(equal(1))

        with it("And a second press closes them again"):
            expect(self.closed_again).to(equal(self.closed))
