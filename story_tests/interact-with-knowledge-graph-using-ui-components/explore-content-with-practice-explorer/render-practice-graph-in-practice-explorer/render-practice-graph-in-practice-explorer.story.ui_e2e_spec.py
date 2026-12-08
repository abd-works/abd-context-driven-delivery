"""Render Practice Graph In Practice Explorer in a real browser, on the Files app served for real (files_app_browser.FilesStack).

Scenarios: render_practice_graph_in_practice_explorer_story.test.md beside this file.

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
from files_app_browser import (
    GRAPH_READ_MILLISECONDS,
    SHOWN_MILLISECONDS,
    TICKET_CODE,
    FilesStack,
    graph_view,
    line,
    marked_lines,
    open_branches,
    open_files,
    select,
)
from space.kanban.graph_view_examples import BOARD_CODE, CHECKOUT_FLOW


# Interaction: the lines of Board.reread, from board.py, as they open in place under the call that names them.
REREAD_LINES = "    def reread(self) -> None:"


def metrics_said(entry) -> list[str]:
    """The metrics shown under one entry of the graph tree, each as the graph says it."""
    return entry.locator('li.graph-entry[data-kind="Metric"] .node-name').all_inner_texts()


FIDELITIES = "stories-acceptance-tests,clean-engineering-code"


with description("Story: Follow Relationships Under Node In Files App") as self:
    with before.all:
        self.stack = FilesStack()

    with after.all:
        self.stack.close()

    with context("Scenario: Selecting a related node opens the related node alone, in its own file"):
        with context("Given Ticket.delete is selected and ticket.py is open"):
            with before.all:
                self.page = self.stack.open(CHECKOUT_FLOW.name, FIDELITIES)
                graph_view(self.page)
                open_branches(self.page, "clean_engineering", "space/kanban", "Ticket", "delete", "invokes")
                select(self.page, "Operation delete")
                self.page.locator(f'section.open-file[aria-label="{TICKET_CODE}"]').wait_for(timeout=SHOWN_MILLISECONDS)

            with after.all:
                self.page.close()

            with context("When the Person selects Board.reread under Ticket.delete's invokes"):
                with before.all:
                    self.page.locator('li.graph-entry[data-kind="invokes"] button.graph-node[title="Operation reread"]').first.click()
                    self.page.locator(f'section.open-file[aria-label="{BOARD_CODE}"]').wait_for(timeout=SHOWN_MILLISECONDS)
                    line(self.page, REREAD_LINES.strip()).wait_for(timeout=SHOWN_MILLISECONDS)

                with it("Then board.py opens at Board.reread"):
                    expect(marked_lines(self.page, BOARD_CODE)).to(equal(["    def reread(self) -> None:", "        return None"]))

                with it("But ticket.py, which holds Ticket.delete, is no longer open"):
                    expect(open_files(self.page)).to(equal([BOARD_CODE]))


with description("Story: Follow Relationships Under Node In Files App, on a project that measures its code") as self:
    with before.all:
        self.stack = FilesStack.on_a_project_that_measures_its_code()

    with after.all:
        self.stack.close()

    with context("Scenario: An operation lists its metrics, each with its value and its limit"):
        with context("Given the Files app shows checkout-flow's graph with Ticket opened"):
            with before.all:
                self.page = self.stack.open(CHECKOUT_FLOW.name, FIDELITIES)
                graph_view(self.page)
                open_branches(self.page, "clean_engineering", "space/kanban", "Ticket")

            with after.all:
                self.page.close()

            with context("When the Person opens Ticket.delete and its metrics group"):
                with before.all:
                    open_branches(self.page, "delete")
                    self.delete = self.page.locator("li.graph-entry").filter(has=self.page.locator('button.graph-node[title="Operation delete"]')).last
                    self.delete.get_by_role("button", name="Open metrics", exact=True).first.click()
                    self.delete.locator('li.graph-entry[data-kind="Metric"]').first.wait_for(timeout=GRAPH_READ_MILLISECONDS)

                with it("Then the metrics group holds the lines of Ticket.delete, 5, with the limit 50"):
                    expect(metrics_said(self.delete)).to(contain("lines in a function: 5, limit 50"))

                with it("And the parameters Ticket.delete takes, 1, with the limit 3"):
                    expect(metrics_said(self.delete)).to(contain("parameters a function takes: 1, limit 3"))
