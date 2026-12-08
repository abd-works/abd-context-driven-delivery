"""Fold Open Files To Selected Nodes in a real browser: the scenarios only the page and Monaco show, on the Files app
served for real (files_app_browser.FilesStack).

Scenarios: fold_and_mark_code_in_source_view_story.test.md, in fold-and-mark-code-in-source-view."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it

from files_app_browser import (
    CODE_FIDELITIES,
    DELETE_LINES,
    DELETE_TICKET_BRANCHES,
    GRAPH_READ_MILLISECONDS,
    SHOWN_MILLISECONDS,
    TICKET_CODE,
    FilesStack,
    graph_view,
    line,
    open_branches,
    select,
    settled,
    shown_lines,
)
from space.kanban.graph_view_examples import CHECKOUT_FLOW

# Interaction: the lines of the Given step function in the seed's Python story test, as they show unfolded.
GIVEN_STEP_LINES = ['    @s.given("a ticket on the board")', "    def _(world):", "        world.ticket = ticket_on_board(world)"]
# Interaction: the first lines of Ticket.close and Ticket.delete, which show while their bodies are folded.
TICKET_FIRST_LINES = ["    def close(self) -> None:", "    def delete(self, board: Board) -> None:"]
# Interaction: the editor lines of Ticket.delete in ticket.py, 5 to 9, which a selected node's orange line runs beside.
DELETE_LINE_COUNT = 5


with description("Story: Fold Open Files To Selected Nodes") as self:
    with before.all:
        self.stack = FilesStack()

    with after.all:
        self.stack.close()

    with context("Scenario: An open file unfolds only the selected node"):
        with before.all:
            self.page = self.stack.open(CHECKOUT_FLOW.name, CODE_FIDELITIES)
            graph_view(self.page)
            open_branches(self.page, "clean_engineering", "space/kanban", "Ticket")
            select(self.page, "Operation delete")
            line(self.page, "self.close()").wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the lines of Ticket.delete are unfolded"):
            unfolded = lambda: [shown for shown in shown_lines(self.page) if shown in DELETE_LINES]
            expect(settled(unfolded, lambda shown: shown == DELETE_LINES)).to(equal(DELETE_LINES))

        with it("And Ticket.close is folded to its first line"):
            hidden = lambda: [shown for shown in shown_lines(self.page) if shown == "        return None"]
            expect(settled(hidden, lambda shown: len(shown) == 1)).to(equal(["        return None"]))

    with context("Scenario: Selecting a step in a Python story test unfolds its function"):
        with before.all:
            self.page = self.stack.open(CHECKOUT_FLOW.name, CODE_FIDELITIES)
            graph_view(self.page)
            open_branches(self.page, "stories", *DELETE_TICKET_BRANCHES, "a ticket on the board is deleted")
            select(self.page, "Given given a ticket on the board")
            # The source shows unfolded while the folds are read, so the step's body shows before anything folds: the
            # folds are read first, then the lines the step opens are looked at.
            self.page.locator(".reading-folds").wait_for(state="detached", timeout=GRAPH_READ_MILLISECONDS)
            line(self.page, "world.ticket = ticket_on_board(world)").wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the function under the step's decorator is unfolded, showing its body"):
            unfolded = lambda: [shown for shown in shown_lines(self.page) if shown.strip() in {text.strip() for text in GIVEN_STEP_LINES}][:3]
            expect(settled(unfolded, lambda shown: shown == GIVEN_STEP_LINES)).to(equal(GIVEN_STEP_LINES))

        with it("And the scenario's other step functions stay folded"):
            others = lambda: [shown for shown in shown_lines(self.page) if "world.ticket.delete(world.board)" in shown or "assert ticket_left(world)" in shown]
            expect(settled(others, lambda shown: shown == [])).to(equal([]))

    with context("Scenario: A code file opens with its classes open and their members folded"):
        with before.all:
            self.page = self.stack.open(CHECKOUT_FLOW.name, CODE_FIDELITIES)
            self.page.get_by_role("button", name="List", exact=True).click()
            self.page.locator(f'button.file-entry[title="{TICKET_CODE}"]').click()
            line(self.page, "class Ticket:").wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then Ticket is unfolded, showing the first lines of its operations"):
            firsts = lambda: [shown for shown in shown_lines(self.page) if shown.strip().startswith("def ")][:2]
            expect(settled(firsts, lambda shown: shown == TICKET_FIRST_LINES)).to(equal(TICKET_FIRST_LINES))

        with it("And Ticket.close and Ticket.delete are folded to their first lines"):
            bodies = lambda: [shown for shown in shown_lines(self.page) if shown in ("        return None", *DELETE_LINES)]
            expect(settled(bodies, lambda shown: shown == [])).to(equal([]))

    with context("Scenario: A selected node is marked by one orange line beside its lines"):
        with before.all:
            self.page = self.stack.open(CHECKOUT_FLOW.name, CODE_FIDELITIES)
            graph_view(self.page)
            open_branches(self.page, "clean_engineering", "space/kanban", "Ticket")
            select(self.page, "Operation delete")
            self.page.locator(".file-selected-range").first.wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then one orange line runs beside the lines of Ticket.delete, in the margin between the line numbers and the text"):
            lefts = self.page.locator(".file-selected-range").evaluate_all("marks => marks.map(mark => Math.round(mark.getBoundingClientRect().left))")
            expect((len(lefts), len(set(lefts)))).to(equal((DELETE_LINE_COUNT, 1)))

        with it("And the text of those lines is not shaded"):
            expect(self.page.locator(".view-overlays .file-selected-range").count()).to(equal(0))
