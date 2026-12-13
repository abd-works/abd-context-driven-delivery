"""The heading a story map's story or sub-epic is written under in the markdown scenarios file that holds its scenarios:
the graph keeps it on the story's or sub-epic's node, so a view opens that file at the heading without reading the file
again to look for the node's name."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from harness.graph.graph import Graph

from cdd_guidance.practices.stories.model.fixtures.scenario_layouts import (
    MAP,
    ONE_STORY_PER_FILE,
    PAY_FILE,
    PYTHON_ONLY,
    SUB_EPIC_FILE,
    SUB_EPIC_FILE_HOLDING_BOTH,
)
from space.session.spec_support.spec_folders import SPEC_FOLDERS


class _Layout:
    """One project written in a layout, read into a graph as a session's graph reads it."""

    def __init__(self, files: dict[str, str]) -> None:
        self._folder = SPEC_FOLDERS.temporary()
        self.root = Path(self._folder.name)
        (self.root / ".git").mkdir()
        for name, text in files.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_working_copy(str(self.root), {"stories": "."}, force=True)

    def headings_of(self, node_type: str, name: str) -> list[tuple]:
        """Each heading the node of node_type called name is written under in another file, as (file, line)."""
        reading = self.graph.practices.named("stories").reading
        node = next(node for node in reading.in_graph.nodes(node_type) if node.name == name)
        return [(place.file, place.line) for place in reading.headings_of(node)]

    def close(self) -> None:
        self._folder.cleanup()


with description("a story map's story or sub-epic whose scenarios a markdown scenarios file holds") as self:
    with before.all:
        self.layouts = {
            "one story per file": _Layout(ONE_STORY_PER_FILE),
            "a sub-epic file": _Layout(SUB_EPIC_FILE_HOLDING_BOTH),
            "Python alone": _Layout(PYTHON_ONLY),
        }

    with after.all:
        for layout in self.layouts.values():
            layout.close()

    with it("should keep the Story heading of the story's own scenarios file"):
        expect(self.layouts["one story per file"].headings_of("Story", "Pay For Order")).to(equal([(PAY_FILE, 1)]))

    with it("should keep each story's Story heading in a sub-epic's scenarios file"):
        expect([self.layouts["a sub-epic file"].headings_of("Story", name) for name in ("Pay For Order", "Cancel Order")]).to(equal([
            [(SUB_EPIC_FILE, 3)],
            [(SUB_EPIC_FILE, 11)],
        ]))

    with it("should keep the Sub-epic heading of the sub-epic's scenarios file"):
        expect(self.layouts["a sub-epic file"].headings_of("SubEpic", "Pay")).to(equal([(SUB_EPIC_FILE, 1)]))

    with it("should keep no heading for a story's scenario, which its story's heading does not head"):
        expect(self.layouts["one story per file"].headings_of("Scenario", "Pay by card")).to(equal([]))

    with it("should keep no heading for a story whose scenarios only a story test in code holds"):
        expect(self.layouts["Python alone"].headings_of("Story", "Pay For Order")).to(equal([]))

    with it("should keep no heading for a story map's own epic, which no scenarios file heads"):
        expect(self.layouts["a sub-epic file"].headings_of("Epic", "Check Out")).to(equal([]))
