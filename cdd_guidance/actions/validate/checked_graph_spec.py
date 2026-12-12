"""BDD spec — the graph a validate call checks: built from its files, the session's saved graph, or the graph files it
names, each read through the one reader of graph files, SavedGraph.from_file."""

import sys
from pathlib import Path
from unittest.mock import patch

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("cdd_guidance/practices", "tools", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.actions.validate.checked_graph import CheckedGraph, NamedToCheck
from harness.agent_tools.tool_call import ToolCall
from harness.graph.saved_graph import SavedGraph
from space.session.spec_support.throwaway_project import ThrowawayProject

_FIXTURES = Path(__file__).resolve().with_name("fixtures")
_SAVED_GRAPH = _FIXTURES / "saved-graph" / ".context" / "graph.json"
_NODE_LIST = _FIXTURES / "sample-graph-violations.json"
_ONE_CONTROL_TWO_GAPS = _FIXTURES / "one-control-two-gaps-graph.json"


def _checked(named):
    """A validate call's checked graph for the graph files named, in a throwaway project, and the project."""
    throwaway = ThrowawayProject()
    session = ToolCall(project=throwaway.root).session
    return CheckedGraph(session, [], NamedToCheck(graph=named)), throwaway


with description("a validate call's checked graph"):
    with context("that was named a saved graph document"):
        with before.each:
            self.graph, self.throwaway = _checked(str(_SAVED_GRAPH))
            self.violations = self.graph.violations()

        with after.each:
            self.throwaway.close()

        with it("should read every practice's violations"):
            expect([violation.rule for violation in self.violations]).to(
                equal(["limit-operation-parameters", "load-with-identity-in-hand"])
            )

        with it("should place each violation at its node's file"):
            expect(self.violations[1].location).to(equal("src/orders/order.ts"))

        with it("should name the practice that found each violation"):
            expect(self.violations[1].practice).to(equal("ddd"))

    # A control lacks two relationships its schema requires: one rule, two findings.
    with context("that holds one node found breaking one rule in two ways"):
        with before.each:
            self.graph, self.throwaway = _checked(str(_ONE_CONTROL_TWO_GAPS))
            self.violations = self.graph.violations()

        with after.each:
            self.throwaway.close()

        with it("should report each finding"):
            expect([violation.message.split(" relationship")[0] for violation in self.violations]).to(equal([
                "StoryDemoControl 'Products' has no boundField", "StoryDemoControl 'Products' has no belongsTo"]))

    with context("that was named the node list graph.return_nodes answers with"):
        with before.each:
            self.graph, self.throwaway = _checked(str(_NODE_LIST))
            self.violations = self.graph.violations()

        with after.each:
            self.throwaway.close()

        with it("should read the violation on each violating rule"):
            expect([violation.rule for violation in self.violations]).to(equal(["limit-operation-parameters"]))

        with it("should name the practice of the node each violation was found on"):
            expect(self.violations[0].practice).to(equal("clean_engineering"))

    with context("that was named several graph files and is kept beside a report"):
        with before.each:
            self.graph, self.throwaway = _checked([str(_SAVED_GRAPH), str(_SAVED_GRAPH), str(_NODE_LIST)])
            self.saved = self.throwaway.root / "report.json"
            self.graph.save_at(self.saved)

        with after.each:
            self.throwaway.close()

        with it("should keep every hit of every graph"):
            expect(len(SavedGraph.from_file(self.saved).violations())).to(equal(5))

        with it("should keep each hit's message"):
            messages = sorted({violation.described for violation in SavedGraph.from_file(self.saved).violations()})
            named = [*SavedGraph.from_file(_SAVED_GRAPH).violations(), *SavedGraph.from_file(_NODE_LIST).violations()]
            expect(messages).to(equal(sorted({violation.described for violation in named})))

        with it("should keep only the practices asked for, as the board's report reads them"):
            rules = {violation.rule for violation in SavedGraph.from_file(self.saved).violations(["ddd"])}
            expect(rules).to(equal({"load-with-identity-in-hand"}))

    # One object answers for the saved graph file: the session's graph, which saves it and reads it back.
    with context("that checks the session's saved graph"):
        with before.each:
            self.throwaway = ThrowawayProject()
            session = ToolCall(project=self.throwaway.root).session
            self.saved = session.graph.saved_file.path
            self.saved.parent.mkdir(parents=True, exist_ok=True)
            self.saved.write_bytes(_SAVED_GRAPH.read_bytes())
            self.graph = CheckedGraph(session, [], NamedToCheck(graph=True))
            self.files = self.graph.files

        with after.each:
            self.throwaway.close()

        with it("should read the file the session's graph saves in"):
            expect(self.files).to(equal([self.saved]))

        with it("should report the violations that file holds"):
            expect([violation.rule for violation in self.graph.violations()]).to(
                equal(["limit-operation-parameters", "load-with-identity-in-hand"])
            )

    # Card 2f5349326f11: parsing the saved file back took about three seconds of a five-second validate on this
    # repository, while the session's graph in this process held the same.
    with context("that checks the session's graph, which this process holds whole"):
        with before.each:
            self.throwaway = ThrowawayProject()
            session = ToolCall(project=self.throwaway.root).session
            self.saved = session.graph.saved_file.path
            self.saved.parent.mkdir(parents=True, exist_ok=True)
            self.saved.write_text("not a saved graph", encoding="utf-8")
            held = SavedGraph.from_file(_SAVED_GRAPH)
            with patch.object(type(session.graph.reads), "read_held", lambda reads, read: held):
                self.graph = CheckedGraph(session, [], NamedToCheck(graph=True))

        with after.each:
            self.throwaway.close()

        with it("should name the file the session's graph saves in"):
            expect(self.graph.files).to(equal([self.saved]))

        with it("should report the violations of the graph this process holds, without reading that file"):
            expect([violation.rule for violation in self.graph.violations()]).to(
                equal(["limit-operation-parameters", "load-with-identity-in-hand"])
            )

    with context("that checks a graph one of whose violations a person accepted"):
        with before.each:
            self.graph, self.throwaway = _checked(str(_SAVED_GRAPH))
            self.accepted = self.graph.found()[0]
            self.graph.session.accepted_violations.accept(self.accepted)

        with after.each:
            self.throwaway.close()

        with it("should leave the accepted violation out of the violations it reports"):
            expect([violation.rule for violation in self.graph.violations()]).to(equal(["load-with-identity-in-hand"]))

        with it("should name the accepted violation as accepted"):
            expect(self.graph.accepted()).to(equal([self.accepted]))

        with it("should still find it, so the session's history never records it as fixed"):
            expect([violation.rule for violation in self.graph.found()]).to(equal(["limit-operation-parameters", "load-with-identity-in-hand"]))

        with it("should report it again once the acceptance is taken back"):
            self.graph.session.accepted_violations.reopen(self.accepted)
            expect([violation.rule for violation in self.graph.violations()]).to(equal(["limit-operation-parameters", "load-with-identity-in-hand"]))


_STORY_MAP = "# (E) Sell Books\n## (E) Take Orders\n### (S) Customer --> Place Order\n"
_UNPLACED = (
    "# Sub-epic: Take Orders\n\n"
    "## Story: Gift Order\n\n#### Scenario: Gift one book\n\n*Given* a Customer\n*When* the Customer gifts a book\n*Then* the gift is sent\n\n"
    "## Story: Wrap Order\n\n#### Scenario: Wrap one book\n\n*Given* a Customer\n*When* the Customer wraps a book\n*Then* the book is wrapped\n"
)


with description("a validate call's checked graph in a session that links its stories"):
    with before.each:
        from harness.graph.rule_fixture import RuleFixture
        from cdd_guidance.practices.stories.stories import Stories

        fixture = RuleFixture(Stories, {"story-map.md": _STORY_MAP, "story_tests/sell-books/take-orders/take_orders_story.test.md": _UNPLACED})
        self.throwaway = ThrowawayProject()
        session = ToolCall(project=self.throwaway.root).session
        gift = next(node for node in fixture.practice.reading.in_graph.nodes("Story") if node.name == "Gift Order")
        session.keep_text(f"## Story: [Gift Order](#{gift.path})\n")
        saved = self.throwaway.root / "stories-graph.json"
        saved.write_text(SavedGraph.from_graph(fixture.practice.reading.graph).text, encoding="utf-8")
        self.found = CheckedGraph(session, [], NamedToCheck(graph=str(saved))).found()

    with after.each:
        self.throwaway.close()

    with it("should keep a violation on a story it links"):
        expect(any("Gift Order" in violation.described for violation in self.found)).to(equal(True))

    with it("should leave out a violation on a story map node outside those stories, another increment's work"):
        expect(any("Wrap Order" in violation.described for violation in self.found)).to(equal(False))
