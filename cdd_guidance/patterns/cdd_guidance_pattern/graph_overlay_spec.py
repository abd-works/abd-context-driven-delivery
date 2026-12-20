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

_SHELF = '''from harness.agent_tools.agent_tools import agent_toolset
from harness.guidance.guidance import PracticeGuidance


@agent_toolset
class Shelf(PracticeGuidance):
    """Keep books on shelves."""


@agent_toolset
class Till:
    def count(self) -> int:
        return 1
'''

_DOCUMENT = """## Overview

Keep books on shelves.

## Shared rules

- **`one-shelf`** — a book stands on one shelf.
- A plain bullet names no rule.

### Discovery

```
## Not a heading
```

- **`shelf-named`** — each shelf has a name.
"""

_FILES = {
    "guide/__init__.py": "",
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

    with context("a toolset that is no guidance"):
        with it("should not be typed"):
            expect(_named(self.fixture, "CddGuidanceClass", "Till")).to(be_none)
