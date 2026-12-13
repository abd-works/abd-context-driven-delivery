"""A process CDD keeps under a name: the process it started is the one it runs as, while that still runs, and a stop
never ends a process it did not start. The launcher is a stub that starts nothing; outside_job_start_heavy_spec.py
starts and stops a real one."""
import json
import os
from pathlib import Path

from expects import be_false, be_none, be_true, equal, expect, raise_error
from mamba import before, context, description, it

from harness.process.examples.outside_job_examples import SERVER_COMMAND, SERVER_ENVIRONMENT, SERVER_FOLDER, SERVER_NAME, STARTED_PID, LauncherStub
from harness.process.launcher import LaunchedProcess, PidFileUnreadable
from harness.process.process import RunningProcess
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with description("a process CDD keeps under a name") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        self.pid_file = self.folder / "server.pid"
        self.server = LaunchedProcess(SERVER_NAME, self.pid_file, LauncherStub())

    with it("should run as no process before it is started"):
        expect(self.server.running).to(be_none)

    with context("that was started"):
        with before.each:
            self.server.start(SERVER_COMMAND, SERVER_FOLDER, SERVER_ENVIRONMENT, self.folder / "server.log")

        with it("should run as the process the launcher started"):
            expect(self.server.running.pid).to(equal(STARTED_PID))

        with it("should run as that process for another object of the same name and pid file, as after a restart"):
            expect(LaunchedProcess(SERVER_NAME, self.pid_file, LauncherStub()).running.pid).to(equal(STARTED_PID))

    with context("that started a process whose id a later process now has"):
        with before.each:
            self.pid_file.write_text(json.dumps({"name": SERVER_NAME, "pid": os.getpid(), "started_at": "2001-01-01T00:00:00+00:00"}), encoding="utf-8")

        with it("should run as no process"):
            expect(self.server.running).to(be_none)

        with it("should leave the later process running when stopped"):
            self.server.stop(1)
            expect(RunningProcess(os.getpid()).alive).to(be_true)

        with it("should forget the process when stopped"):
            self.server.stop(1)
            expect(self.pid_file.exists()).to(be_false)

    with context("whose record holds something other than a process"):
        with before.each:
            self.pid_file.write_text("not json", encoding="utf-8")

        with it("should refuse with PidFileUnreadable naming the file"):
            expect(lambda: self.server.running).to(raise_error(PidFileUnreadable))
