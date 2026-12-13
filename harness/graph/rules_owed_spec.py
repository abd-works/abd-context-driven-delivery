"""What a run of the rules pays of what they owe (*OwedPayment*): a catch-up after a restart pays them a batch at a time,
since paid in one refresh they held the graph's worker a minute on this repository, and a check arriving meanwhile
waited it out (card c62eddea46ce)."""

from expects import equal, expect
from mamba import before, context, description, it

from harness.graph.rules_owed import BATCH_SECONDS, EVERY_OWED, FEWEST_BATCH_NODES, MOST_BATCH_NODES, OWED_NODES_A_BATCH, OWED_OF_READ, BatchSizes, OwedPayment, RulesOwed


class _Root:
    """A practice's root as RulesOwed keeps what is owed on it: its data."""

    def __init__(self) -> None:
        self.data: dict = {}


def _root(checks: set[str], nodes: set[str]) -> _Root:
    root = _Root()
    RulesOwed(root).add(checks, nodes)
    return root


# The checks over the whole practice each practice runs, by its key.
_WHOLE_CHECKS = {"stories": frozenset({"stories-check"}), "clean_engineering": frozenset({"a-check", "b-check"})}


with description("what a catch-up pays next of what the rules owe"):

    with context("with a practice owing checks over the whole practice and nodes"):

        with before.each:
            self.practices = {"stories": _root(set(), set()), "clean_engineering": _root({"b-check", "a-check"}, {f"node-{index:05}" for index in range(OWED_NODES_A_BATCH + 1)})}
            self.pays = OwedPayment.from_owed(self.practices, _WHOLE_CHECKS)

        with it("should pay one check over the whole practice of the first practice owing anything, before its nodes"):
            expect((self.pays.practice, sorted(self.pays.checks), len(self.pays.nodes))).to(equal(("clean_engineering", ["a-check"], 0)))

        with it("should pay nothing owed by any other practice"):
            expect(self.pays.owed_in("stories", RulesOwed(self.practices["clean_engineering"]))).to(equal((frozenset(), frozenset())))

        with context("once its checks are paid"):

            with it("should pay a batch of its owed nodes"):
                RulesOwed(self.practices["clean_engineering"]).paid_for(set(), {"a-check", "b-check"})
                expect(len(OwedPayment.from_owed(self.practices, _WHOLE_CHECKS).nodes)).to(equal(OWED_NODES_A_BATCH))

        with context("with its batches sized by the time they took"):

            with it("should pay as many of its owed nodes as its next batch is sized to"):
                RulesOwed(self.practices["clean_engineering"]).paid_for(set(), {"a-check", "b-check"})
                sizes = BatchSizes()
                sizes.took(OwedPayment("batch", "clean_engineering", frozenset({f"n{index}" for index in range(40)})), BATCH_SECONDS / 2)
                expect(len(OwedPayment.from_owed(self.practices, _WHOLE_CHECKS, sizes).nodes)).to(equal(80))

    with context("with nothing owed"):

        with it("should pay nothing"):
            expect(OwedPayment.from_owed({"stories": _root(set(), set())}, _WHOLE_CHECKS)).to(equal(None))

    # Card 8df196c59ccd: every rule of Stories owed by its name, node rules among them, took a batch each, 32 batches
    # that ran nothing at about 0.2 s each.
    with context("with a practice owing rules by name that check no whole practice"):

        with context("beside a check over the whole practice"):

            with it("should pay them with that check, in one batch"):
                pays = OwedPayment.from_owed({"clean_engineering": _root({"a-check", "node-rule", "other-node-rule"}, set())}, _WHOLE_CHECKS)
                expect(sorted(pays.checks)).to(equal(["a-check", "node-rule", "other-node-rule"]))

        with context("beside owed nodes alone"):

            with it("should pay them with the first batch of its nodes"):
                pays = OwedPayment.from_owed({"clean_engineering": _root({"node-rule"}, {"node-1", "node-2"})}, _WHOLE_CHECKS)
                expect((sorted(pays.checks), sorted(pays.nodes))).to(equal((["node-rule"], ["node-1", "node-2"])))


with description("what a run of the rules pays, as a build's order carries it to the worker"):

    with it("should be the same batch once read back"):
        pays = OwedPayment("batch", "bdd", frozenset({"n1", "n2"}), frozenset({"c"}))
        expect(OwedPayment.from_document(pays.document)).to(equal(pays))

    with it("should pay what the files read owe for a check after an edit"):
        expect(OwedPayment.from_document(OWED_OF_READ.document).pays_read).to(equal(True))

    with it("should pay every rule owed for an order that names none"):
        expect(OwedPayment.from_document(None)).to(equal(EVERY_OWED))


def _batch(practice: str, nodes: int) -> OwedPayment:
    return OwedPayment("batch", practice, frozenset({f"node-{index:05}" for index in range(nodes)}))


with description("how many nodes the next batch of a practice's node rules takes"):

    with before.each:
        self.sizes = BatchSizes()

    with context("before any batch of the practice ran"):

        with it("should take the first batch's count"):
            expect(self.sizes.nodes_of("bdd")).to(equal(OWED_NODES_A_BATCH))

    with context("after a batch that took its time"):

        with it("should take the same count again"):
            self.sizes.took(_batch("bdd", 100), BATCH_SECONDS)
            expect(self.sizes.nodes_of("bdd")).to(equal(100))

    with context("after a batch that took twice its time"):

        with it("should take half as many"):
            self.sizes.took(_batch("bdd", 100), 2 * BATCH_SECONDS)
            expect(self.sizes.nodes_of("bdd")).to(equal(50))

    with context("after a batch far quicker than its time"):

        with it("should take at most twice as many"):
            self.sizes.took(_batch("bdd", 100), BATCH_SECONDS / 100)
            expect(self.sizes.nodes_of("bdd")).to(equal(200))

    with context("after a batch far slower than its time"):

        with it("should take no fewer than the fewest"):
            self.sizes.took(_batch("bdd", 100), 100 * BATCH_SECONDS)
            expect(self.sizes.nodes_of("bdd")).to(equal(FEWEST_BATCH_NODES))

    with context("after quick batches already at the most"):

        with it("should take no more than the most"):
            self.sizes.took(_batch("bdd", MOST_BATCH_NODES), BATCH_SECONDS / 100)
            expect(self.sizes.nodes_of("bdd")).to(equal(MOST_BATCH_NODES))

    with context("after a batch of another practice"):

        with it("should size only that practice's batches"):
            self.sizes.took(_batch("stories", 100), 2 * BATCH_SECONDS)
            expect(self.sizes.nodes_of("bdd")).to(equal(OWED_NODES_A_BATCH))

    with context("after a check over a whole practice"):

        with it("should size nothing"):
            self.sizes.took(OwedPayment("batch", "bdd", checks=frozenset({"a-check"})), 100 * BATCH_SECONDS)
            expect(self.sizes.nodes_of("bdd")).to(equal(OWED_NODES_A_BATCH))
