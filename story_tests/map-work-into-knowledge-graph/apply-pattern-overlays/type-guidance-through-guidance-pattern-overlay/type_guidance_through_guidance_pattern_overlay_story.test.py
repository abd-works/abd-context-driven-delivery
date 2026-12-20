from __future__ import annotations

from expects import equal, expect

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns, cdd_guidance_pattern among them
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from harness.graph.practice_reading import rules_in
from harness.graph.rule_fixture import RuleFixture, SchemaRuleRun
from story_test import and_, given, scenario, story, then, when

# Run on the domain objects: a shelf practice's package read by Clean Engineering with the cdd_guidance_pattern overlay
# on, as a graph of a project that lists the pattern reads it.

_RULES = "cdd_guidance.patterns.cdd_guidance_pattern.practices.clean_engineering.rules"
_SHELF = '''from harness.agent_tools.agent_tools import agent_toolset
from harness.guidance.guidance import PracticeGuidance


@agent_toolset
class Shelf(PracticeGuidance):
    """Keep books on shelves."""
'''


def _package(document: str) -> RuleFixture:
    """A shelf practice's package, its class and its document, read with the cdd_guidance_pattern overlay on."""
    return RuleFixture(CleanEngineering, {"guide/__init__.py": "", "guide/shelf/__init__.py": "", "guide/shelf/shelf.py": _SHELF, "guide/shelf/shelf.md": document})


def _read(fixture: RuleFixture) -> None:
    graph = fixture.practice.reading.graph
    graph.applied_patterns.apply(["cdd_guidance_pattern"])
    for overlay in graph.applied_patterns.graph_overlays:
        overlay.read(graph)


def _named(fixture: RuleFixture, node_type: str, name: str):
    return next(node for node in fixture.context.nodes(node_type) if node.name == name)


def _far_ends(fixture: RuleFixture, kind: str, node) -> list[tuple[str, str]]:
    return [(edge.child.type, edge.child.name) for edge in fixture.practice.reading.graph.edges.from_parent(kind, node)]


# Epic: Apply Pattern Overlays
# Orders: 0.11.6.6

# Story: Type Guidance Through Guidance Pattern Overlay
# Actor: Knowledge Graph
# Kind: system
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
with story("Type Guidance Through Guidance Pattern Overlay"):
    with scenario("Type a guidance and its document"):
        with given("a practice package holds its guidance class and the guidance's document beside it, with Overview and Shared rules sections and a named rule under Shared rules"):
            self.shelf = _package("## Overview\n\nKeep books.\n\n## Shared rules\n\n- **`one-shelf`** — a book stands on one shelf.\n")
        with when("the graph reads the package with the cdd_guidance_pattern overlay on"):
            _read(self.shelf)
            self.guidance = _named(self.shelf, "CddGuidanceClass", "Shelf")
        with then("the class is a guidance class, refining the domain class the CDD tool overlay typed"):
            expect(_far_ends(self.shelf, "refines", self.guidance)).to(equal([("CddDomainClass", "Shelf")]))
        with and_("the guidance class owns its document, the document owns each section by its heading, and the Shared rules section owns the named rule"):
            document = _named(self.shelf, "CddGuidanceDocument", "shelf.md")
            expect([_far_ends(self.shelf, "document", self.guidance), _far_ends(self.shelf, "sections", document),
                    _far_ends(self.shelf, "rules", _named(self.shelf, "CddGuidanceSection", "Shared rules"))]).to(equal([
                [("CddGuidanceDocument", "shelf.md")], [("CddGuidanceSection", "Overview"), ("CddGuidanceSection", "Shared rules")],
                [("CddGuidanceRule", "one-shelf")]]))
    with scenario("Report a guidance document without its sections"):
        with given("a practice package holds its guidance class and a document with no Overview and no Shared rules section"):
            self.shelf = _package("## Shelves\n\nKeep books.\n")
        with when("the graph checks the package with the cdd_guidance_pattern overlay on"):
            self.shelf.practice.reading.graph.set_overlays(["cdd_guidance_pattern"])
            self.reported = SchemaRuleRun(rules_in(_RULES)["document-has-overview-and-shared-rules"], self.shelf.context).hits()
        with then("document-has-overview-and-shared-rules reports the document, naming both missing sections"):
            expect(self.reported).to(equal(["guide/shelf/shelf.md: has no ## Overview, ## Shared rules section; add each."]))
