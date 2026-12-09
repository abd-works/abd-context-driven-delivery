"""Specs for a page's waiting read of the guidance selection, the long poll that waits for the selection's version to
rise: its wait holds no interpreter, so the cdd server's slow-call watch counts it as waiting (#142)."""

import threading
import time
from types import SimpleNamespace

from expects import be_above, be_below, equal, expect
from mamba import before, context, description, it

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

    with context("that asks past a version the session never reached, as a chat bar drawn from another session does"):
        with before.each:
            self.selection._session.record.fields.guidance.version = 5
            began = time.perf_counter()
            self.selection.wait_past(9)
            self.seconds_taken = time.perf_counter() - began

        with it("should return at once"):
            expect(self.seconds_taken).to(be_below(WAIT_SECONDS))
