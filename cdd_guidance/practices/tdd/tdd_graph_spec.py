"""TDD's graph rules on the test files of the practices it supplements: a BDD spec, and a Stories acceptance test read
as its Story. Each example is read through the real working-copy build, with TDD's overlay recording the tier and the
real resources of each file, as a live load does."""

from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices and TDD with the practice catalogue
from cdd_guidance.practices.bdd.rules.rule_examples import spec_fixture
from cdd_guidance.practices.stories.rules.rule_examples import stories_fixture
from cdd_guidance.practices.tdd.rules import BY_SLUG
from cdd_guidance.practices.tdd.rules.rule_examples import SPEC_REACHING_A_PROCESS, assert_tdd_example_pair
from cdd_guidance.practices.bdd.bdd import Bdd
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.files_read_spec_support import files_read
from harness.graph.rule_fixture import RuleFixture, RulePair

_STORY_EXAMPLES = Path(__file__).resolve().parent / "practices" / "stories" / "model" / "typescript" / "_examples"
# A spec whose first describe holds its example inside a context, a level deeper than the second describe's example: its
# parse lists the second describe's example first, its source the first describe's.
_SPEC_OPENING_WITH_A_DEEPER_EXAMPLE = """
with description("a cart"):
    with context("that is empty"):
        with it("should total nothing"):
            pass

with description("a till"):
    with it("should open"):
        pass
"""

def story_pair(slug: str) -> RulePair:
    root = _STORY_EXAMPLES / slug
    return RulePair(BY_SLUG[slug], stories_fixture(root / "faulty"), stories_fixture(root / "repaired"))


with description("a test file TDD checks in the graph") as self:
    with context("that is a BDD unit spec"):
        with it("should be flagged for reaching a real process, and pass once it fakes the boundary"):
            assert_tdd_example_pair("unit-tier-fakes-every-boundary")

        with it("should carry the rule under TDD's name"):
            schema = spec_fixture(SPEC_REACHING_A_PROCESS).practice.reading.in_graph.rule_run.schema
            expect(schema.rule_label("Spec", "unit-tier-fakes-every-boundary")).to(equal("tdd.bdd.Spec.unit-tier-fakes-every-boundary"))

    with context("that is a BDD heavy spec"):
        with it("should reach a real process without being flagged"):
            fixture = spec_fixture(SPEC_REACHING_A_PROCESS, filename="widget_heavy_spec.py")
            spec = next(iter(fixture.practice.reading.in_graph.nodes("Spec")))
            expect((spec.get_fact("tier"), fixture.hits(BY_SLUG["unit-tier-fakes-every-boundary"]))).to(equal(("heavy", [])))

    # CDR 0005, graph_incremental_heavy_spec: the subject was taken from the first example in the order the graph held
    # the examples, which was the parse's order in a fresh build and the source's for a spec a refresh kept, so a refresh
    # of any other file flipped it; the build now puts the nodes in source order before TDD's overlay reads them.
    with context("that is a BDD spec whose first describe holds its example deeper than the next describe does"):
        with before.all:
            self.fixture = RuleFixture(Bdd, {"widget_spec.py": _SPEC_OPENING_WITH_A_DEEPER_EXAMPLE.strip() + "\n", "gadget_spec.py": "with description(\"a gadget\"):\n    with it(\"should hum\"):\n        pass\n"})
            self.subject = lambda: next(spec for spec in self.fixture.practice.reading.in_graph.nodes("Spec") if spec.source.file == "widget_spec.py").get_fact("subject")

        with it("should take the describe its file opens with as its subject"):
            expect(self.subject()).to(equal("a cart"))

        with context("that is kept by a refresh of another spec"):
            with before.all:
                self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "gadget_spec.py")])

            with it("should keep the subject a fresh build gives it"):
                expect(self.subject()).to(equal("a cart"))

    # Card d66cdab2e077 (#187): a refresh of one file read every test file of the repository again for its tier, the
    # resources it imports and the boundaries it stubs, whatever file changed; a test file is read again only when its
    # text changed since.
    with context("that is a BDD spec kept by a refresh of another spec whose text changed"):
        with before.all:
            fixture = RuleFixture(Bdd, {"widget_spec.py": _SPEC_OPENING_WITH_A_DEEPER_EXAMPLE.strip() + "\n", "gadget_spec.py": "with description(\"a gadget\"):\n    with it(\"should hum\"):\n        pass\n"})
            (fixture.root / "gadget_spec.py").write_text("import subprocess\n\nwith description(\"a gadget\"):\n    with it(\"should hum\"):\n        pass\n", encoding="utf-8")
            with files_read() as read:
                fixture.practice.reading.graph.refresh([str(fixture.root / "gadget_spec.py")])
            self.read = {path.name for path in read}
            self.gadget = next(spec for spec in fixture.practice.reading.in_graph.nodes("Spec") if spec.source.file == "gadget_spec.py")

        with it("should not be read again"):
            expect([file in self.read for file in ("gadget_spec.py", "widget_spec.py")]).to(equal([True, False]))

        with it("should leave the spec that changed with what it imports now"):
            expect([module for _file, _line, module in self.gadget.get_fact("real_resources")]).to(equal(["subprocess"]))

    # Card 9a4a99728aad: each refresh searched every test file the graph holds again for the boundaries it stubs and
    # the real resources it imports, once for each story or spec it holds, about 0.5 s of a check of one file; a text
    # searched before is answered as it was.
    with context("that is a BDD spec kept by a refresh of another spec, searched for stand-ins and real resources"):
        with before.all:
            from cdd_guidance.practices.tdd import tiers

            fixture = RuleFixture(Bdd, {"widget_spec.py": _SPEC_OPENING_WITH_A_DEEPER_EXAMPLE.strip() + "\n", "gadget_spec.py": "with description(\"a gadget\"):\n    with it(\"should hum\"):\n        pass\n"})
            widget = (fixture.root / "widget_spec.py").read_text(encoding="utf-8")
            self.searched: list[str] = []
            patterns = {"_STUB": tiers._STUB, "_REAL_RESOURCE": tiers._REAL_RESOURCE}

            class _Counted:
                def __init__(self, name, pattern):
                    self.name, self.pattern = name, pattern

                def finditer(inner, text):
                    if text == widget:
                        self.searched.append(inner.name)
                    return inner.pattern.finditer(text)

            for name, pattern in patterns.items():
                setattr(tiers, name, _Counted(name, pattern))
            try:
                fixture.practice.reading.graph.refresh([str(fixture.root / "gadget_spec.py")])
            finally:
                for name, pattern in patterns.items():
                    setattr(tiers, name, pattern)

        with it("should not search the spec kept again"):
            expect(self.searched).to(equal([]))

    # Card bdf717056bba, B: each refresh recorded again the tier, resources and stand-ins of every spec and story the graph
    # holds, 1,579 of them on this repository, whatever file changed; a node is recorded when the refresh read it or one
    # of its test files again.
    with context("that is a BDD spec kept by a refresh of another spec, recorded by the TDD overlay"):
        with before.all:
            from unittest.mock import patch

            from cdd_guidance.practices.tdd.graph_overlay import TddOverlay

            fixture = RuleFixture(Bdd, {"widget_spec.py": _SPEC_OPENING_WITH_A_DEEPER_EXAMPLE.strip() + "\n", "gadget_spec.py": "with description(\"a gadget\"):\n    with it(\"should hum\"):\n        pass\n"})
            (fixture.root / "gadget_spec.py").write_text("import subprocess\n\nwith description(\"a gadget\"):\n    with it(\"should hum\"):\n        pass\n", encoding="utf-8")
            record, self.recorded = TddOverlay._record, []
            with patch.object(TddOverlay, "_record", lambda overlay, node, files, texts: (self.recorded.extend(files), record(overlay, node, files, texts))[1]):
                fixture.practice.reading.graph.refresh([str(fixture.root / "gadget_spec.py")])
            self.widget = next(spec for spec in fixture.practice.reading.in_graph.nodes("Spec") if spec.source.file == "widget_spec.py")

        with it("should record only the spec the refresh read again"):
            expect(self.recorded).to(equal(["gadget_spec.py"]))

        with it("should keep the tier it recorded before on the spec kept"):
            expect(self.widget.get_fact("tier")).to(equal("unit"))

    # Card 055a899e26f5: what a test file imports and stubs is kept by its text, so a spec whose text changed is searched
    # again and holds what it imports and stubs now.
    with context("that is a BDD unit spec whose text changes, then is refreshed"):
        with before.all:
            first = "import subprocess\nfrom unittest.mock import Mock\n\nwith description(\"a gadget\"):\n    with it(\"should hum\"):\n        Mock()\n"
            now = "import socket\n\nwith description(\"a gadget\"):\n    with it(\"should hum\"):\n        FakeGit()\n"
            fixture = RuleFixture(Bdd, {"gadget_spec.py": first})
            (fixture.root / "gadget_spec.py").write_text(now, encoding="utf-8")
            fixture.practice.reading.graph.refresh([str(fixture.root / "gadget_spec.py")])
            self.gadget = next(spec for spec in fixture.practice.reading.in_graph.nodes("Spec") if spec.source.file == "gadget_spec.py")

        with it("should hold the real resources it imports now"):
            expect([module for _file, _line, module in self.gadget.get_fact("real_resources")]).to(equal(["socket"]))

        with it("should hold the boundaries it stubs now"):
            expect([stub for _line, stub in self.gadget.get_fact("stubbed_boundaries")]).to(equal(["FakeGit"]))

    with context("that is a Stories acceptance test"):
        with it("should be flagged for reaching a real socket, and pass once it uses a fake"):
            story_pair("unit-tier-fakes-every-boundary").check()

        # Card e042c4b55901: the overlay read only a story whose node stood in its test, so a story on the story map, which
        # stands on the map's line, had its test's imports read by nobody and the rule passed it unseen.
        with context("whose story is on the story map"):
            with it("should be flagged at the line of its test that reaches a real socket"):
                faulty = (_STORY_EXAMPLES / "unit-tier-fakes-every-boundary" / "faulty" / "tests" / "probe-port" / "probe_port_story.test.ts").read_text(encoding="utf-8")
                fixture = RuleFixture(Stories, {".context/story-map.md": "# (E) Watch Ports\n## (E) Probe Ports\n### (S) Person --> Probe Port\n",
                                                "story_tests/watch-ports/probe-ports/probe-port/probe_port_story.test.ts": faulty})
                expect(fixture.hits(BY_SLUG["unit-tier-fakes-every-boundary"])).to(equal([
                    "story_tests/watch-ports/probe-ports/probe-port/probe_port_story.test.ts:1: a unit test imports net; put a fake at that "
                    "boundary and cover the real one in a heavy test."]))
