"""Render Practice Graph In Practice Explorer in a real browser, on the Files app served for real
(files_app_browser.FilesStack): the scenarios only the page and Monaco show, on this CDD checkout, on a project that
measures its code, and opened on another project.

Scenarios: render_practice_graph_in_practice_explorer_story.test.md beside this file."""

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
    chosen_nodes,
    graph_view,
    line,
    open_branches,
    select,
    settled,
    shown_lines,
)
from space.kanban.graph_view_examples import BOARD_CODE, CHECKOUT_FLOW


# Interaction: the lines of Board.reread, from board.py, as they open in place under the call that names them.
REREAD_LINES = "    def reread(self) -> None:"
# Interaction: the practice trees the graph view draws for checkout-flow's Stories and Clean Engineering files.
PRACTICE_TREES = ["Practice clean_engineering", "Practice stories"]
# Interaction: the operations of the project's class Ticket, as its graph holds them.
TICKET_OPERATIONS = ["Operation close", "Operation delete"]


def metrics_said(entry) -> list[str]:
    """The metrics shown under one entry of the graph tree, each as the graph says it."""
    return entry.locator('li.graph-entry[data-kind="Metric"] .node-name').all_inner_texts()


def practice_trees(page) -> list[str]:
    return sorted(page.locator('button.graph-node[title^="Practice "]').evaluate_all("nodes => nodes.map(node => node.title)"))


with description("Story: Render Practice Graph In Practice Explorer") as self:
    with context("with checkout-flow's Stories and Clean Engineering files"):
        with before.all:
            self.stack = FilesStack()

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()
                self.stack = None

        with context("Scenario: The graph view shows the practice trees of the listed files"):
            with before.all:
                self.page = self.stack.open(CHECKOUT_FLOW.name)
                graph_view(self.page)

            with after.all:
                self.page.close()

            with it("Then the file bar shows the Stories and Clean Engineering practice trees"):
                expect(practice_trees(self.page)).to(equal(PRACTICE_TREES))

        with context("Scenario: Selecting a related node opens the related node alone, in its own file"):
            with context("Given Ticket.delete is selected and ticket.py is open"):
                with before.all:
                    self.page = self.stack.open(CHECKOUT_FLOW.name)
                    graph_view(self.page)
                    open_branches(self.page, "clean_engineering", "space/kanban", "Ticket", "delete", "invokes")
                    select(self.page, "Operation delete")
                    self.page.locator(".chosen-node-path", has_text=TICKET_CODE).wait_for(timeout=SHOWN_MILLISECONDS)

                with after.all:
                    self.page.close()

                with context("that the Person selects Board.reread under Ticket.delete's invokes"):
                    with before.all:
                        self.page.locator('li.graph-entry[data-kind="invokes"] button.graph-node[title="Operation reread"]').first.click()
                        self.page.locator(".chosen-node-path", has_text=BOARD_CODE).wait_for(timeout=SHOWN_MILLISECONDS)
                        line(self.page, REREAD_LINES.strip()).wait_for(timeout=SHOWN_MILLISECONDS)

                    with it("Then the Content Viewer shows the lines of Board.reread, from board.py"):
                        expect(shown_lines(self.page)).to(equal(["    def reread(self) -> None:", "        return None"]))

                    with it("But Ticket.delete, in ticket.py, no longer shows"):
                        expect(chosen_nodes(self.page)).to(equal([["reread", BOARD_CODE]]))

    with context("on a project that measures its code"):
        with before.all:
            self.stack = FilesStack.on_a_project_that_measures_its_code()

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()
                self.stack = None

        with context("Scenario: An operation lists its metrics, each with its value and its limit"):
            with context("Given the Files app shows checkout-flow's graph with Ticket opened"):
                with before.all:
                    self.page = self.stack.open(CHECKOUT_FLOW.name)
                    graph_view(self.page)
                    open_branches(self.page, "clean_engineering", "space/kanban", "Ticket")

                with after.all:
                    self.page.close()

                with context("that the Person opens Ticket.delete and its metrics group"):
                    with before.all:
                        open_branches(self.page, "delete")
                        self.delete = self.page.locator("li.graph-entry").filter(has=self.page.locator('button.graph-node[title="Operation delete"]')).last
                        self.delete.get_by_role("button", name="Open metrics", exact=True).first.click()
                        self.delete.locator('li.graph-entry[data-kind="Metric"]').first.wait_for(timeout=GRAPH_READ_MILLISECONDS)

                    with it("Then the metrics group holds the lines of Ticket.delete, 5, with the limit 50"):
                        expect(metrics_said(self.delete)).to(contain("lines in a function: 5, limit 50"))

                    with it("And the parameters Ticket.delete takes, 1, with the limit 3"):
                        expect(metrics_said(self.delete)).to(contain("parameters a function takes: 1, limit 3"))

    with context("opened on another project"):
        with before.all:
            self.stack = FilesStack.on_another_project()

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()
                self.stack = None

        with context("Scenario: The graph view shows the practice trees of the listed files, Example: another project"):
            with before.all:
                self.page = self.stack.open(CHECKOUT_FLOW.name)
                graph_view(self.page)

            with after.all:
                self.page.close()

            with it("Then the file bar shows the Stories and Clean Engineering practice trees"):
                expect(practice_trees(self.page)).to(equal(PRACTICE_TREES))

            with it("And they are that project's graph, whose class Ticket holds close and delete alone, not the CDD checkout's Ticket"):
                open_branches(self.page, "clean_engineering", "space/kanban", "Ticket")
                operations = lambda: sorted(self.page.locator('button.graph-node[title^="Operation "]').evaluate_all("nodes => nodes.map(node => node.title)"))
                expect(settled(operations, lambda shown: bool(shown))).to(equal(TICKET_OPERATIONS))
