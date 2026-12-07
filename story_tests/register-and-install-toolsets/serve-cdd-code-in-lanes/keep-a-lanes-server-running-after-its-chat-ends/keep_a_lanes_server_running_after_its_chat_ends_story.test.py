from __future__ import annotations

import os
import tempfile
from pathlib import Path

from expects import contain, equal, expect, raise_error

from harness.process.examples.outside_job_examples import (
    LAUNCHER_REFUSAL,
    SERVER_COMMAND,
    SERVER_ENVIRONMENT,
    SERVER_FOLDER,
    STARTED_PID,
    InsideAChatJob,
    LauncherStub,
)
from harness.process.process import BackgroundStart, OutsideJobStartFailed, PidFile
from story_test import and_, given, scenario, story, then, when

# Epic: Register And Install Toolsets
# Sub-epic: Serve CDD Code In Lanes
# Map: ../../../../.context/story-map.md#e-serve-cdd-code-in-lanes
# Decision: ../../../../harness/mcp/.context/cdr/0003-two-lanes-main-stable-features-dev.md
# Requested 2026-11-16: a lane's server started from a chat whose Windows job refuses breakaway was started inside that
# job and died with the chat. Requested 2026-12-07: WMI, which started it outside the job, hung 60 seconds and failed
# when stuck; the CDD launcher, a per-user scheduled task Task Scheduler runs outside every job, starts it instead, and
# its pid file names the one process a stop may end.

# Story: Keep A Lane's Server Running After Its Chat Ends
# Actor: CDD Server (system)
with story("Keep A Lane's Server Running After Its Chat Ends"):
    with scenario("Start a lane's server through the CDD launcher from inside a chat's job"):
        with given("a chat's Windows job, InsideAChatJob, the CDD launcher, LauncherStub, and the lane's pid file"):
            self.launcher = LauncherStub()
            folder = Path(tempfile.mkdtemp())
            self.log_path = folder / "server.log"
            self.pid_file = PidFile(folder / "server.pid", "cdd server")
            self.log = self.log_path.open("a", encoding="utf-8")
            self.start = BackgroundStart(self.log, self.pid_file, self.launcher, InsideAChatJob())
        with when("the CDD Server starts the lane's server SERVER_COMMAND in the background from that chat"):
            # BackgroundStart.run -> CallerJob.holds_this_process -> OutsideJobLauncher.start(command, folder, env, log) <- STARTED_PID -> PidFile.record
            self.started = self.start.run(SERVER_COMMAND, SERVER_FOLDER, SERVER_ENVIRONMENT)
            self.log.close()
        with then("the launcher starts the server SERVER_COMMAND"):
            expect(self.launcher.started[0][0]).to(equal(SERVER_COMMAND))
        with and_("with its output appended to the lane's log"):
            expect(self.launcher.started[0][3]).to(equal(str(self.log_path.resolve())))
        with and_("in the server's folder SERVER_FOLDER"):
            expect(self.launcher.started[0][1]).to(equal(str(SERVER_FOLDER)))
        with and_("with the server's environment SERVER_ENVIRONMENT"):
            expect(self.launcher.started[0][2]).to(equal(SERVER_ENVIRONMENT))
        with and_("the start reports the id the launcher answers, STARTED_PID"):
            expect(self.started.pid).to(equal(STARTED_PID))
        with and_("the lane's pid file names that process"):
            expect(self.pid_file.process().pid).to(equal(STARTED_PID))
        with and_("the lane's log says the launcher started the server outside the chat's job"):
            expect(self.log_path.read_text(encoding="utf-8")).to(contain("inside a Windows job; the CDD launcher starts it outside every job"))
    with scenario("Start a server through the CDD launcher with no log, its output going nowhere"):
        with given("a chat's Windows job, and a start with no log"):
            self.launcher = LauncherStub()
            self.start = BackgroundStart(None, None, self.launcher, InsideAChatJob())
        with when("the CDD Server starts SERVER_COMMAND in the background from that chat"):
            self.start.run(SERVER_COMMAND, SERVER_FOLDER, SERVER_ENVIRONMENT)
        with then("the launcher appends the server's output to the null device"):
            expect(self.launcher.started[0][3]).to(equal(os.devnull))
    with scenario("The CDD launcher cannot start the server"):
        with given("a chat's Windows job, and a launcher that Task Scheduler does not run"):
            folder = Path(tempfile.mkdtemp())
            self.pid_file = PidFile(folder / "server.pid", "cdd server")
            self.start = BackgroundStart(None, self.pid_file, LauncherStub(refusing=True), InsideAChatJob())
        with when("the CDD Server starts SERVER_COMMAND in the background from that chat"):
            self.starting = lambda: self.start.run(SERVER_COMMAND, SERVER_FOLDER, SERVER_ENVIRONMENT)
        with then("the start fails with OutsideJobStartFailed, saying what failed and how to fix it"):
            expect(self.starting).to(raise_error(OutsideJobStartFailed, contain(LAUNCHER_REFUSAL)))
        with and_("the lane's pid file names no process"):
            expect(self.pid_file.process()).to(equal(None))
