"""The CDD tool's rules on the Stories practice, proven through the graph a validate run checks. Both are judged: only a
reading of a heavy or e2e story test says whether it stubs the cdd server or acts on a real project, so each lists the
tier stories that go to a real cdd server, and no other."""

from expects import equal, expect
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns, cdd_tool among them
from cdd_guidance.patterns.cdd_tool.practices.stories.rules import BY_SLUG
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.rule_fixture import RuleFixture, SchemaRuleRun

_MAP = "# (E) Run Shop\n## (E) Keep Shelf\n### (S) Person --> Tidy Shelf\n"
_SHARED = (
    "from story_test import given, scenario, story, then, when\n\n"
    'with story("Tidy Shelf"):\n    with scenario("Tidy the shelf"):\n        with given("a shelf"):\n            pass\n'
    '        with when("the person tidies it"):\n            pass\n        with then("it is tidy"):\n            pass\n'
)
_FOLDER = "story_tests/run-shop/keep-shelf/"
# Tidy Shelf written once in its sub-epic's shared story, replayed by a domain tier, a heavy tier and an e2e tier.
_FILES = {
    ".context/story-map.md": _MAP,
    f"{_FOLDER}keep-shelf.story.shared.py": _SHARED,
    f"{_FOLDER}keep-shelf.story.domain.spec.py": "replayed = True\n",
    f"{_FOLDER}keep-shelf.story.server.spec.py": "replayed = True\n",
    f"{_FOLDER}keep-shelf.story.ui.spec.ts": "import { test } from '@playwright/test'\n\ntest.describe('Tidy Shelf', () => {\n  test('Tidy the shelf', async () => {})\n})\n",
}


def _listed(fixture: RuleFixture, slug: str) -> list[str]:
    """The file each place the rule lists is in."""
    return sorted(hit.split(": ")[0] for hit in SchemaRuleRun(BY_SLUG[slug], fixture.context).hits())


with description("the CDD tool's rules on the story tests") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, _FILES, beside=(CleanEngineering,))
        self.fixture.practice.reading.graph.set_overlays(["cdd_tool"])

    with after.all:
        self.fixture = None

    with it("should list each heavy story for a judge to read whether it calls a real cdd server"):
        expect(_listed(self.fixture, "test-the-adapter-against-real-cdd")).to(equal([f"{_FOLDER}keep-shelf.story.server.spec.py"]))

    with it("should list each heavy and e2e story for a judge to read whether it acts on a throwaway project"):
        expect(_listed(self.fixture, "act-on-a-throwaway-project")).to(equal([f"{_FOLDER}keep-shelf.story.server.spec.py", f"{_FOLDER}keep-shelf.story.ui.spec.ts"]))

    with it("should leave both to a judge"):
        expect([rule.requires_judge for rule in BY_SLUG.values()]).to(equal([True, True]))
