"""A story map's story or sub-epic and the scenarios files that write it are known as one by the identity both carry,
not by the name each gives it: a story renamed in its scenarios file or its story test still takes its scenarios and
the heading a view opens it at, and a story of the same name carrying another identity is another story."""

import tempfile
from pathlib import Path

from expects import contain, equal, expect, not_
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
# The sub-epic's scenarios file names the sub-epic Paying and Pay For Order Settle Order, carrying their identities,
# and writes a story named Cancel Order that carries another identity.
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


with description("a story map whose stories its scenarios file and story test name otherwise, by the same identities") as self:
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

    with it("should keep the Story heading the scenarios file writes Pay For Order under, named Settle Order"):
        expect(self.headings("Story", _PAY)).to(contain((SUB_EPIC_FILE, 3)))

    with it("should keep the story call the story test writes Pay For Order with, named Settle Order"):
        expect(self.headings("Story", _PAY)).to(contain((PYTHON_STORY_TEST, 3)))

    with it("should keep the Sub-epic heading the scenarios file writes Pay under, named Paying"):
        expect(self.headings("SubEpic", _SUB_EPIC)).to(equal([(SUB_EPIC_FILE, 1)]))

    with it("should give Pay For Order the scenarios its scenarios file and its story test write"):
        scenarios = [scenario.name for scenario in self.reading.story_tree.scenarios(self.node("Story", _PAY))]
        expect(scenarios).to(equal(["Pay by card", "Pay with a voucher"]))

    with it("should keep no heading of the Cancel Order that carries another identity on the map's Cancel Order"):
        expect(self.headings("Story", _CANCEL)).not_to(contain((SUB_EPIC_FILE, 11)))
