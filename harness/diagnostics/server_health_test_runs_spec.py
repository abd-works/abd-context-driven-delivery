"""The server health report's test runs: reading it starts none, since the slow tiers run only when asked for."""
import shutil
import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.diagnostics.server_health import ServerHealth
from harness.release.test_run_examples import NOON, Clock, GitStub, RunnerStub
from harness.release.test_runs import TestCadence, TestRunRecord


with description("the server health report's test runs") as self:
    with before.each:
        self.folder = Path(tempfile.mkdtemp(prefix="health-runs-"))
        self.record = TestRunRecord(self.folder, self.folder)
        self.runner = RunnerStub(self.record)
        self.health = ServerHealth(self.folder, cadence=TestCadence(self.record, self.runner, GitStub(), Clock(NOON)))

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("read with no tier ever run"):
        with it("should start no test run"):
            self.health.report()
            expect(self.runner.started).to(equal([]))
