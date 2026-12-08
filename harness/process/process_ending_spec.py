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
