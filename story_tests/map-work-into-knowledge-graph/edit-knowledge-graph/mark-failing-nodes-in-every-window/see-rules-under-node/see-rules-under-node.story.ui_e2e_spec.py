"""See Rules Under Node in a real browser: the Files app's Violations switch keeping only the nodes that break a rule, on
the Files app served for real (files_app_browser.FilesStack), walked by hand in the Files app first.

Scenarios: see_rules_under_node_story.test.md beside this file."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it
from files_app_browser import (
    GRAPH_READ_MILLISECONDS,
    STORY_REVIEW,
    FilesStack,
    graph_view,
    markdown_shown,
    REVIEW_MAP,
    open_branches,
    rules_shown,
    settled,
    validated,
)


# Interaction: the stories the graph view keeps with the Violations switch on: the two that open with a generic verb.
VIOLATING_STORIES = ["Story Handle Ticket Deletion", "Story Process Ticket Archive"]


def story_titles(page) -> list[str]:
    """The stories the graph view marks as breaking a rule (the Rules switch no longer narrows the tree to them)."""
    return sorted(page.locator('button.graph-node.tree-violating[title^="Story "]').evaluate_all("nodes => nodes.map(node => node.title)"))


with description("Story: See Rules Under Node") as self:
    with before.all:
        self.stack = FilesStack()

    with after.all:
        self.stack.close()

    with context("Given the Files app shows story-review's graph, whose story map holds Process Ticket Archive, Handle Ticket Deletion and Delete Ticket"):
        with context("Scenario: The Violations switch keeps only nodes that break a rule"):
            with before.all:
                self.page = self.stack.open(STORY_REVIEW)
                markdown_shown(self.page)
                validated(self.page, REVIEW_MAP)
                graph_view(self.page)
                rules_shown(self.page, "STORY MAP")
                self.page.locator('button.graph-node[title="Practice stories"]').wait_for(timeout=GRAPH_READ_MILLISECONDS)
                open_branches(self.page, "stories", "Remove Tickets", "Retire Tickets")

            with after.all:
                self.page.close()

            with it("Then the graph view keeps Process Ticket Archive and Handle Ticket Deletion, and not Delete Ticket"):
                expect(settled(lambda: story_titles(self.page), lambda shown: shown == VIOLATING_STORIES)).to(equal(VIOLATING_STORIES))
