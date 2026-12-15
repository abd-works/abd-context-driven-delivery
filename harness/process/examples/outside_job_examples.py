"""The examples the Keep A Lane's Server Running After Its Chat Ends story shares: the CDD launcher as a stub that starts
nothing, and the cdd server a lane starts through it.

Scenarios: story_tests/register-and-install-toolsets/serve-cdd-code-in-lanes/keep-a-lane-s-server-running-after-its-chat-ends/
"""
from __future__ import annotations

import os
from pathlib import Path

from harness.process.launcher import OutsideJobLauncher, OutsideJobStartFailed
from harness.process.process import RunningProcess

# Seed: the cdd server a lane starts, the folder it runs in, and the environment it needs.
SERVER_NAME = "cdd server"
SERVER_COMMAND = ["pythonw.exe", "-m", "harness.mcp", "--port", "47801"]
SERVER_FOLDER = Path("C:/Users/dev/.cdd/dev/runtime")
SERVER_ENVIRONMENT = {"CDD_HOME": "C:/Users/dev/.cdd/dev", "PYTHONIOENCODING": "utf-8"}
# Seed: what the environment of the chat that starts the server holds besides, which no pid file may keep: its messaging
# token, a key, and the ids of its session, account and organisation.
CHAT_ENVIRONMENT = {
    "CLAUDE_CODE_MESSAGING_TOKEN": "messaging-token-of-the-chat",
    "ANTHROPIC_API_KEY": "key-of-the-chat",
    "CLAUDE_CODE_SESSION_ID": "session-id-of-the-chat",
    "CLAUDE_CODE_ACCOUNT_UUID": "account-id-of-the-chat",
    "CLAUDE_CODE_ORGANIZATION_UUID": "organisation-id-of-the-chat",
}
# Seed: the process the launcher answers it started: this test's own process, so it runs and has a start time.
STARTED_PID = os.getpid()
# Seed: why the launcher could not start a server.
LAUNCHER_REFUSAL = "Task Scheduler did not run the launcher in 10 seconds; delete the task so the next start makes it again"


class LauncherStub(OutsideJobLauncher):
    """A stub of the CDD launcher: it starts nothing, keeps what it was asked, and answers STARTED_PID, or refuses with
    LAUNCHER_REFUSAL when made refusing."""

    def __init__(self, refusing: bool = False) -> None:
        super().__init__(Path("C:/Users/dev/AppData/Local/cdd/launcher"), "CDD Launcher stub", "pythonw.exe")
        self.started: list[tuple[list[str], Path, dict[str, str], Path]] = []
        self._refusing = refusing

    def start(self, command: list[str], folder: Path, environment: dict[str, str], log_path: Path) -> RunningProcess:
        self.started.append((command, folder, environment, log_path))
        if self._refusing:
            raise OutsideJobStartFailed(command, LAUNCHER_REFUSAL)
        return RunningProcess(STARTED_PID)
