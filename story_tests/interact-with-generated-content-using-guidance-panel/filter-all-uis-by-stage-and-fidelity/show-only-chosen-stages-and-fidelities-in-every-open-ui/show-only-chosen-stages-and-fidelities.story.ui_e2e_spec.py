"""Show Only Chosen Stages And Fidelities In Every Open UI in a real browser, on the Files app served for real (files_app_browser.FilesStack).

Scenarios: show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md beside this file.

Moved on 2026-12-07 from review-generated-work-in-file-viewer/explore-graph-in-files-app/explore-graph-in-files-app.story.ui_e2e_spec.py, whose notes follow.

Explore Graph In Files App in a real browser: the scenarios only the page and Monaco show, on the Files app served
for real (files_app_browser.FilesStack).

Scenarios: explore_graph_in_files_app_story.test.md. The Python tiers replay the rest from
explore-graph-in-files-app.story.shared.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it
from files_app_browser import GRAPH_READ_MILLISECONDS, FilesStack, graph_view, open_branches, settled
from space.kanban.graph_view_examples import CHECKOUT_FLOW


def node_titles(page, kind: str) -> list[str]:
    return sorted(page.locator(f'button.graph-node[title^="{kind} "]').evaluate_all("nodes => nodes.map(node => node.title)"))


def filter_to_operations(page) -> None:
    """Filters the graph to operations and waits until the trees are read again for it, when the practice roots show
    without the classes the filter leaves out."""
    page.locator(".graph-filters-toggle").click()
    page.select_option('[data-testid="filter-node"]', ["Operation"])
    page.locator("ul.graph-tree").wait_for(timeout=GRAPH_READ_MILLISECONDS)
    page.wait_for_function("() => !document.querySelector('[data-testid=load-meter]')", timeout=GRAPH_READ_MILLISECONDS)


FIDELITIES = "stories-acceptance-tests,clean-engineering-code"


with description("Story: Filter Graph By Node Type And Connector In Files App") as self:
    with before.all:
        self.stack = FilesStack()

    with after.all:
        self.stack.close()

    with context("Scenario: Choosing a node type keeps only those nodes"):
        with before.all:
            self.page = self.stack.open(CHECKOUT_FLOW.name, FIDELITIES)
            graph_view(self.page)
            filter_to_operations(self.page)
            open_branches(self.page, "clean_engineering", "space/kanban", "Ticket", "Board")

        with after.all:
            self.page.close()

        with it("Then the Clean Engineering tree holds Ticket.close, Ticket.delete and Board.reread, and no other member"):
            expected = ["Operation close", "Operation delete", "Operation reread"]
            expect(settled(lambda: node_titles(self.page, "Operation"), lambda shown: shown == expected)).to(equal(expected))

    with context("Scenario: Changing the file list keeps the node filter"):
        with before.all:
            self.page = self.stack.open(CHECKOUT_FLOW.name, FIDELITIES)
            self.page.get_by_role("button", name="Graph", exact=True).click()
            self.page.locator("ul.graph-tree").wait_for(timeout=GRAPH_READ_MILLISECONDS)
            filter_to_operations(self.page)
            self.page.get_by_role("button", name="All session files").click()
            self.page.locator("ul.graph-tree").wait_for(timeout=GRAPH_READ_MILLISECONDS)
            open_branches(self.page, "clean_engineering", "space/kanban", "Board")

        with after.all:
            self.page.close()

        with it("Then Board.reread joins the Clean Engineering tree"):
            expect(settled(lambda: node_titles(self.page, "Operation"), lambda shown: shown == ["Operation reread"])).to(equal(["Operation reread"]))

        with it("And the graph stays filtered to operations"):
            expect(self.page.locator('[data-testid="filter-node"]').evaluate("select => [...select.selectedOptions].map(option => option.value)")).to(equal(["Operation"]))
