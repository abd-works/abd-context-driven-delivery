"""What a run of the rules runs of what they have not yet run (*RulesBatchNotYetRun*): a catch-up after a restart runs them a batch at a time,
since run in one refresh they held the graph's worker a minute on this repository, and a check arriving meanwhile
waited it out (card c62eddea46ce)."""

from expects import equal, expect
from mamba import before, context, description, it

from harness.graph.rules_not_run import BATCH_SECONDS, EVERY_RULE_NOT_YET_RUN, FEWEST_BATCH_NODES, MOST_BATCH_NODES, NODES_NOT_YET_RUN_A_BATCH, RULES_NOT_RUN_FACT, RULES_OF_READ_FILES_NOT_YET_RUN, BatchSizes, RulesBatchNotYetRun, RulesNotRun, RulesNotRunChange


class _Root:
    """A practice's root as RulesNotRun keeps what is not yet run on it: its data."""

    def __init__(self) -> None:
        self.data: dict = {}


def _root(checks: set[str], nodes: set[str]) -> _Root:
    root = _Root()
    RulesNotRun(root).add(checks, nodes)
    return root


# The checks over the whole practice each practice runs, by its key.
_WHOLE_CHECKS = {"stories": frozenset({"stories-check"}), "clean_engineering": frozenset({"a-check", "b-check"})}


with description("what a catch-up runs next of what the rules have not yet run"):

    with context("with a practice owing checks over the whole practice and nodes"):

        with before.each:
            self.practices = {"stories": _root(set(), set()), "clean_engineering": _root({"b-check", "a-check"}, {f"node-{index:05}" for index in range(NODES_NOT_YET_RUN_A_BATCH + 1)})}
            self.rules_batch = RulesBatchNotYetRun.from_rules_not_run(self.practices, _WHOLE_CHECKS)

        with it("should run one check over the whole practice of the first practice owing anything, before its nodes"):
            expect((self.rules_batch.practice, sorted(self.rules_batch.checks), len(self.rules_batch.nodes))).to(equal(("clean_engineering", ["a-check"], 0)))

        with it("should run nothing not yet run by any other practice"):
            expect(self.rules_batch.not_run_in("stories", RulesNotRun(self.practices["clean_engineering"]))).to(equal((frozenset(), frozenset())))

        with context("once its checks are run"):

            with it("should run a batch of its not yet run nodes"):
                RulesNotRun(self.practices["clean_engineering"]).run_for(set(), {"a-check", "b-check"})
                expect(len(RulesBatchNotYetRun.from_rules_not_run(self.practices, _WHOLE_CHECKS).nodes)).to(equal(NODES_NOT_YET_RUN_A_BATCH))

        with context("with its batches sized by the time they took"):

            with it("should run as many of its not yet run nodes as its next batch is sized to"):
                RulesNotRun(self.practices["clean_engineering"]).run_for(set(), {"a-check", "b-check"})
                sizes = BatchSizes()
                sizes.took(RulesBatchNotYetRun("batch", "clean_engineering", frozenset({f"n{index}" for index in range(40)})), BATCH_SECONDS / 2)
                expect(len(RulesBatchNotYetRun.from_rules_not_run(self.practices, _WHOLE_CHECKS, sizes).nodes)).to(equal(80))

    with context("with nothing not yet run"):

        with it("should run nothing"):
            expect(RulesBatchNotYetRun.from_rules_not_run({"stories": _root(set(), set())}, _WHOLE_CHECKS)).to(equal(None))

    # Card 8df196c59ccd: every rule of Stories not yet run by its name, node rules among them, took a batch each, 32 batches
    # that ran nothing at about 0.2 s each.
    with context("with a practice owing rules by name that check no whole practice"):

        with context("beside a check over the whole practice"):

            with it("should run them with that check, in one batch"):
                runs = RulesBatchNotYetRun.from_rules_not_run({"clean_engineering": _root({"a-check", "node-rule", "other-node-rule"}, set())}, _WHOLE_CHECKS)
                expect(sorted(runs.checks)).to(equal(["a-check", "node-rule", "other-node-rule"]))

        with context("beside not yet run nodes alone"):

            with it("should run them with the first batch of its nodes"):
                runs = RulesBatchNotYetRun.from_rules_not_run({"clean_engineering": _root({"node-rule"}, {"node-1", "node-2"})}, _WHOLE_CHECKS)
                expect((sorted(runs.checks), sorted(runs.nodes))).to(equal((["node-rule"], ["node-1", "node-2"])))


with description("what a run of the rules runs, as a build's order carries it to the worker"):

    with it("should be the same batch once read back"):
        runs = RulesBatchNotYetRun("batch", "bdd", frozenset({"n1", "n2"}), frozenset({"c"}))
        expect(RulesBatchNotYetRun.from_document(runs.document)).to(equal(runs))

    with it("should run what the files read have not yet run for a check after an edit"):
        expect(RulesBatchNotYetRun.from_document(RULES_OF_READ_FILES_NOT_YET_RUN.document).runs_read).to(equal(True))

    with it("should run every rule not yet run for an order that names none"):
        expect(RulesBatchNotYetRun.from_document(None)).to(equal(EVERY_RULE_NOT_YET_RUN))


def _batch(practice: str, nodes: int) -> RulesBatchNotYetRun:
    return RulesBatchNotYetRun("batch", practice, frozenset({f"node-{index:05}" for index in range(nodes)}))


with description("how many nodes the next batch of a practice's node rules takes"):

    with before.each:
        self.sizes = BatchSizes()

    with context("before any batch of the practice ran"):

        with it("should take the first batch's count"):
            expect(self.sizes.nodes_of("bdd")).to(equal(NODES_NOT_YET_RUN_A_BATCH))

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
            expect(self.sizes.nodes_of("bdd")).to(equal(NODES_NOT_YET_RUN_A_BATCH))

    with context("after a check over a whole practice"):

        with it("should size nothing"):
            self.sizes.took(RulesBatchNotYetRun("batch", "bdd", checks=frozenset({"a-check"})), 100 * BATCH_SECONDS)
            expect(self.sizes.nodes_of("bdd")).to(equal(NODES_NOT_YET_RUN_A_BATCH))


def _kept(checks: list[str], nodes: list[str]) -> dict:
    """What a root keeps of the rules it has not yet run (*RulesNotRun*)."""
    return _root(set(checks), set(nodes)).data[RULES_NOT_RUN_FACT]


# Card e4ac104994da: after a restart the rules not yet run name every node of the repository, and each check after an
# edit sent the whole list to the worker and back, about 15 MB each way, though it ran the rules of a few dozen nodes.
with description("what changed of what a practice's rules have not yet run, as a worker's answer and an edit's order carry it"):

    with before.each:
        self.before = _kept(["a-check", "b-check"], ["node-1", "node-2", "node-3"])

    with context("with the rules of some nodes and a check run since"):

        with before.each:
            self.change = RulesNotRunChange.between(self.before, _kept(["b-check"], ["node-3"]))

        with it("should name the nodes whose rules ran"):
            expect(sorted(self.change.ran_nodes)).to(equal(["node-1", "node-2"]))

        with it("should name the checks that ran"):
            expect(sorted(self.change.ran_checks)).to(equal(["a-check"]))

        with it("should add nothing"):
            expect((self.change.added_checks, self.change.added_nodes)).to(equal((frozenset(), frozenset())))

        with it("should give, taken on the list before, the list as it is now"):
            expect(self.change.applied_to(self.before)).to(equal(_kept(["b-check"], ["node-3"])))

        with it("should run only what it names on a list it was not found against, and keep the rest"):
            expect(self.change.applied_to(_kept(["a-check", "c-check"], ["node-1", "node-9"]))).to(equal(_kept(["c-check"], ["node-9"])))

        with it("should be the same change once read back"):
            expect(RulesNotRunChange.from_record(self.change.record).record).to(equal(self.change.record))

    with context("with nodes and a check added since"):

        with it("should add them in the sorted order the list keeps"):
            change = RulesNotRunChange.between(self.before, _kept(["a-check", "b-check", "c-check"], ["node-0", "node-1", "node-2", "node-3"]))
            expect(change.applied_to(self.before)).to(equal(_kept(["a-check", "b-check", "c-check"], ["node-0", "node-1", "node-2", "node-3"])))

    with context("with every rule run since"):

        with it("should leave nothing not yet run"):
            expect(RulesNotRunChange.between(self.before, None).applied_to(self.before)).to(equal(None))

    with context("with nothing changed since"):

        with it("should be no change"):
            expect(RulesNotRunChange.between(self.before, _kept(["a-check", "b-check"], ["node-1", "node-2", "node-3"]))).to(equal(None))
