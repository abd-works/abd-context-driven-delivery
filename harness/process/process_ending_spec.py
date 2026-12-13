"""A process that ends itself at once, as a cdd server the front door swapped away from does: the steps registered to
run before it ends, such as writing a graph's unsaved changes, run first, within a time limit, then it ends."""
import threading

from expects import equal, expect
from mamba import before, context, description, it

from harness.process.process_ending import ProcessEnding


with description("a process ending itself") as self:
    with before.each:
        self.ran: list[str] = []
        self.exit_codes: list[int] = []
        self.ending = ProcessEnding(self.exit_codes.append)

    with context("with a step registered to run before it ends"):
        with before.each:
            self.ending.before_ending(lambda: self.ran.append("saved the graph"))
            self.ending.end(limit_seconds=1)

        with it("should run the step"):
            expect(self.ran).to(equal(["saved the graph"]))

        with it("should then end with code 0"):
            expect(self.exit_codes).to(equal([0]))

    with context("with a step that does not finish within the time limit"):
        with before.each:
            self.release = threading.Event()
            self.ending.before_ending(self.release.wait)
            self.ending.end(limit_seconds=0.01)
            self.release.set()

        with it("should end anyway"):
            expect(self.exit_codes).to(equal([0]))


# A swap stops the server it swapped away from from outside, which may end its process at once with no step run before
# it ends: a graph's catch-up there was thrown away at every restart (card 4f01d4c31b2c).
with description("a process told it is about to be stopped") as self:
    with before.each:
        self.ran: list[str] = []
        self.exit_codes: list[int] = []
        self.ending = ProcessEnding(self.exit_codes.append)

    with context("with steps registered to run when it is stopped"):
        with before.each:
            self.ending.when_stopping(lambda: self.ran.append("halted the catch-up"))
            self.ending.when_stopping(lambda: self.ran.append("saved the graph"))
            self.ending.before_ending(lambda: self.ran.append("ended"))
            self.ending.stopping(limit_seconds=1)

        with it("should run them in the order they were registered"):
            expect(self.ran).to(equal(["halted the catch-up", "saved the graph"]))

        with it("should not end the process"):
            expect(self.exit_codes).to(equal([]))

    with context("with a step that does not finish within the time limit"):
        with before.each:
            self.release = threading.Event()
            self.ending.when_stopping(self.release.wait)
            self.ending.when_stopping(lambda: self.ran.append("saved the graph"))
            self.ending.stopping(limit_seconds=0.01)
            self.stopped_waiting = list(self.ran)
            self.release.set()

        with it("should stop waiting for it"):
            expect(self.stopped_waiting).to(equal([]))

    # Card 5c2ff9398558: a server asked to stop that is never stopped, as when the swap fails after it, goes on serving,
    # and a catch-up its stop halted stayed halted for as long as it ran.
    with context("whose stop is then called off"):
        with before.each:
            self.ending.when_stopping(lambda: self.ran.append("halted the catch-up"))
            self.ending.when_stop_called_off(lambda: self.ran.append("resumed the catch-up"))
            self.ending.stopping(limit_seconds=1)
            self.ending.stop_called_off()

        with it("should run the steps registered for a stop called off, after the stop's"):
            expect(self.ran).to(equal(["halted the catch-up", "resumed the catch-up"]))

        with it("should not end the process"):
            expect(self.exit_codes).to(equal([]))
