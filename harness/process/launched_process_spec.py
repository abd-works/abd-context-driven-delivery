"""A process CDD keeps under a name: the process it started is the one it runs as, while that still runs, and a stop
never ends a process it did not start. The launcher is a stub that starts nothing; outside_job_start_heavy_spec.py
starts and stops a real one."""
import json
import os
import re
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from expects import be_false, be_none, be_true, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.process.examples.outside_job_examples import (CHAT_ENVIRONMENT, SERVER_COMMAND, SERVER_ENVIRONMENT, SERVER_FOLDER, SERVER_NAME,
                                                           STARTED_PID, LauncherStub)
from harness.process.launcher import LaunchedProcess, PidFileUnreadable
from harness.process.process import RunningProcess
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# A variable of the chat's environment the server's start leaves out of its own.
LEFT_OUT = "CDD_SPEC_LEFT_OUT_OF_THE_SERVER"
# A variable name that says it holds a token, a key, a secret or an id, such as CLAUDE_CODE_ACCOUNT_UUID.
_SECRET_NAME = re.compile(r"TOKEN|KEY|SECRET|PASSWORD|(?:^|_)U?U?ID(?:$|_)", re.IGNORECASE)


@contextmanager
def _as_the_chat() -> Iterator[None]:
    """This process's environment made a chat's while it runs: the chat's secrets, a variable the server's start leaves
    out, and none of the variables the server sets, so each is one the start sets on top of it."""
    with patch.dict(os.environ, {**CHAT_ENVIRONMENT, LEFT_OUT: "the chat's own"}):
        for name in SERVER_ENVIRONMENT:
            os.environ.pop(name, None)
        yield


def _starter_without_left_out() -> dict[str, str]:
    """This process's environment, as a chat's, without the variable the server's start leaves out."""
    return {name: value for name, value in os.environ.items() if name != LEFT_OUT}


def _secret_names_kept(pid_file: Path) -> list[str]:
    """The names of the variables pid_file keeps of its start's environment that say they hold a secret."""
    start = json.loads(pid_file.read_text(encoding="utf-8"))["start"]
    return [name for name in start["environment_changes"]["variables"] if _SECRET_NAME.search(name)]


with description("a process CDD keeps under a name") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.folder = Path(SPEC_FOLDERS.made())
        self.pid_file = self.folder / "server.pid"
        self.server = LaunchedProcess(SERVER_NAME, self.pid_file, LauncherStub())

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with it("should run as no process before it is started"):
        expect(self.server.running).to(be_none)

    with context("that was started"):
        with before.each:
            self.server.start(SERVER_COMMAND, SERVER_FOLDER, SERVER_ENVIRONMENT, self.folder / "server.log")

        with it("should run as the process the launcher started"):
            expect(self.server.running.pid).to(equal(STARTED_PID))

        with it("should run as that process for another object of the same name and pid file, as after a restart"):
            expect(LaunchedProcess(SERVER_NAME, self.pid_file, LauncherStub()).running.pid).to(equal(STARTED_PID))

    # Each cdd server's pid file kept the whole environment of the chat that started it, its messaging token and its
    # account and organisation ids among it, in plain text (card 05890ed7136a).
    with context("that was started by a chat, with the chat's environment and the variables the server needs"):
        with before.each:
            with _as_the_chat():
                self.server.start(SERVER_COMMAND, SERVER_FOLDER, {**_starter_without_left_out(), **SERVER_ENVIRONMENT}, self.folder / "server.log")

        with it("should keep in its pid file no variable whose name says token, key, secret or id"):
            expect(_secret_names_kept(self.pid_file)).to(equal([]))

        with it("should keep in its pid file none of the chat's secrets"):
            expect([value for value in CHAT_ENVIRONMENT.values() if value in self.pid_file.read_text(encoding="utf-8")]).to(equal([]))

        with it("should keep the variables it set on top of the chat's environment"):
            expect(self.server.started_with.environment_changes.variables).to(equal(SERVER_ENVIRONMENT))

        with context("that is started again as it was started"):
            with before.each:
                self.launcher = LauncherStub()
                again = LaunchedProcess(SERVER_NAME, self.pid_file, self.launcher)
                with _as_the_chat():
                    again.start_again(again.started_with)
                    self.expected = {**_starter_without_left_out(), **SERVER_ENVIRONMENT}
                self.environment = self.launcher.started[-1][2]

            with it("should run with the starter's environment and the variables it set"):
                expect(self.environment).to(equal(self.expected))

            with it("should run without the variables it left out"):
                expect(LEFT_OUT in self.environment).to(be_false)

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
