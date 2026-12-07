"""The server health report's part in the test cadence: reading it starts the overdue tier."""
import shutil
import tempfile
import threading
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.diagnostics.server_health import ServerHealth
from harness.release.test_run_examples import NOON, Clock, GitStub, RunnerStub
from harness.release.test_runs import TestCadence, TestRunRecord, TestTier


class SlowStartRunner(RunnerStub):
    """A runner whose start waits until the spec lets it go, as a start through the launcher can wait its 10 seconds."""

    def __init__(self, record):
        super().__init__(record)
        self.go = threading.Event()

    def start(self, run):
        self.go.wait(5)
        return super().start(run)


with description("the server health report's test runs") as self:
    with before.each:
        self.folder = Path(tempfile.mkdtemp(prefix="health-runs-"))
        self.record = TestRunRecord(self.folder, self.folder)
        self.runner = RunnerStub(self.record)
        self.cadence = TestCadence(self.record, self.runner, GitStub(), Clock(NOON))
        self.health = ServerHealth(self.folder, cadence=self.cadence)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("read"):
        with it("should start the overdue tier"):
            self.health.report()
            self.cadence.wait_for_start(5)
            expect(self.runner.started).to(contain(TestTier.E2E))

        with it("should list the run it started on the next read"):
            self.health.report()
            self.cadence.wait_for_start(5)
            expect([run.name for run in self.health.report().test_runs]).to(equal(["e2e"]))

    with context("whose start takes long"):
        with before.each:
            self.runner = SlowStartRunner(self.record)
            self.cadence = TestCadence(self.record, self.runner, GitStub(), Clock(NOON))
            self.health = ServerHealth(self.folder, cadence=self.cadence)

        with after.each:
            self.runner.go.set()
            self.cadence.wait_for_start(5)

        with it("should answer before the tier has started"):
            reading = threading.Thread(target=self.health.report, daemon=True)
            reading.start()
            reading.join(2)
            expect(reading.is_alive()).to(equal(False))
