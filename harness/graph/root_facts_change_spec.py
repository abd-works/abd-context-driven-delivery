"""How the facts kept on a practice's root changed, which a worker's answer and an edit's order carry in place of the
facts themselves (*RootFactsChange*, card e4ac104994da)."""

from expects import be_none, equal, expect
from mamba import before, context, description, it

from harness.graph.root_facts_change import RootFactsChange
from harness.graph.rules_not_run import RULES_NOT_RUN_FACT

_NOT_RUN = {"checks": ["a-check"], "nodes": ["node-1", "node-2"]}
_WALKS = {"src/cart_spec.py": {"calls": ["Cart.total"]}}


with description("how the facts on a practice's root changed"):

    with before.each:
        self.before = {RULES_NOT_RUN_FACT: _NOT_RUN, "test_file_calls": _WALKS, "named": "Clean Engineering"}

    with context("with the rules of a node run and nothing else changed"):

        with before.each:
            self.change = RootFactsChange.between(self.before, {**self.before, RULES_NOT_RUN_FACT: {"checks": ["a-check"], "nodes": ["node-2"]}})

        with it("should carry none of the facts that kept their value"):
            expect(self.change.changed).to(equal({}))

        with it("should carry of the rules not yet run only the node whose rules ran"):
            expect(sorted(self.change.rules_not_run.ran_nodes)).to(equal(["node-1"]))

        with it("should give, taken on the facts before, the facts after"):
            expect(self.change.applied_to(self.before)).to(equal({**self.before, RULES_NOT_RUN_FACT: {"checks": ["a-check"], "nodes": ["node-2"]}}))

    with context("with a fact set again to another value"):

        with it("should carry that fact whole"):
            walks = {"src/cart_spec.py": {"calls": ["Cart.total", "Cart.tax"]}}
            expect(RootFactsChange.between(self.before, {**self.before, "test_file_calls": walks}).changed).to(equal({"test_file_calls": walks}))

    with context("with a fact gone"):

        with it("should take it off the facts it is taken on"):
            after = {RULES_NOT_RUN_FACT: _NOT_RUN, "test_file_calls": _WALKS}
            expect(RootFactsChange.between(self.before, after).applied_to(self.before)).to(equal(after))

    with context("with every rule run"):

        with it("should leave no rule not yet run on the facts it is taken on"):
            after = {"test_file_calls": _WALKS, "named": "Clean Engineering"}
            expect(RootFactsChange.between(self.before, after).applied_to(self.before)).to(equal(after))

    with context("with nothing changed"):

        with it("should be no change"):
            expect(RootFactsChange.between(self.before, dict(self.before))).to(be_none)

    with it("should be the same change once read back"):
        change = RootFactsChange.between(self.before, {"test_file_calls": {}, RULES_NOT_RUN_FACT: {"checks": [], "nodes": ["node-3"]}})
        expect(RootFactsChange.from_record(change.record).applied_to(self.before)).to(equal(change.applied_to(self.before)))
