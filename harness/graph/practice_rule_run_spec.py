"""The rules each node of a practice is asked for are worked out from the practice's checks and the overlays its graph
applies: those are the same for every node of the practice, so the graph works them out once for each practice, not
once for each node (ryder-03: a first load of a large working copy spent a seventh of its time on them)."""

import shutil
from pathlib import Path

from expects import be_above, be_below, equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from harness.graph.graph_rules_collection import GraphRulesCollection
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS


class CountedSupplements(list):
    """A practice's supplements, counting each time something walks them."""

    def __init__(self, supplements) -> None:
        super().__init__(supplements)
        self.walks = 0

    def __iter__(self):
        self.walks += 1
        return super().__iter__()


class CountedOverlays:
    """A graph's applied overlays, counting each time a practice's checks are merged from them."""

    def __init__(self, applied) -> None:
        self._applied = applied
        self.merges = 0

    def checks_of(self, practice, overlays=None):
        self.merges += 1
        return self._applied.checks_of(practice, overlays)

    def __getattr__(self, name):
        return getattr(self._applied, name)


with description("a practice's rules asked for by each node it holds"):

    with before.all:
        self.folder = Path(SPEC_FOLDERS.made())
        (self.folder / "src").mkdir()
        classes = "".join(f"class Item{index}:\n    def price(self):\n        return {index}\n\n" for index in range(20))
        (self.folder / "src" / "items.py").write_text(classes, encoding="utf-8")
        self.graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
        self.graph.load_files(str(self.folder), ["clean_engineering"], ["src"])
        self.practice = self.graph.practices.held["clean_engineering"]
        self.nodes = self.practice.reading.in_graph.nodes()

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("once its rules checked every node"):

        with it("should keep no rules on a node they found nothing on"):
            clean = [node.name for node in self.nodes if not node.violations]
            expect([node.name for node in self.nodes if node.has_rules_made and not node.violations]).to(equal([]))
            expect(clean).not_to(equal([]))

        with it("should keep its rules on each node they found a violation on"):
            expect(all(node.has_rules_made for node in self.nodes if node.violations)).to(equal(True))

        with it("should keep on a node they found a violation on only the rules that found one"):
            violated = [node for node in self.nodes if node.violations]
            expect([rule.slug for node in violated for rule in node.rules.made if not rule.is_failing]).to(equal([]))
            expect(violated).not_to(equal([]))

        with it("should show every rule its type carries on a node they found a violation on, keeping none of those that found nothing"):
            node = next(node for node in self.nodes if node.violations)
            shown = [rule.slug for rule in node.rules.shown]
            expect((len(shown) > len(node.rules.failed_slugs), [rule.slug for rule in node.rules.made if not rule.is_failing])).to(equal((True, [])))

        with it("should keep a node they found nothing on out of the nodes a violation can be on"):
            ruled = self.practice.reading.in_graph.ruled_nodes()
            expect([node.name for node in ruled if not node.violations]).to(equal([]))

    with context("by a practice a supplement adds rules to"):

        with before.all:
            self.supplements = CountedSupplements(self.practice.working_set.supplements)
            self.practice.working_set.supplements = self.supplements
            self.overlays = CountedOverlays(self.graph.applied_patterns)
            self.graph.applied_patterns = self.overlays
            self.rules = [GraphRulesCollection.from_node(node) for node in self.nodes]

        with it("should hold many nodes"):
            expect(len(self.nodes)).to(be_above(40))

        with it("should give each node its rules"):
            expect(all(rules.slugs for rules in self.rules)).to(equal(True))

        with it("should walk the practice's supplements at most once, however many nodes ask"):
            expect(self.supplements.walks).to(be_below(2))

        with it("should merge the practice's checks at most once, however many nodes ask"):
            expect(self.overlays.merges).to(be_below(2))
