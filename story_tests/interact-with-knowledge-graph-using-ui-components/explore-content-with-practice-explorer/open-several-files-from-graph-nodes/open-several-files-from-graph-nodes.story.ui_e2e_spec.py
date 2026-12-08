"""Open Several Files From Graph Nodes in a real browser: the scenarios only the page and Monaco show, on the Files app
served for real (files_app_browser.FilesStack), and opened on another project.

Scenarios: explore_content_with_practice_explorer_story.test.md, in explore-content-with-practice-explorer."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it

from files_app_browser import (
    CODE_FIDELITIES,
    SHOWN_MILLISECONDS,
    TICKET_CODE,
    TICKET_FIRST_LINE,
    FilesStack,
    graph_view,
    line,
    lines_in_order,
    open_branches,
    open_files,
    select,
    settled,
)
from space.kanban.graph_view_examples import BOARD_CODE, CHECKOUT_FLOW


def heads_expanded(page) -> list[str]:
    return page.locator(".open-file-head").evaluate_all("heads => heads.map(head => head.getAttribute('aria-expanded'))")


with description("Story: Open Several Files From Graph Nodes") as self:
    with context("with checkout-flow's Stories and Clean Engineering files"):
        with before.all:
            self.stack = FilesStack()

        with after.all:
            self.stack.close()

        with context("Scenario: Selecting a node opens its file"):
            with before.all:
                self.page = self.stack.open(CHECKOUT_FLOW.name, CODE_FIDELITIES)
                graph_view(self.page)
                open_branches(self.page, "clean_engineering", "space/kanban", "Ticket")
                select(self.page, "Operation delete")
                line(self.page, "self.close()").wait_for(timeout=SHOWN_MILLISECONDS)

            with after.all:
                self.page.close()

            with it("Then ticket.py opens beside the file bar"):
                expect(open_files(self.page)).to(equal([TICKET_CODE]))

        with context("Scenario: Collapse one open file, then every open file"):
            with before.all:
                self.page = self.stack.open(CHECKOUT_FLOW.name, CODE_FIDELITIES)
                graph_view(self.page)
                open_branches(self.page, "clean_engineering", "space/kanban", "Ticket", "Board")
                select(self.page, "Operation delete")
                self.page.locator('button.graph-node[title="Operation reread"]').first.click(modifiers=["Control"])
                self.page.locator(f'section.open-file[aria-label="{BOARD_CODE}"]').wait_for(timeout=SHOWN_MILLISECONDS)

            with after.all:
                self.page.close()

            with it("Then board.py shows only its name once the Person collapses it, and ticket.py stays whole"):
                self.page.get_by_title(f"Collapse {BOARD_CODE} to its name").click()
                expect(settled(lambda: heads_expanded(self.page), lambda shown: shown == ["true", "false"])).to(equal(["true", "false"]))

            with it("And every open file shows only its name once the Person presses Collapse all"):
                self.page.get_by_role("button", name="Collapse all").click()
                expect(settled(lambda: heads_expanded(self.page), lambda shown: shown == ["false", "false"])).to(equal(["false", "false"]))

            with it("And every open file shows whole again once the Person presses Expand all"):
                self.page.get_by_role("button", name="Expand all").click()
                expect(settled(lambda: heads_expanded(self.page), lambda shown: shown == ["true", "true"])).to(equal(["true", "true"]))

    with context("opened on another project"):
        with before.all:
            self.stack = FilesStack.on_another_project()

        with after.all:
            self.stack.close()

        with context("Scenario: Selecting a node opens its file, Example: another project"):
            with before.all:
                self.page = self.stack.open(CHECKOUT_FLOW.name, CODE_FIDELITIES)
                graph_view(self.page)
                open_branches(self.page, "clean_engineering", "space/kanban", "Ticket")
                select(self.page, "Operation delete")
                line(self.page, "self.close()").wait_for(timeout=SHOWN_MILLISECONDS)

            with after.all:
                self.page.close()

            with it("Then that project's ticket.py opens in the source view, not the CDD checkout's"):
                expect(lines_in_order(self.page, TICKET_CODE)[0]).to(equal(TICKET_FIRST_LINE))
