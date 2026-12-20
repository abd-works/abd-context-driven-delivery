"""The CDD guidance pattern's rules on the Clean Engineering practice, each proven through the graph a validate run
checks: a failing example the rule reports and a repaired one it passes. A shelf practice stands for a piece of
guidance; its rules are found by their slugs in the rules package the overlay node tools wrote, which lists none."""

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
