"""A story map's sub-epic and the scenarios file that writes it again are known as one by the identity both carry, not
by the name each gives it, until the identity marks come out of the files. A story's scenarios file and its story test
in code join the map by path alone (``StorySection.names``, ``same_story``)."""

import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from harness.graph.graph import Graph

from cdd_guidance.practices.stories.model.fixtures.scenario_layouts import (
    MAP,
    PAY_SCENARIO,
    SUB_EPIC_FILE,
)

_PAY, _CANCEL, _SUB_EPIC = "st-p4y0rd", "st-c4nc01", "ep-p4y001"

# The map names the stories Pay For Order and Cancel Order under the sub-epic Pay, each carrying its identity.
_MAP = (
    "# Story Map\n\n# (E) Check Out\n"
    f"## (E) Pay <!-- id:{_SUB_EPIC} -->\n"
    f"### (S) Shopper --> Pay For Order <!-- id:{_PAY} -->\n"
    f"### (S) Shopper --> Cancel Order <!-- id:{_CANCEL} -->\n"
)
# The sub-epic's scenarios file names the sub-epic Paying, carrying its identity.
_SCENARIOS = (
    f"# Sub-epic: Paying <!-- id:{_SUB_EPIC} -->\n\n"
    f"## Story: Settle Order <!-- id:{_PAY} -->\n\n{PAY_SCENARIO}\n"
    "## Story: Cancel Order <!-- id:st-0th3r1 -->\n\n#### Scenario: Cancel a paid order\n\n*Given* a paid order\n"
)


with description("a story map whose sub-epic its scenarios file names otherwise, by the same identity") as self:
    with before.all:
        self.folder = tempfile.TemporaryDirectory()
        root = Path(self.folder.name)
        (root / ".git").mkdir()
        for name, text in {MAP: _MAP, SUB_EPIC_FILE: _SCENARIOS}.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(text, encoding="utf-8")
        graph = Graph()
        graph.load_working_copy(str(root), {"stories": "."}, force=True)
        self.reading = graph.practices.named("stories").reading

    with after.all:
        self.folder.cleanup()

    def node(self, node_type, identity):
        return next(node for node in self.reading.in_graph.nodes(node_type) if node.identity == identity and node.source.file == MAP)

    def headings(self, node_type, identity):
        return [(place.file, place.line) for place in self.reading.headings_of(self.node(node_type, identity))]

    with it("should keep the Sub-epic heading the scenarios file writes Pay under, named Paying"):
        expect(self.headings("SubEpic", _SUB_EPIC)).to(equal([(SUB_EPIC_FILE, 1)]))
