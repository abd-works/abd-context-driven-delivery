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


# Seed: Lamp.switch_on, in desk/lamp.py below the class Bulb on lines 1 to 3, calls Bulb.light on lines 14 and 15, and Lamp reaches the
# class Bulb on line 8, as the graph's invokes and dependsOn edges keep those lines (named_on).
BULB = SimpleNamespace(node_id="desk/lamp.py::Bulb", name="Bulb", type="OoadClass", source=SimpleNamespace(file="desk/lamp.py", start_line=1, end_line=3))
LIGHT = SimpleNamespace(node_id="desk/lamp.py::Bulb.light", name="light", type="Operation", source=SimpleNamespace(file="desk/lamp.py", start_line=2, end_line=3))
CODE = SimpleNamespace(key="clean_engineering")


def node_reaching(name: str, type: str, edges: dict[str, list]) -> SimpleNamespace:
    """A node of desk/lamp.py whose graph holds edges, by their kind, from it."""
    graph = SimpleNamespace(edges=SimpleNamespace(from_parent=lambda kind, parent: edges.get(kind, [])))
    source = SimpleNamespace(file="desk/lamp.py", text="", start_line=1, end_line=16)
    return SimpleNamespace(node_id=f"desk/lamp.py::{name}", name=name, type=type, source=source, graph=graph, practice=CODE)


def edge_to(child: SimpleNamespace, lines: list[int]) -> SimpleNamespace:
    return SimpleNamespace(child=child, named_on=lines)


with description("a node's source that reaches other nodes"):
    with context("that is an operation calling another on two lines"):
        with it("should reach the operation it calls on each line its invokes edge keeps"):
            switch_on = NodeSource(node_reaching("Lamp.switch_on", "Operation", {"invokes": [edge_to(LIGHT, [14, 15])]}))
            expect([(reach.node_id, reach.kind, reach.line) for reach in switch_on.reaches]).to(equal([(LIGHT.node_id, "call", 14), (LIGHT.node_id, "call", 15)]))

    with context("that is a class reaching another class"):
        with it("should reach the class on each line its dependsOn edge keeps"):
            lamp = NodeSource(node_reaching("Lamp", "OoadClass", {"dependsOn": [edge_to(BULB, [8])]}))
            expect([(reach.node_id, reach.kind, reach.line) for reach in lamp.reaches]).to(equal([(BULB.node_id, "class", 8)]))
