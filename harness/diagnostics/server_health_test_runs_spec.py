"""The server health report's test runs: reading it starts none, since the slow tiers run only when asked for."""
import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.diagnostics.server_health import ServerHealth
from harness.release.test_run_examples import NOON, Clock, GitStub, RunnerStub
from harness.release.test_runs import TestCadence, TestRunRecord, TestTier
from space.session.spec_support.spec_folders import SPEC_FOLDERS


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
        self.folder = Path(SPEC_FOLDERS.made(prefix="health-runs-"))
        self.record = TestRunRecord(self.folder, self.folder)
        self.runner = RunnerStub(self.record)
        self.health = ServerHealth(self.folder, cadence=TestCadence(self.record, self.runner, GitStub(), Clock(NOON)))

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("read with no tier ever run"):
        with it("should start no test run"):
            self.health.report()
            expect(self.runner.started).to(equal([]))
