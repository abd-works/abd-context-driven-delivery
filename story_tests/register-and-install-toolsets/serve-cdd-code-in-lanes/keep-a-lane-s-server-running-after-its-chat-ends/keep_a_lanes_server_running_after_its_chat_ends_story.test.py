from __future__ import annotations

from pathlib import Path

from expects import be_none, contain, equal, expect, raise_error

from harness.process.examples.outside_job_examples import (
    LAUNCHER_REFUSAL,
    SERVER_COMMAND,
    SERVER_ENVIRONMENT,
    SERVER_FOLDER,
    SERVER_NAME,
    STARTED_PID,
    LauncherStub,
)
from harness.process.launcher import LaunchedProcess, OutsideJobStartFailed
from story_test import and_, given, scenario, story, then, when
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Epic: Register And Install Toolsets
# Sub-epic: Serve CDD Code In Lanes
# Map: ../../../../.context/story-map.md#e-serve-cdd-code-in-lanes
# Decision: ../../../../harness/mcp/.context/cdr/0003-two-lanes-main-stable-features-dev.md
# Requested 2026-11-16: a lane's server started from a chat whose Windows job refuses breakaway was started inside that
# job and died with the chat. Requested 2026-12-07: WMI, which started it outside the job, hung 60 seconds and failed
# when stuck; the CDD launcher, a per-user scheduled task Task Scheduler runs outside every job, starts it instead, and
# the lane's server keeps the process it started, so a stop ends that one and no other.

# Story: Keep A Lane's Server Running After Its Chat Ends
# Actor: CDD Server (system)
with story("Keep A Lane's Server Running After Its Chat Ends"):
    with scenario("Start a lane's server through the CDD launcher"):
        with given("the CDD launcher, LauncherStub, and the lane's cdd server, not yet started"):
            self.launcher = LauncherStub()
            folder = Path(SPEC_FOLDERS.made())
            self.log_path = folder / "server.log"
            self.server = LaunchedProcess(SERVER_NAME, folder / "server.pid", self.launcher)
        with when("the CDD Server starts the lane's server SERVER_COMMAND"):
            # LaunchedProcess.start -> OutsideJobLauncher.start(command, folder, environment, log) <- STARTED_PID -> pid file
            self.started = self.server.start(SERVER_COMMAND, SERVER_FOLDER, SERVER_ENVIRONMENT, self.log_path)
        with then("the launcher starts the server SERVER_COMMAND"):
            expect(self.launcher.started[0][0]).to(equal(SERVER_COMMAND))
        with and_("in the server's folder SERVER_FOLDER"):
            expect(self.launcher.started[0][1]).to(equal(SERVER_FOLDER))
        with and_("with the server's environment SERVER_ENVIRONMENT"):
            expect(self.launcher.started[0][2]).to(equal(SERVER_ENVIRONMENT))
        with and_("with its output appended to the lane's log"):
            expect(self.launcher.started[0][3]).to(equal(self.log_path))
        with and_("the start reports the id the launcher answers, STARTED_PID"):
            expect(self.started.pid).to(equal(STARTED_PID))
        with and_("the lane's server is running as that process"):
            expect(self.server.running.pid).to(equal(STARTED_PID))
    with scenario("The CDD launcher cannot start the server"):
        with given("a launcher that Task Scheduler does not run, and the lane's cdd server, not yet started"):
            folder = Path(SPEC_FOLDERS.made())
            self.server = LaunchedProcess(SERVER_NAME, folder / "server.pid", LauncherStub(refusing=True))
            self.log_path = folder / "server.log"
        with when("the CDD Server starts the lane's server SERVER_COMMAND"):
            self.starting = lambda: self.server.start(SERVER_COMMAND, SERVER_FOLDER, SERVER_ENVIRONMENT, self.log_path)
        with then("the start fails with OutsideJobStartFailed, saying what failed and how to fix it"):
            expect(self.starting).to(raise_error(OutsideJobStartFailed, contain(LAUNCHER_REFUSAL)))
        with and_("the lane's server is running as no process"):
            expect(self.server.running).to(be_none)
