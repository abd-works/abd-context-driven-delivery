"""The CDD guidance pattern's rules on the Clean Engineering practice, each proven through the graph a validate run
checks: a failing example the rule reports and a repaired one it passes. A shelf practice stands for a piece of
guidance; its rules are found by their slugs in the rules package the overlay node tools wrote, which lists none."""

from pathlib import Path

from expects import be_empty, contain, equal, expect, have_len
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns, cdd_guidance_pattern among them
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from harness.graph.practice_reading import rules_in
from harness.graph.rule_fixture import RuleFixture, SchemaRuleRun

_RULES = "cdd_guidance.patterns.cdd_guidance_pattern.practices.clean_engineering.rules"
_SHELF = '''from harness.agent_tools.agent_tools import agent_toolset
from harness.guidance.guidance import PracticeGuidance


@agent_toolset
class Shelf(PracticeGuidance):
    """Keep books on shelves."""
'''
_WHOLE = "## Overview\n\nKeep books.\n\n## Shared rules\n\n- **`one-shelf`** — a book stands on one shelf.\n\n## Discovery\n\n- **`shelf-named`** — each shelf has a name.\n"
_FAULTY = "## Shelves\n\nKeep books.\n\n- **`one-shelf`** — a book stands on one shelf.\n\n### Discovery\n\n- **`one-shelf`** — said again.\n"


def _loaded(document: str | None) -> RuleFixture:
    files = {"guide/__init__.py": "", "guide/shelf/__init__.py": "", "guide/shelf/shelf.py": _SHELF}
    if document is not None:
        files["guide/shelf/shelf.md"] = document
    fixture = RuleFixture(CleanEngineering, files)
    fixture.practice.reading.graph.set_overlays(["cdd_guidance_pattern"])
    return fixture


def _hits(fixture: RuleFixture, slug: str) -> list[str]:
    return SchemaRuleRun(rules_in(_RULES)[slug], fixture.context).hits()


with description("the CDD guidance pattern's rules on guidance") as self:
    # Each example is read once, before the examples, so no example pays for a load.
    with before.all:
        self.bare, self.whole, self.faulty = _loaded(None), _loaded(_WHOLE), _loaded(_FAULTY)

    with after.all:
        self.bare = self.whole = self.faulty = None

    with it("should be found by their slugs, though the rules package lists none"):
        expect(sorted(rules_in(_RULES))).to(equal(["document-has-overview-and-shared-rules", "guidance-has-document", "rule-named-once"]))

    with description("guidance-has-document"):
        with it("should report guidance with no document beside it"):
            expect(_hits(self.bare, "guidance-has-document")).to(equal(["guide/shelf/shelf.py: `Shelf` is guidance with no shelf.md beside it; write its document there."]))

        with it("should pass guidance whose document is beside it"):
            expect(_hits(self.whole, "guidance-has-document")).to(be_empty)

    with description("document-has-overview-and-shared-rules"):
        with it("should report a document without an Overview or a Shared rules section"):
            expect(_hits(self.faulty, "document-has-overview-and-shared-rules")).to(equal(["guide/shelf/shelf.md: has no ## Overview, ## Shared rules section; add each."]))

        with it("should pass a document that has both"):
            expect(_hits(self.whole, "document-has-overview-and-shared-rules")).to(be_empty)

    with description("rule-named-once"):
        with it("should report a rule's slug named a second time in one document"):
            hits = _hits(self.faulty, "rule-named-once")
            expect(hits).to(have_len(1))
            expect(hits[0]).to(contain("guide/shelf/shelf.md:9: `one-shelf` is named again, first at line 5"))

        with it("should pass slugs each named once"):
            expect(_hits(self.whole, "rule-named-once")).to(be_empty)


_OWN_DOCUMENT = Path(__file__).parents[3] / "cdd_guidance_pattern.md"


def _path_in_document(node) -> str:
    """The path of a section or named rule inside its document, its headings joined by /: its id is practice:type:file:path."""
    return node.node_id.split(":", 3)[3]


def _rules_under(fixture: RuleFixture, heading: str) -> list[str]:
    """The slugs of the named rules the overlay read under the ## section of heading, its ### sections too."""
    return sorted(node.name for node in fixture.context.nodes("CddGuidanceRule") if _path_in_document(node).startswith(f"{heading}/"))


with description("the CDD guidance pattern's own document, read as a guidance's") as self:
    with before.all:
        self.own = _loaded(_OWN_DOCUMENT.read_text(encoding="utf-8"))
        self.own_hits = [hit for slug in rules_in(_RULES) for hit in _hits(self.own, slug) if "shelf.md" in hit]

    with after.all:
        self.own = self.own_hits = None

    with it("should have the Overview, Guidance and Shared rules sections, in that order"):
        sections = [node.name for node in self.own.context.nodes("CddGuidanceSection") if "/" not in _path_in_document(node)]
        expect(sections).to(equal(["Overview", "Guidance", "Shared rules"]))

    with it("should name under Shared rules each rule the pattern checks, and no other"):
        expect(_rules_under(self.own, "Shared rules")).to(equal(sorted(rules_in(_RULES))))

    with it("should pass each of its own rules"):
        expect(self.own_hits).to(be_empty)
