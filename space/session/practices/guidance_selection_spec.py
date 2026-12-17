"""Specs for a page's waiting read of the guidance selection, the long poll that waits for the selection's version to
rise: its wait holds no interpreter, so the cdd server's watch counts it as waiting (#142)."""

import threading
import time
from types import SimpleNamespace

from expects import be_above, be_below, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from harness.agent_tools.thread_waits import THREAD_WAITS
from space.session.practices.guidance_selection import GuidanceSelection

# Long enough to measure; short enough to keep each example inside the unit tier's budget.
WAIT_SECONDS = 0.01


class _Record:
    """A session's record holding only the guidance selection's version, as session.json holds it."""

    def __init__(self) -> None:
        self.fields = SimpleNamespace(guidance=SimpleNamespace(version=0))

    @property
    def fields_on_disk(self):
        return self.fields

    def update(self, change, said: str) -> None:
        change(self.fields)

    def read_again(self) -> None:
        pass


def _changed_after(selection: GuidanceSelection, seconds: float) -> threading.Thread:
    """Another call that changes the selection after seconds, waking the waiting read."""

    def change():
        time.sleep(seconds)
        selection.changed()

    changer = threading.Thread(target=change)
    changer.start()
    return changer


with description("a waiting read of the guidance selection") as self:
    with before.each:
        self.selection = GuidanceSelection(SimpleNamespace(record=_Record()))

    with context("that waits for another call to change the selection"):
        with before.each:
            thread = threading.get_ident()
            began = time.perf_counter()
            waited_before = THREAD_WAITS.seconds_waited(thread)
            changer = _changed_after(self.selection, WAIT_SECONDS)
            self.selection.wait_past(0)
            self.seconds_waited = THREAD_WAITS.seconds_waited(thread) - waited_before
            self.seconds_taken = time.perf_counter() - began
            changer.join()

        with it("should return with the version raised"):
            expect(self.selection.version).to(equal(1))

        with it("should count its wait for the change as waiting"):
            expect(self.seconds_waited).to(be_above(WAIT_SECONDS * 0.9))

        with it("should hold its thread running Python for almost none of the read"):
            expect(self.seconds_taken - self.seconds_waited).to(be_below(WAIT_SECONDS))


# The answer the selection is read in: what it counts is held for it.
ANSWER = 1


class _LiveGraphRules:
    """A session's choice of rules, every rule counted, beside a live graph holding one violation of rule on the nodes
    of practice. Each violation it hands over is new and has no hash, as a *HeldViolation* need not; it counts how often
    the live graph is asked."""

    def __init__(self, practice: str, rule: str) -> None:
        self._practice = practice
        self._rule = rule
        self.asks = 0

    def collection_on(self, key: str) -> bool:
        return False

    def rule_off(self, key: str) -> bool:
        return False

    def violations_of(self, practice: str, slugs: list[str]) -> list[SimpleNamespace]:
        self.asks += 1
        return [SimpleNamespace(rule=self._rule, node_id="Ticket.settings_of", practice=practice)] if practice == self._practice and self._rule in slugs else []


def _selection_choosing(practice, stages: list[str], chosen: _LiveGraphRules) -> GuidanceSelection:
    """The guidance selection of a session working on practice alone in stages, its rules chosen by chosen."""
    practice.session = SimpleNamespace(rules_chosen=chosen)
    record = _Record()
    record.fields.guidance.stages = stages
    output = SimpleNamespace(name=practice.key, enabled=True, guidance=practice)
    return GuidanceSelection(SimpleNamespace(record=record, answer=ANSWER, rules_chosen=chosen, own_practices={practice.key: output}, session_graph=SimpleNamespace(checkout_graph=None)))


# Count Violations, 'A violation of a rule two chosen fidelities carry counts once on its practice'.
with description("the violations a guidance selection counts on each practice") as self:
    with before.all:
        # Read once: its markdown holds every rule of the practice.
        self.clean_engineering = CleanEngineering()

    with context("with Clean Engineering's model and code chosen, and one violation of a rule both carry"):
        with before.each:
            self.chosen = _LiveGraphRules("clean_engineering", "refuse-unreadable-input")
            self.selection = _selection_choosing(self.clean_engineering, ["specification", "implementation"], self.chosen)
            self.practice = next(practice for practice in self.selection.practices if practice.key == "clean_engineering")

        with it("should count it on each of the two fidelities' rules"):
            counts = {collection.key: collection.violation_count for collection in self.selection.rules}
            expect((counts["clean_engineering/model"], counts["clean_engineering/code"])).to(equal((1, 1)))

        with it("should count it once on the practice's chip"):
            expect(self.practice.violation_count).to(equal(1))

        with it("should count it once among every practice's violations, as the Knowledge Graph adds them up"):
            expect([violation.rule for violation in self.selection.violations_counted]).to(equal(["refuse-unreadable-input"]))

        with it("should ask the live graph once for the practice in an answer, however many counts read it"):
            self.chosen.asks = 0
            [self.practice.violation_count, self.selection.violations_counted, self.selection.violations_counted_on("clean_engineering")]
            expect(self.chosen.asks).to(equal(1))

        with it("should count no violation on a practice whose rules the selection does not show"):
            expect(self.selection.violations_counted_on("stories")).to(equal([]))

