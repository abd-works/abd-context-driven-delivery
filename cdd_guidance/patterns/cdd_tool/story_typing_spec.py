"""The CDD tool overlay's read of the tests of a story: each story on the map whose tests are written in code is a CDD
tool story, holding one tier story for each of its test files, as the pattern's Stories schema names them
(practices/stories/model/schema.yaml)."""

from pathlib import Path

from expects import be_none, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns, cdd_tool among them
from cdd_guidance.patterns.cdd_tool.story_typing import tier_file
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.graph import Graph
from harness.graph.rule_context import RuleCheckContext
from harness.graph.rule_fixture import RuleFixture
from harness.graph.schema_conformance import UNREAD_FACT
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MAP = "# (E) Run Shop\n## (E) Keep Shelf\n### (S) Person --> Show Shelf\n### (S) Person --> Tidy Shelf\n### (S) Person --> Count Shelf\n"


def _story_test(story: str, scenario: str, acts: str = "pass") -> str:
    return (
        "from story_test import given, scenario, story, then, when\n"
        "from store.shop.shelf import Shelf\n\n"
        f'with story("{story}"):\n    with scenario("{scenario}"):\n        with given("a shelf"):\n            pass\n'
        f'        with when("the person acts"):\n            {acts}\n        with then("it is done"):\n            pass\n'
    )


# The shelf, a CDD tool's domain class, whose operation Show Shelf's own test invokes.
_SHELF = (
    "from harness.agent_tools.agent_tools import agent_tool, agent_toolset\n\n\n"
    "@agent_toolset\nclass Shelf:\n    @agent_tool\n    def show(self) -> None:\n        pass\n"
)


# Show Shelf has a test of its own in its folder; Tidy Shelf is written once in its sub-epic's shared story, which a
# domain, a server and a browser tier beside it replay; Count Shelf has no test.
_FILES = {
    ".context/story-map.md": _MAP,
    "store/__init__.py": "",
    "store/shop/__init__.py": "",
    "store/shop/shelf.py": _SHELF,
    "story_tests/run-shop/keep-shelf/show-shelf/show_shelf_story.test.py": _story_test("Show Shelf", "Show the shelf", "Shelf().show()"),
    "story_tests/run-shop/keep-shelf/keep-shelf.story.shared.py": _story_test("Tidy Shelf", "Tidy the shelf"),
    "story_tests/run-shop/keep-shelf/keep-shelf.story.domain.spec.py": "replayed = True\n",
    "story_tests/run-shop/keep-shelf/keep-shelf.story.server.spec.py": "replayed = True\n",
    "story_tests/run-shop/keep-shelf/keep-shelf.story.ui.spec.ts": (
        "import { test } from '@playwright/test'\n\ntest.describe('Tidy Shelf', () => {\n  test('Tidy the shelf', async () => {})\n})\n"
    ),
}


def _typed(fixture: RuleFixture, node_type: str) -> list:
    return fixture.practice.reading.in_graph.nodes(node_type)


def _tool_story(fixture: RuleFixture, name: str):
    found = [node for node in _typed(fixture, "CddToolStory") if node.name == name]
    return found[0] if found else None


def _far_ends(fixture: RuleFixture, kind: str, node) -> list[str]:
    return [edge.child.name for edge in fixture.practice.reading.graph.edges.from_parent(kind, node)]


def _tier(fixture: RuleFixture, node_type: str, file_name: str):
    return next(node for node in _typed(fixture, node_type) if node.name == file_name)


with description("the CDD tool overlay reading the tests of a story") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, _FILES, beside=(CleanEngineering,))
        self.graph = self.fixture.practice.reading.graph
        self.graph.applied_patterns.apply(["cdd_tool"])
        overlay = self.graph.applied_patterns.graph_overlays[0]
        overlay.read(self.graph)
        overlay.read(self.graph)

    with after.all:
        self.fixture = None

    with context("whose test is written in its own folder"):
        with it("should make the story a CDD tool story refining the story on the map"):
            expect(_far_ends(self.fixture, "refines", _tool_story(self.fixture, "Show Shelf"))).to(equal(["Show Shelf"]))

        with it("should keep the folder that holds its tests"):
            expect(_tool_story(self.fixture, "Show Shelf").get_fact("path")).to(equal("story_tests/run-shop/keep-shelf/show-shelf/"))

        with it("should hold its test as its domain story"):
            expect(_far_ends(self.fixture, "domainStory", _tool_story(self.fixture, "Show Shelf"))).to(equal(["show_shelf_story.test.py"]))

        with it("should say the domain story is Python in the unit tier"):
            domain = _tier(self.fixture, "CddDomainStory", "show_shelf_story.test.py")
            expect((domain.get_fact("language"), domain.get_fact("tier"))).to(equal(("python", "unit")))

        with it("should link the domain story to the story it states"):
            expect(_far_ends(self.fixture, "states", _tier(self.fixture, "CddDomainStory", "show_shelf_story.test.py"))).to(equal(["Show Shelf"]))

        with it("should type each scenario its test writes as a Python scenario of the domain story"):
            domain = _tier(self.fixture, "CddDomainStory", "show_shelf_story.test.py")
            expect([node.type for node in (edge.child for edge in self.graph.edges.from_parent("scenarios", domain))]).to(equal(["CddPythonScenario"]))

        with it("should link the Python scenario to the scenario it states"):
            scenario = _typed(self.fixture, "CddPythonScenario")[0]
            expect(_far_ends(self.fixture, "states", scenario)).to(equal(_far_ends(self.fixture, "refines", scenario)))

        with it("should link the domain story to the domain class whose operation its scenarios invoke"):
            expect(_far_ends(self.fixture, "tests", _tier(self.fixture, "CddDomainStory", "show_shelf_story.test.py"))).to(equal(["Shelf"]))

        with it("should link the domain class back to the domain story that tests it"):
            shelf = self.graph.node("clean_engineering:CddDomainClass:store/shop/shelf.py:Shelf")
            expect(_far_ends(self.fixture, "testedBy", shelf)).to(equal(["show_shelf_story.test.py"]))

    with context("written in its sub-epic's shared story, which tiers beside it replay"):
        with it("should hold the shared story and each tier that replays it, each in its place"):
            tool_story = _tool_story(self.fixture, "Tidy Shelf")
            places = [(place, _far_ends(self.fixture, place, tool_story)) for place in ("domainStory", "heavyStory", "sharedStory", "e2eStory")]
            expect(places).to(equal([
                ("domainStory", ["keep-shelf.story.domain.spec.py"]),
                ("heavyStory", ["keep-shelf.story.server.spec.py"]),
                ("sharedStory", ["keep-shelf.story.shared.py"]),
                ("e2eStory", ["keep-shelf.story.ui.spec.ts"]),
            ]))

        with it("should link each tier beside the shared story to it as the story it executes"):
            expect(_far_ends(self.fixture, "executedBy", _tier(self.fixture, "CddSharedStory", "keep-shelf.story.shared.py"))).to(equal(
                ["keep-shelf.story.domain.spec.py", "keep-shelf.story.server.spec.py", "keep-shelf.story.ui.spec.ts"]
            ))

        with it("should link the heavy story to the domain story it proves"):
            expect(_far_ends(self.fixture, "proves", _tier(self.fixture, "CddHeavyStory", "keep-shelf.story.server.spec.py"))).to(equal(["keep-shelf.story.domain.spec.py"]))

        with it("should keep the shared story's language as its file writes it"):
            expect(_tier(self.fixture, "CddSharedStory", "keep-shelf.story.shared.py").get_fact("language")).to(equal("python"))

        with it("should show the CDD tool story under the story in the explorer tree, and its tiers under it"):
            story = next(node for node in _typed(self.fixture, "Story") if node.name == "Tidy Shelf")
            tool_story = _tool_story(self.fixture, "Tidy Shelf")
            under_story = [(child.label, child.node.type) for child in self.graph.explorer_branch(story.node_id).children if child.edge is None]
            under_tool = [child.node.type for child in self.graph.explorer_branch(tool_story.node_id).children if child.edge is None]
            expect((under_story[0], under_tool)).to(equal((("Tidy Shelf", "CddToolStory"), ["CddDomainStory", "CddHeavyStory", "CddSharedStory", "CddE2eStory"])))

    with context("read again"):
        with it("should hold one node of each"):
            expect(len(_typed(self.fixture, "CddSharedStory"))).to(equal(1))

        with it("should record each edge once"):
            expect(_far_ends(self.fixture, "sharedStory", _tool_story(self.fixture, "Tidy Shelf"))).to(equal(["keep-shelf.story.shared.py"]))

    with context("that has no test written in code"):
        with it("should not be a CDD tool story"):
            expect(_tool_story(self.fixture, "Count Shelf")).to(be_none)


with description("a story test file's tier, by how its name ends"):
    with it("should read a heavy domain spec as a heavy story, not a domain story"):
        expect(tier_file("a/b.story.domain_heavy_spec.py")).to(equal(("CddHeavyStory", "heavyStory")))

    with it("should read a page's own story test under vitest as a client story"):
        expect(tier_file("a/b.story.ui.test.tsx")).to(equal(("CddClientStory", "clientStory")))

    with it("should read a browser story test in Python as an e2e story"):
        expect(tier_file("a/b.story.ui_e2e_spec.py")).to(equal(("CddE2eStory", "e2eStory")))

    with it("should read no tier from a file that is no story test"):
        expect(tier_file("a/b_spec.py")).to(be_none)


with description("the CDD tool overlay reading a domain class whose story tests are not read") as self:
    with before.all:
        self.made = SPEC_FOLDERS.temporary()
        self.root = root = Path(self.made.name).resolve()
        for path, text in _FILES.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text, encoding="utf-8")
        self.graph = Graph([Stories(), CleanEngineering()])
        self.graph.use_patterns_of(root)
        self.graph.reads.open_names(root)
        self.graph.reads.open_files([root / ".context/story-map.md", root / "store/shop/shelf.py"])
        self.graph.applied_patterns.apply(["cdd_tool"])
        self.graph.applied_patterns.graph_overlays[0].read(self.graph)
        self.shelf = next(node for node in self.graph.practices.named("clean_engineering").reading.in_graph.nodes("CddDomainClass") if node.name == "Shelf")
        self.findings = [
            finding for relationship in self.graph.practices.named("clean_engineering").reading.in_graph.rule_run.schema.requirements_due
            if relationship.field == "testedBy" for finding in relationship.findings(RuleCheckContext(self.graph.practices.named("clean_engineering")))
            if finding.node is self.shelf
        ]

    with after.all:
        self.graph = None
        self.made.cleanup()

    with it("should read no story test before it is opened"):
        expect(self.graph.reads.has_read(self.root / "story_tests/run-shop/keep-shelf/show-shelf/show_shelf_story.test.py")).to(equal(False))

    with it("should say its testedBy is not read"):
        expect(self.shelf.get_fact(UNREAD_FACT)).to(equal(["testedBy"]))

    with it("should list its missing testedBy for a judge, as not read"):
        expect([(finding.candidate, "are not read" in finding.message) for finding in self.findings]).to(equal([(True, True)]))


with description("the CDD tool overlay reading a domain class whose story tests are all read") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, _FILES, beside=(CleanEngineering,))
        graph = self.fixture.practice.reading.graph
        graph.applied_patterns.apply(["cdd_tool"])
        graph.applied_patterns.graph_overlays[0].read(graph)

    with after.all:
        self.fixture = None

    with it("should say no relationship of it is unread"):
        shelf = next(node for node in self.fixture.practice.reading.graph.practices.named("clean_engineering").reading.in_graph.nodes("CddDomainClass") if node.name == "Shelf")
        expect(shelf.get_fact(UNREAD_FACT)).to(equal([]))
