"""The CDD guidance pattern overlay's read of a working copy: a CDD tool whose domain class is a piece of guidance, typed
on top of what the CDD tool overlay typed, with the document beside it, its sections and named rules, its templates and
worked examples, as the pattern's schema names them (practices/clean_engineering/model/schema.yaml). A small package
holding a practice, its document and its folders stands for a real practice; a plain toolset beside it is no guidance."""

from expects import be_none, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns, cdd_tool and cdd_guidance_pattern among them
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from harness.graph.rule_fixture import RuleFixture

# The guidance kinds as harness/guidance/guidance.py declares them, cut to what the overlay reads: the instructions every
# guidance inherits, published as an MCP tool and a skill, the rules it installs as a rules file, and its markdown values.
_GUIDANCE = '''from harness.agent_tools.agent_tools import agent_instructions, agent_tool, agent_toolset, mcp
from harness.annotations.annotation import hosted_only
from harness.installation.files import rules, skill


@agent_toolset
class Guidance:
    @property
    def markdown_values(self) -> dict[str, str]:
        return {}

    @rules
    @agent_tool
    def rules(self) -> str:
        return ""

    @property
    @skill
    @mcp
    @agent_instructions
    def instructions(self) -> str:
        return ""


@hosted_only
class PracticeGuidance(Guidance):
    @mcp
    @agent_tool
    def render(self) -> str:
        return ""
'''

_SHELF = '''from harness.agent_tools.agent_tools import agent_toolset
from harness.guidance.guidance import PracticeGuidance


@agent_toolset
class Shelf(PracticeGuidance):
    """Keep books on shelves."""

    @property
    def markdown_values(self) -> dict[str, str]:
        return {"shelf.most": "3"}


@agent_toolset
class Till:
    def count(self) -> int:
        return 1
'''

_DOCUMENT = """## Overview

Keep books on shelves.

## Shared rules

- **`one-shelf`** — a book stands on one shelf, and a shelf holds at most {{shelf.most}}.
- A plain bullet names no rule.

### Discovery

```
## Not a heading {{not.a_value}}
```

- **`shelf-named`** — each shelf has a name.
"""

_ONE_SHELF = '''from harness.graph.practice_rule import PracticeGraphRule


class OneShelf(PracticeGraphRule):
    """A book stands on one shelf."""

    slug = "one-shelf"
    requires_judge = True


class ShelfRule(PracticeGraphRule):
    """What every rule on a shelf shares: it declares no slug of its own."""


class ShelfNamed(ShelfRule):
    """Each shelf has a name."""

    slug = "shelf-named"
'''

_CATALOGUE = '''from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE

from guide.shelf.shelf import Shelf

PRACTICE_CATALOGUE.register(Shelf)
'''

_FILES = {
    "harness/guidance/guidance.py": _GUIDANCE,
    "guide/__init__.py": _CATALOGUE,
    "guide/shelf/rules/__init__.py": "",
    "guide/shelf/rules/one_shelf.py": _ONE_SHELF,
    "guide/shelf/model/_examples/one-shelf/faulty/shelf-map.md": "# Two shelves for one book\n",
    "guide/shelf/model/_examples/one-shelf/repaired/shelf-map.md": "# One shelf for one book\n",
    "guide/shelf/__init__.py": "",
    "guide/shelf/shelf.py": _SHELF,
    "guide/shelf/shelf.md": _DOCUMENT,
    "guide/shelf/templates/shelf-map.md": "# {{name}}\n",
    "guide/shelf/templates/py/shelf_test.py": "# {{name}}\n",
    "guide/shelf/_examples/two-shelves.md": "# Two shelves\n",
}


def _typed(fixture: RuleFixture, node_type: str) -> list:
    return fixture.practice.reading.in_graph.nodes(node_type)


def _names(fixture: RuleFixture, node_type: str) -> list[str]:
    return sorted(node.name for node in _typed(fixture, node_type))


def _far_ends(fixture: RuleFixture, kind: str, node) -> list[str]:
    """The names of the nodes the edges of kind leaving node lead to, in order."""
    return [edge.child.name for edge in fixture.practice.reading.graph.edges.from_parent(kind, node)]


def _ends(fixture: RuleFixture, kind: str, node) -> list[tuple[str, str]]:
    """The type and name of each node the edges of kind leaving node lead to, in order."""
    return [(edge.child.type, edge.child.name) for edge in fixture.practice.reading.graph.edges.from_parent(kind, node)]


def _named(fixture: RuleFixture, node_type: str, name: str):
    return next((node for node in _typed(fixture, node_type) if node.name == name), None)


with description("the CDD guidance pattern overlay reading a package that holds a practice") as self:
    with before.all:
        self.fixture = RuleFixture(CleanEngineering, _FILES)
        graph = self.fixture.practice.reading.graph
        graph.applied_patterns.apply(["cdd_guidance_pattern"])
        for overlay in graph.applied_patterns.graph_overlays:
            overlay.read(graph)
        self.guidance = _named(self.fixture, "CddGuidanceClass", "Shelf")
        self.document = _named(self.fixture, "CddGuidanceDocument", "shelf.md")

    with after.all:
        self.fixture = None

    with it("should apply the CDD tool pattern first, since it builds on it"):
        expect([overlay.name for overlay in self.fixture.practice.reading.graph.applied_patterns.graph_overlays]).to(equal(["cdd_tool", "cdd_guidance_pattern"]))

    with it("should type the domain class whose base is a kind of guidance as a guidance class, and no other"):
        expect(_names(self.fixture, "CddGuidanceClass")).to(equal(["Shelf"]))

    with it("should refine the domain class the CDD tool overlay typed"):
        expect([(edge.child.type, edge.child.name) for edge in self.fixture.practice.reading.graph.edges.from_parent("refines", self.guidance)]).to(equal([("CddDomainClass", "Shelf")]))

    with it("should say which kind of guidance it is"):
        expect(self.guidance.get_fact("kind")).to(equal("practice"))

    with it("should own the document beside it"):
        expect(_far_ends(self.fixture, "document", self.guidance)).to(equal(["shelf.md"]))

    with it("should own each ## section of the document, in order, and no heading inside a fence"):
        expect(_far_ends(self.fixture, "sections", self.document)).to(equal(["Overview", "Shared rules"]))

    with it("should own each ### section under its ## section"):
        expect(_far_ends(self.fixture, "sections", _named(self.fixture, "CddGuidanceSection", "Shared rules"))).to(equal(["Discovery"]))

    with it("should own each bullet named by a slug in bold code under its section, and no plain bullet"):
        expect([_far_ends(self.fixture, "rules", _named(self.fixture, "CddGuidanceSection", name)) for name in ("Shared rules", "Discovery")]).to(
            equal([["one-shelf"], ["shelf-named"]]))

    with it("should own each template and each worked example, those in folders under them too, named from there"):
        expect([_far_ends(self.fixture, "templates", self.guidance), _far_ends(self.fixture, "examples", self.guidance)]).to(equal([["py/shelf_test.py", "shelf-map.md"], ["two-shelves.md"]]))

    with it("should link it to the kind of guidance its base is, refining the shared base the CDD tool overlay typed"):
        kind = _named(self.fixture, "CddGuidanceKind", "PracticeGuidance")
        expect([_ends(self.fixture, "baseClass", self.guidance), _ends(self.fixture, "refines", kind), _far_ends(self.fixture, "sharedBy", kind)]).to(equal([
            [("CddGuidanceKind", "PracticeGuidance")], [("CddSharedBase", "PracticeGuidance")], ["Shelf"]]))

    with it("should own the instructions it inherits from Guidance, refining the agentic instructions there, read from its document"):
        instructions = _named(self.fixture, "CddGuidanceInstructions", "instructions")
        expect([_ends(self.fixture, "operations", self.guidance), _ends(self.fixture, "refines", instructions), _far_ends(self.fixture, "readsFrom", instructions)]).to(equal([
            [("CddGuidanceInstructions", "instructions")], [("CddAgenticInstructions", "instructions")], ["shelf.md"]]))

    with it("should publish its instructions as an MCP tool and a skill named for it, and its rules as a rules file"):
        instructions = _named(self.fixture, "CddGuidanceInstructions", "instructions")
        expect(_ends(self.fixture, "publishes", instructions)).to(equal([
            ("CddPublishedInstructions", "shelf_instructions"), ("CddInstructionsSkill", "guide-shelf"), ("CddGuidanceRulesFile", "shelf")]))

    with it("should refine what the CDD tool overlay typed Guidance's instructions and rules as publishing"):
        expect([_ends(self.fixture, "refines", _named(self.fixture, node_type, name)) for node_type, name in (
            ("CddPublishedInstructions", "shelf_instructions"), ("CddInstructionsSkill", "guide-shelf"), ("CddGuidanceRulesFile", "shelf"))]).to(equal([
                [("CddMcpTool", "guidance.instructions")], [("CddSkill", "instructions")], [("CddRulesFile", "guidance")]]))

    with it("should have the rules file hold each named rule of the Shared rules section and its subsections"):
        expect(_far_ends(self.fixture, "holds", _named(self.fixture, "CddGuidanceRulesFile", "shelf"))).to(equal(["one-shelf", "shelf-named"]))

    with it("should own each value its document names by a marker, and no marker inside a fence, refining its markdown_values"):
        value = _named(self.fixture, "CddMarkdownValue", "shelf.most")
        expect([_far_ends(self.fixture, "markdownValues", self.guidance), _ends(self.fixture, "refines", value), _far_ends(self.fixture, "namedIn", value)]).to(equal([
            ["shelf.most"], [("Property", "markdown_values")], ["shelf.md"]]))

    with it("should type each class of its rules/ folder that derives from PracticeGraphRule as a graph rule, with the slug and judging it declares"):
        rule = _named(self.fixture, "CddGraphRule", "OneShelf")
        expect([rule.get_fact("slug"), rule.get_fact("requiresJudge"), _ends(self.fixture, "refines", rule)]).to(equal(["one-shelf", True, [("OoadClass", "OneShelf")]]))

    with it("should type a class deriving from PracticeGraphRule through another as a graph rule, and no base that declares no slug"):
        expect(_names(self.fixture, "CddGraphRule")).to(equal(["OneShelf", "ShelfNamed"]))

    with it("should link the graph rule to the named rule its slug names, and that rule back to it"):
        rule = _named(self.fixture, "CddGraphRule", "OneShelf")
        expect([_far_ends(self.fixture, "states", rule), _far_ends(self.fixture, "checkedBy", _named(self.fixture, "CddGuidanceRule", "one-shelf"))]).to(equal([["one-shelf"], ["OneShelf"]]))

    with it("should own the failing and the repaired example kept in the folder named by its slug"):
        rule = _named(self.fixture, "CddGraphRule", "OneShelf")
        expect([(edge.child.name, edge.child.get_fact("failing")) for edge in self.fixture.practice.reading.graph.edges.from_parent("examples", rule)]).to(equal([
            ("one-shelf/faulty", True), ("one-shelf/repaired", False)]))

    with it("should link it to the catalogue its package registers it in"):
        expect([_far_ends(self.fixture, "registeredIn", self.guidance), _far_ends(self.fixture, "registers", _named(self.fixture, "CddGuidanceCatalogue", "PRACTICE_CATALOGUE"))]).to(equal([
            ["PRACTICE_CATALOGUE"], ["Shelf"]]))

    with context("a toolset that is no guidance"):
        with it("should not be typed"):
            expect(_named(self.fixture, "CddGuidanceClass", "Till")).to(be_none)
