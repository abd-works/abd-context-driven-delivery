"""BDD development — the roots a fidelity proposes for the pieces a ticket works on."""
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import contain, equal, expect
from mamba import before, context, description, it

from space.session.spec_support.session_roots_examples import RefundOrderSession


# (E) Guide Work Through Practices On Board
# (S) Person --> Choose Session And Practice Roots
with description("a fidelity's proposed roots"):
    with context("for the files the ticket's branch changed"):
        # Each example only asks, so one session answers them all here: a proposal for files not yet read refreshes the
        # session's graph with them, and no example pays for that read.
        with before.all:
            refund = RefundOrderSession()
            proposed = lambda practice, fidelity, *paths: refund.output(practice, fidelity).proposed_roots.holding(refund.changed(*paths))
            self.ddd_model = proposed("ddd", "model", "domain/orders/refund/refund.py")
            self.ddd_tactics = proposed("ddd", "tactics", "domain/orders/refund/refund.py")
            self.package = proposed("clean_engineering", "code", "src/orders/refund/refund_policy.py")
            self.story_test_in_sub_epic = proposed("stories", "acceptance_tests", "story_tests/manage-orders/refund-order/issue-refund/issue_refund_story.test.py", "story_tests/manage-orders/refund-order/refund-order.story.shared.py")
            self.scenarios = proposed("stories", "scenarios", "story_tests/manage-orders/refund-order/refund_order_story.test.md")
            self.story_test_in_epic = proposed("stories", "acceptance_tests", "story_tests/fulfil-order/pack-order/pack_order_story.test.py", "story_tests/fulfil-order/fulfil-order.story.shared.py")
            self.scenarios_of_code = proposed("stories", "scenarios", "src/orders/refund/refund_policy.py")
            self.code_beside_aggregate = proposed("clean_engineering", "code", "domain/orders/refund/refund.py", "src/orders/refund/refund_policy.py")
            self.code_of_test = proposed("clean_engineering", "code", "story_tests/manage-orders/refund-order/refund-order.story.shared.py")
            refund.close()

        with it("should propose the aggregate's folder for the DDD model"):
            expect(self.ddd_model).to(equal(["domain/orders/refund"]))

        with it("should propose the aggregate's folder for the DDD tactics, which write a folder per aggregate"):
            expect(self.ddd_tactics).to(equal(["domain/orders/refund"]))

        with it("should propose the package for Clean Engineering's code"):
            expect(self.package).to(equal(["src/orders/refund"]))

        with it("should propose the sub-epic's folder for a story test in a story's own folder"):
            expect(self.story_test_in_sub_epic).to(equal(["story_tests/manage-orders/refund-order"]))

        with it("should propose the sub-epic's folder for its scenarios"):
            expect(self.scenarios).to(equal(["story_tests/manage-orders/refund-order"]))

        # An epic that holds its stories directly has no sub-epic folder, so the epic's folder is the piece.
        with it("should propose the epic's folder for a story test of a story directly under an epic"):
            expect(self.story_test_in_epic).to(equal(["story_tests/fulfil-order"]))

        with it("should propose nothing for a file the fidelity does not write"):
            expect(self.scenarios_of_code).to(equal([]))

        # An aggregate's folder is DDD's piece; Clean Engineering's code is the package that implements it.
        with it("should leave the aggregate's code to DDD for Clean Engineering's code"):
            expect(self.code_beside_aggregate).to(equal(["src/orders/refund"]))

        with it("should leave test code out of Clean Engineering's code"):
            expect(self.code_of_test).to(equal([]))

    with context("for the names the ticket gives"):
        # The examples only ask, so one session serves them all.
        with before.all:
            refund = RefundOrderSession()
            proposed = lambda practice, fidelity: refund.output(practice, fidelity).proposed_roots
            self.aggregate_named = proposed("ddd", "model").named(["Refund"])
            self.sub_epic_named = proposed("stories", "scenarios").named(["refund"])
            self.package_named = proposed("clean_engineering", "code").named(["refund"])
            self.none_named = proposed("ddd", "model").named([])
            refund.close()

        with it("should propose the folder of the aggregate named, and not its neighbour's, for the DDD model"):
            expect(self.aggregate_named).to(equal(["domain/orders/refund"]))

        with it("should propose the sub-epic named, and not its sibling, for the scenarios"):
            expect(self.sub_epic_named).to(equal(["story_tests/manage-orders/refund-order"]))

        with it("should propose the package named for Clean Engineering's code"):
            expect(self.package_named).to(contain("src/orders/refund"))

        with it("should propose nothing for no names"):
            expect(self.none_named).to(equal([]))

    with context("that an agent asks a fidelity for the roots it proposes"):
        with before.all:
            asked_refund = RefundOrderSession()
            stories = asked_refund.session.practice("stories")
            self.proposed_for_refund = stories.of_fidelity(stories.fidelities.entries["scenarios"]).propose_roots(["Refund"])
            asked_refund.close()

        with it("should answer the pieces the names name, in a project whose branch changed nothing"):
            expect(self.proposed_for_refund).to(equal(["story_tests/manage-orders/refund-order"]))
