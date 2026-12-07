import json
import os
import tempfile
from pathlib import Path

from expects import be_none, equal, expect, raise_error
from mamba import before, context, description, it

from harness.process.process import PidFile, PidFileUnreadable, RunningProcess

THIS_PROCESS = RunningProcess(os.getpid())


with description("a pid file naming the process CDD started under a name") as self:
    with before.each:
        self.pid_file = PidFile(Path(tempfile.mkdtemp()) / "server.pid", "cdd server")

    with it("should name no process before one is recorded"):
        expect(self.pid_file.process()).to(be_none)

    with context("with a running process recorded"):
        with before.each:
            self.pid_file.record(THIS_PROCESS)

        with it("should name that process"):
            expect(self.pid_file.process().pid).to(equal(THIS_PROCESS.pid))

        with it("should keep the name it was started under"):
            expect(json.loads(self.pid_file.path.read_text(encoding="utf-8"))["name"]).to(equal("cdd server"))

    with context("that names an id a later process now has"):
        with before.each:
            self.pid_file.path.write_text(json.dumps({"name": "cdd server", "pid": os.getpid(), "started_at": "2001-01-01T00:00:00+00:00"}), encoding="utf-8")

        with it("should name no process, so a stop ends nothing it did not start"):
            expect(self.pid_file.process()).to(be_none)

        with it("should forget the file when stopped, leaving the later process running"):
            self.pid_file.stop(1)
            expect(self.pid_file.path.exists() or not THIS_PROCESS.alive).to(equal(False))

    with context("that holds something other than a process"):
        with before.each:
            self.pid_file.path.write_text("not json", encoding="utf-8")

        with it("should refuse with PidFileUnreadable naming the file"):
            expect(lambda: self.pid_file.process()).to(raise_error(PidFileUnreadable))
