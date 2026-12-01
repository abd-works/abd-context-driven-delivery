"""A node's source as the graph's source view opens it: the folds of a markdown node's headings, read as every reader of
markdown reads them (harness/markdown MarkdownText.sections), so the source view folds by them instead of searching the
text for headings itself."""

from types import SimpleNamespace

from expects import equal, expect
from mamba import context, description, it

from harness.graph.explorer import NodeSource

# Seed: a story map's scenarios node, its text from line 3 of its file: ## Story on line 3 holds the scenario on line 5,
# whose code block holds a line that reads as a heading.
SCENARIOS_TEXT = "## Story: Delete Ticket\n\n#### Scenario: a ticket is deleted\n```\n# not a heading\n```\n*Then* it is gone\n"
CODE_TEXT = "# A comment, not a heading\ndef delete(self):\n    return None\n"


def source_of(file: str, text: str, start_line: int) -> NodeSource:
    source = SimpleNamespace(file=file, text=text, start_line=start_line, end_line=start_line + text.count("\n") - 1)
    return NodeSource(SimpleNamespace(node_id=file, name=file, type="Scenario", source=source))


with description("a node's source"):
    with context("that is read from line 3 of a markdown file"):
        with it("should fold each heading over its section, numbered as the file's lines, the one in the code block left out"):
            folds = source_of("story_tests/remove_tickets_story.test.md", SCENARIOS_TEXT, 3).heading_folds
            expect([(fold.anchor, fold.start_line, fold.end_line) for fold in folds]).to(equal([("story-delete-ticket", 3, 9), ("scenario-a-ticket-is-deleted", 5, 9)]))

    with context("that is read from a code file, whose comments open with #"):
        with it("should fold no heading"):
            expect(source_of("space/kanban/ticket.py", CODE_TEXT, 1).heading_folds).to(equal([]))
