"""What a run of the rules pays of what they owe (*OwedPayment*): a catch-up after a restart pays them a batch at a time,
since paid in one refresh they held the graph's worker a minute on this repository, and a check arriving meanwhile
waited it out (card c62eddea46ce)."""

from expects import equal, expect
from mamba import before, context, description, it

from harness.graph.rules_owed import EVERY_OWED, OWED_NODES_A_BATCH, OWED_OF_READ, OwedPayment, RulesOwed


class _Root:
    """A practice's root as RulesOwed keeps what is owed on it: its data."""

    def __init__(self) -> None:
        self.data: dict = {}


def _root(checks: set[str], nodes: set[str]) -> _Root:
    root = _Root()
    RulesOwed(root).add(checks, nodes)
    return root


with description("what a catch-up pays next of what the rules owe"):

    with context("with a practice owing checks over the whole practice and nodes"):

        with before.each:
            self.practices = {"stories": _root(set(), set()), "clean_engineering": _root({"b-check", "a-check"}, {f"node-{index:05}" for index in range(OWED_NODES_A_BATCH + 1)})}
            self.pays = OwedPayment.from_owed(self.practices)

        with it("should pay one check over the whole practice of the first practice owing anything, before its nodes"):
            expect((self.pays.practice, sorted(self.pays.checks), len(self.pays.nodes))).to(equal(("clean_engineering", ["a-check"], 0)))

        with it("should pay nothing owed by any other practice"):
            expect(self.pays.owed_in("stories", RulesOwed(self.practices["clean_engineering"]))).to(equal((frozenset(), frozenset())))

        with context("once its checks are paid"):

            with it("should pay a batch of its owed nodes"):
                RulesOwed(self.practices["clean_engineering"]).paid_for(set(), {"a-check", "b-check"})
                expect(len(OwedPayment.from_owed(self.practices).nodes)).to(equal(OWED_NODES_A_BATCH))

    with context("with nothing owed"):

        with it("should pay nothing"):
            expect(OwedPayment.from_owed({"stories": _root(set(), set())})).to(equal(None))


with description("what a run of the rules pays, as a build's order carries it to the worker"):

    with it("should be the same batch once read back"):
        pays = OwedPayment("batch", "bdd", frozenset({"n1", "n2"}), frozenset({"c"}))
        expect(OwedPayment.from_document(pays.document)).to(equal(pays))

    with it("should pay what the files read owe for a check after an edit"):
        expect(OwedPayment.from_document(OWED_OF_READ.document).pays_read).to(equal(True))

    with it("should pay every rule owed for an order that names none"):
        expect(OwedPayment.from_document(None)).to(equal(EVERY_OWED))
