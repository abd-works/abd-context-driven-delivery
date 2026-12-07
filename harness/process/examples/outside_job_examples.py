"""The examples the Keep A Lane's Server Running After Its Chat Ends story shares: a background start from inside a chat's
Windows job, the CDD launcher as a stub that starts nothing, and a lane's pid file.

Scenarios: story_tests/register-and-install-toolsets/serve-cdd-code-in-lanes/keep-a-lanes-server-running-after-its-chat-ends/
"""
from __future__ import annotations

import os
from pathlib import Path

from harness.process.process import CallerJob, OutsideJobLauncher, OutsideJobStartFailed, RunningProcess

# Seed: the cdd server a lane starts, the folder it runs in, and the environment it needs.
SERVER_COMMAND = ["pythonw.exe", "-m", "harness.mcp", "--port", "47801"]
SERVER_FOLDER = Path("C:/Users/dev/.cdd/dev/runtime")
SERVER_ENVIRONMENT = {"CDD_HOME": "C:/Users/dev/.cdd/dev", "PYTHONIOENCODING": "utf-8"}
# Seed: the process the launcher answers it started: this test's own process, so it runs and has a start time.
STARTED_PID = os.getpid()
# Seed: why the launcher could not start a server.
LAUNCHER_REFUSAL = "Task Scheduler did not run the launcher in 10 seconds; delete the task so the next start makes it again"


class InsideAChatJob(CallerJob):
    """A starter inside a chat's Windows job."""

    @property
    def holds_this_process(self) -> bool:
        return True


class OutsideAnyJob(CallerJob):
    """A starter no Windows job holds, such as a script run from a plain terminal."""

    @property
    def holds_this_process(self) -> bool:
        return False


class LauncherStub(OutsideJobLauncher):
    """A stub of the CDD launcher: it starts nothing, keeps what it was asked, and answers STARTED_PID, or refuses with
    LAUNCHER_REFUSAL when made refusing."""

    def __init__(self, refusing: bool = False) -> None:
        super().__init__(Path("C:/Users/dev/AppData/Local/cdd/launcher"), "CDD Launcher stub", "pythonw.exe")
        self.started: list[tuple[list[str], str, dict[str, str], str]] = []
        self._refusing = refusing

    def start(self, command: list[str], cwd: str | Path, env: dict[str, str], log_path: str) -> RunningProcess:
        self.started.append((command, str(cwd), env, log_path))
        if self._refusing:
            raise OutsideJobStartFailed(command, LAUNCHER_REFUSAL)
        return RunningProcess(STARTED_PID)
