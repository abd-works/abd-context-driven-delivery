"""A graph rule that requires a judge lists candidates for a judge or a person to read; a rule that does not is checked,
and what it finds is an error."""

import json
import time
import tracemalloc
from pathlib import Path

from expects import be_false, be_true, equal, expect
from mamba import before, context, description, it

from harness.graph.graph import Graph, Node, Source
from harness.graph.graph_rules_collection import GraphRule
from harness.graph.practice_rule import PracticeGraphRule
from harness.graph.saved_graph import NodeIdentity, SavedGraph
from harness.graph.violation import Finding, Violation
from harness.installation.data_class import data_of
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue

_SLUG = "limit-operation-parameters"
_MESSAGE = "Operation 'place' may name a gesture, not what the person means to do."


class _CountedRule(PracticeGraphRule):
    slug = _SLUG
    node_types = ("Operation",)


class _ReadRule(_CountedRule):
    requires_judge = True


def _operation_ruled_by(check: PracticeGraphRule) -> Node:
    """An operation whose rule is run by check, which has found one thing on it."""
    graph = Graph()
    graph.reads.open(Path("."))
    practice = graph.practices.named("clean_engineering")
    place = Node(practice, NodeIdentity(type="Operation", node_id="clean_engineering:Operation:place", name="place"), Source("order.py", 1, 2))
    place.rules.entries[_SLUG] = GraphRule(place, _SLUG, check)
    place.rules.entries[_SLUG].record(Finding(place, _MESSAGE))
    return place


with description("a graph rule's finding on a node"):
    with context("of a rule a program decides"):
        with before.each:
            self.rule = _operation_ruled_by(_CountedRule()).rules[_SLUG]

        with it("should say the rule is violating"):
            expect(self.rule.status).to(equal("violating"))

        with it("should say the rule requires no judge"):
            expect(data_of(self.rule)["requires_judge"]).to(be_false)

        with it("should be an error"):
            expect(self.rule.violations[0].severity).to(equal("error"))

    with context("of a rule that requires a judge"):
        with before.each:
            self.place = _operation_ruled_by(_ReadRule())
            self.rule = self.place.rules[_SLUG]

        with it("should say the rule has a candidate"):
            expect(self.rule.status).to(equal("candidate"))

        with it("should say the rule requires a judge"):
            expect(data_of(self.rule)["requires_judge"]).to(be_true)

        with it("should be a candidate, not an error"):
            expect(self.rule.violations[0].severity).to(equal("candidate"))

        with it("should stay a candidate when read back from the data a saved graph keeps"):
            expect(Violation.from_data(data_of(self.rule.violations[0])).severity).to(equal("candidate"))

        with it("should be kept by a graph made from the nodes a query returned"):
            returned = [{"practice": "clean_engineering", "rules": [data_of(self.rule)]}]
            kept = SavedGraph.from_text(json.dumps(returned)).violations()
            expect([violation.severity for violation in kept]).to(equal(["candidate"]))

        with it("should still be found by a filter that asks for the nodes with findings"):
            expect(self.place.failed_rules).to(equal([_SLUG]))

    with context("of a rule a program decides, that lists one finding for a judge"):
        with before.each:
            self.place = _operation_ruled_by(_CountedRule())
            self.rule = self.place.rules[_SLUG]
            self.rule.record(Finding(self.place, "Operations 'place' and 'put' may do the same work.", candidate=True))

        with it("should keep the finding the program decided an error"):
            expect(self.rule.violations[0].severity).to(equal("error"))

        with it("should keep the finding it lists for a judge a candidate"):
            expect(self.rule.violations[1].severity).to(equal("candidate"))

        with it("should keep the candidate a candidate when its node's rule takes it back from a saved graph"):
            restored = GraphRule(self.place, _SLUG, _CountedRule())
            restored.restore(Violation.from_data(data_of(self.rule.violations[1])))
            expect(restored.violations[0].severity).to(equal("candidate"))

        with it("should say the rule is violating while one finding is an error"):
            expect(self.rule.status).to(equal("violating"))

    with context("of a rule a program decides, that only lists findings for a judge on a node"):
        with it("should say the rule has a candidate there"):
            practice = _operation_ruled_by(_CountedRule()).practice
            checked = Node(practice, NodeIdentity(type="Operation", node_id="clean_engineering:Operation:put", name="put"), Source("order.py", 3, 4))
            checked.rules.entries[_SLUG] = GraphRule(checked, _SLUG, _CountedRule())
            checked.rules.entries[_SLUG].record(Finding(checked, "Operations 'put' and 'place' may do the same work.", candidate=True))
            expect(checked.rules[_SLUG].status).to(equal("candidate"))


# Different findings of one rule on one node, as scenarios-differ-in-when-or-outcome finds for every pair of a story's
# scenarios: 4,950 of them took 4.1 s to record, each compared with every message found before it (card 3014eca50504).
_FINDINGS_ON_ONE_NODE = 3_000
_RECORDING_BUDGET_SECONDS = 0.05


def _seconds_recording_different_findings(count: int) -> tuple[float, int]:
    """How long the rule on one operation took to record count findings, each with a message of its own, and how many
    violations it keeps."""
    place = _operation_ruled_by(_CountedRule())
    rule = place.rules[_SLUG]
    findings = [Finding(place, f"{_MESSAGE} ({number})") for number in range(count)]
    started = time.perf_counter()
    for finding in findings:
        rule.record(finding)
    return time.perf_counter() - started, len(rule.violations)


with description("a graph rule recording many different findings on one node"):
    with it("should keep each of them"):
        expect(_seconds_recording_different_findings(_FINDINGS_ON_ONE_NODE)[1]).to(equal(_FINDINGS_ON_ONE_NODE + 1))

    with it("should record 3,000 of them within 50 ms"):
        expect(_seconds_recording_different_findings(_FINDINGS_ON_ONE_NODE)[0] < _RECORDING_BUDGET_SECONDS).to(be_true)


# A graph holds a rule of each node for every rule that applies to it, about 245,000 on this repository, and nearly all
# find nothing: each held an empty list and two empty sets of its own, about 490 bytes of its 964 (card 1e44d8314d0e).
_RULES_MADE = 1_000
_BYTES_A_RULE_WITH_NO_FINDINGS = 600


def _bytes_a_rule_with_no_findings() -> float:
    """How many bytes each of many rules on one operation takes, none of them having found anything."""
    place = _operation_ruled_by(_CountedRule())
    check, schema = _CountedRule(), place.schema
    tracemalloc.start()
    try:
        before = tracemalloc.get_traced_memory()[0]
        rules = [GraphRule(place, _SLUG, check, schema) for _rule in range(_RULES_MADE)]
        taken = tracemalloc.get_traced_memory()[0] - before
    finally:
        tracemalloc.stop()
    del rules
    return taken / _RULES_MADE


with description("a graph rule that has found nothing on its node"):
    with it("should hold no list or sets of its own, under 600 bytes a rule"):
        expect(_bytes_a_rule_with_no_findings() < _BYTES_A_RULE_WITH_NO_FINDINGS).to(be_true)


def _bytes_a_rule_cleared_of_its_findings() -> float:
    """How many bytes each of many rules on one operation still takes once it found something and forgot it."""
    place = _operation_ruled_by(_CountedRule())
    check, schema = _CountedRule(), place.schema
    tracemalloc.start()
    try:
        before = tracemalloc.get_traced_memory()[0]
        rules = [GraphRule(place, _SLUG, check, schema) for _rule in range(_RULES_MADE)]
        for rule in rules:
            rule.record(Finding(place, _MESSAGE))
            rule.forget_found()
        taken = tracemalloc.get_traced_memory()[0] - before
    finally:
        tracemalloc.stop()
    del rules
    return taken / _RULES_MADE


# A rule forgets what it found before its check runs again (GraphRule.forget_found), and holds again the empty list and
# sets every rule that found nothing shares (card 1e44d8314d0e): what it then finds goes on a list and sets of its own.
with description("a graph rule cleared of what it found on its node"):
    with before.each:
        self.place = _operation_ruled_by(_CountedRule())
        self.rule = self.place.rules[_SLUG]
        self.rule.forget_found()

    with it("should hold no violation"):
        expect(self.rule.status).to(equal("passing"))

    with it("should hold no list or sets of its own, under 600 bytes a rule"):
        expect(_bytes_a_rule_cleared_of_its_findings() < _BYTES_A_RULE_WITH_NO_FINDINGS).to(be_true)

    with context("that finds the same thing again"):
        with before.each:
            self.rule.record(Finding(self.place, _MESSAGE))

        with it("should keep it again"):
            expect([violation.message for violation in self.rule.violations]).to(equal([_MESSAGE]))

        with it("should leave a rule that found nothing holding nothing"):
            untouched = GraphRule(self.place, _SLUG, _CountedRule())
            expect(untouched.violations).to(equal([]))

        with it("should keep it once, recorded twice"):
            self.rule.record(Finding(self.place, _MESSAGE))
            expect(len(self.rule.violations)).to(equal(1))
