"""BDD development — the roots a fidelity proposes for the pieces a ticket works on."""
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from space.session.spec_support.session_roots_examples import RefundOrderSession


# (E) Guide Work Through Practices On Board
# (S) Person --> Choose Session And Practice Roots
with description("a fidelity's proposed roots"):
    # DDD decides its pieces from what the knowledge graph reads, and the first read a process makes imports every
    # practice's graph reading; one read here, so no example pays for that first import.
    with before.all:
        warmed = RefundOrderSession()
        warmed.output("ddd", "model").proposed_roots.holding(warmed.changed("domain/orders/refund/refund.py"))
        warmed.close()

    with context("for the files the ticket's branch changed"):
        # Each example changes files on the branch, so each has a session of its own.
        with before.each:
            self.refund = RefundOrderSession()
            self.proposed = lambda practice, fidelity: self.refund.output(practice, fidelity).proposed_roots
            self.changed = self.refund.changed

        with after.each:
            self.refund.close()

        with it("should propose the aggregate's folder for the DDD model"):
            holding = self.proposed("ddd", "model").holding(self.changed("domain/orders/refund/refund.py"))
            expect(holding).to(equal(["domain/orders/refund"]))

        with it("should propose the aggregate's folder for the DDD tactics, which write a folder per aggregate"):
            holding = self.proposed("ddd", "tactics").holding(self.changed("domain/orders/refund/refund.py"))
            expect(holding).to(equal(["domain/orders/refund"]))

        with it("should propose the package for Clean Engineering's code"):
            holding = self.proposed("clean_engineering", "code").holding(self.changed("src/orders/refund/refund_policy.py"))
            expect(holding).to(equal(["src/orders/refund"]))

        with it("should propose the sub-epic's folder for a story test in a story's own folder"):
            changed = self.changed("story_tests/manage-orders/refund-order/issue-refund/issue_refund_story.test.py", "story_tests/manage-orders/refund-order/refund-order.story.shared.py")
            expect(self.proposed("stories", "acceptance_tests").holding(changed)).to(equal(["story_tests/manage-orders/refund-order"]))

        with it("should propose the sub-epic's folder for its scenarios"):
            holding = self.proposed("stories", "scenarios").holding(self.changed("story_tests/manage-orders/refund-order/refund_order_story.test.md"))
            expect(holding).to(equal(["story_tests/manage-orders/refund-order"]))

        # An epic that holds its stories directly has no sub-epic folder, so the epic's folder is the piece.
        with it("should propose the epic's folder for a story test of a story directly under an epic"):
            changed = self.changed("story_tests/fulfil-order/pack-order/pack_order_story.test.py", "story_tests/fulfil-order/fulfil-order.story.shared.py")
            expect(self.proposed("stories", "acceptance_tests").holding(changed)).to(equal(["story_tests/fulfil-order"]))

        with it("should propose nothing for a file the fidelity does not write"):
            holding = self.proposed("stories", "scenarios").holding(self.changed("src/orders/refund/refund_policy.py"))
            expect(holding).to(equal([]))

        # An aggregate's folder is DDD's piece; Clean Engineering's code is the package that implements it.
        with it("should leave the aggregate's code to DDD for Clean Engineering's code"):
            holding = self.proposed("clean_engineering", "code").holding(self.changed("domain/orders/refund/refund.py", "src/orders/refund/refund_policy.py"))
            expect(holding).to(equal(["src/orders/refund"]))

        with it("should leave test code out of Clean Engineering's code"):
            holding = self.proposed("clean_engineering", "code").holding(self.changed("story_tests/manage-orders/refund-order/refund-order.story.shared.py"))
            expect(holding).to(equal([]))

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
            self.asked_refund = RefundOrderSession()
            self.session = self.asked_refund.session

        with after.all:
            self.asked_refund.close()

        with it("should answer the pieces the names name, in a project whose branch changed nothing"):
            scenarios = self.session.practice("stories").of_fidelity(self.session.practice("stories").fidelities.entries["scenarios"])
            expect(scenarios.propose_roots(["Refund"])).to(equal(["story_tests/manage-orders/refund-order"]))
