"""Filter Step Callouts By Node Filter in a real browser: a connector left out of the graph view's node filter leaving out
what a step reaches by it, on the Files app served for real (files_app_browser.FilesStack). Each read of a file sends the
file view's filters and the session answers the callouts they show (session.file paths and node_filter); here the page,
its server and the cdd server do it for real.

Scenarios: show_callouts_beside_content_story.test.md, in show-callouts-beside-content."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it

from files_app_browser import GRAPH_READ_MILLISECONDS, SHOWN_MILLISECONDS, FilesStack, graph_view, listed_in_every_format, rendered_marks, settled
from space.kanban.graph_view_examples import CHECKOUT_FLOW, EXAMPLES_SCENARIOS

# Interaction: the fidelities the page lists: the story map, the scenarios and the code.
STORIES_AND_CODE_FIDELITIES = "stories-story-map,stories-scenarios,stories-acceptance-tests,clean-engineering-code"
# Interaction: the examples Reopen Ticket's steps observe, which name their callouts on the rendered page.
OBSERVED_EXAMPLES = ["closed ticket", "open ticket"]


def leave_out_connector(page, connector: str) -> None:
    """Chooses every connector the graph view's node filter offers but connector."""
    if page.locator('[data-testid="filter-connector"]').count() == 0:
        page.locator(".graph-filters-toggle").click()
    connectors = page.locator('[data-testid="filter-connector"]')
    connectors.locator(f'option[value="{connector}"]').wait_for(state="attached", timeout=GRAPH_READ_MILLISECONDS)
    offered = connectors.locator("option").evaluate_all("options => options.map(option => option.value)")
    connectors.select_option([each for each in offered if each != connector])


with description("Story: Filter Step Callouts By Node Filter") as self:
    with before.all:
        self.stack = FilesStack()
        self.stack.with_story_files_written()

    with after.all:
        self.stack.close()

    with context("Scenario: A connector left out of the node filter leaves out what a step reaches by it"):
        with before.all:
            self.page = self.stack.open(CHECKOUT_FLOW.name, STORIES_AND_CODE_FIDELITIES)
            listed_in_every_format(self.page, EXAMPLES_SCENARIOS)
            graph_view(self.page)
            self.page.get_by_role("button", name="Rules", exact=True).click()
            self.page.get_by_role("button", name="List", exact=True).click()
            self.page.locator(f'button.file-entry[title="{EXAMPLES_SCENARIOS}"]').click()
            self.every_connector = settled(lambda: rendered_marks(self.page), lambda marks: marks == OBSERVED_EXAMPLES, SHOWN_MILLISECONDS / 1000)
            self.page.get_by_role("button", name="Graph", exact=True).click()
            leave_out_connector(self.page, "observes")
            self.page.get_by_role("button", name="List", exact=True).click()
            self.without_observes = settled(lambda: rendered_marks(self.page), lambda marks: marks == [], SHOWN_MILLISECONDS / 1000)

        with after.all:
            self.page.close()

        with it("Given the steps' lines carry the examples they observe, closed ticket and open ticket"):
            expect(self.every_connector).to(equal(OBSERVED_EXAMPLES))

        with it("Then with observes left out of the graph view's connectors no step carries the example it observes"):
            expect(self.without_observes).to(equal([]))
