"""A story map's story and the story test in code that writes it are known as one by the identity both carry, not by
the name each gives it, and a sub-epic by the scenarios file its folder holds: a story renamed in its story test still
takes the heading a view opens it at. A scenarios file in markdown joins the map by path alone (``StorySection.names``)."""

import tempfile
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from harness.graph.graph import Graph

from cdd_guidance.practices.stories.model.fixtures.scenario_layouts import (
    MAP,
    PAY_SCENARIO,
    PYTHON_STORY_TEST,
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
# The story test names Pay For Order Settle Order too, carrying its identity.
_STORY_TEST = f'''\
from story_test import given, scenario, story, then, when

with story("Settle Order"):  # id:{_PAY}
    with scenario("Pay with a voucher"):
        with given("a cart"):
            cart = Cart()
'''


with description("a story map whose stories its story test names otherwise, by the same identities") as self:
    with before.all:
        self.folder = tempfile.TemporaryDirectory()
        root = Path(self.folder.name)
        (root / ".git").mkdir()
        for name, text in {MAP: _MAP, SUB_EPIC_FILE: _SCENARIOS, PYTHON_STORY_TEST: _STORY_TEST}.items():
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

    with it("should keep the story call the story test writes Pay For Order with, named Settle Order"):
        expect(self.headings("Story", _PAY)).to(contain((PYTHON_STORY_TEST, 3)))

    with it("should keep the Sub-epic heading the scenarios file writes Pay under, named Paying"):
        expect(self.headings("SubEpic", _SUB_EPIC)).to(equal([(SUB_EPIC_FILE, 1)]))
