"""Test doubles for *McpDaemon*'s boundaries, shared by its unit spec and its heavy spec: the server's address, which
answers no ping or answers as a server with calls running, the lane's front door, which is not there, the server's
port, which names the process holding it, and the process the server's own start started."""
from __future__ import annotations

from pathlib import Path

from harness.mcp.mcp_address import McpAddress
from harness.process.launcher import LaunchedProcess


class SilentAddress(McpAddress):
    """The server's address with nothing answering on it: a ping finds no server, at once, without opening a socket."""

    def ping_answer(self, reply_seconds: float) -> dict | None:
        return None


class BusyAddress(McpAddress):
    """The server's address with a server answering on it, as no process (pid 0, which no stop ends), that says how
    many calls still run once it has waited for them, and records each time it was asked to wait."""

    def __init__(self, port: int, calls_left: int | None) -> None:
        super().__init__(port)
        self._calls_left = calls_left
        self.waits_asked: list[float] = []

    def ping_answer(self, reply_seconds: float) -> dict | None:
        return {"ok": True, "pid": 0, "source": "", "projects": []}

    def calls_left_after_waiting(self, wait_seconds: float) -> int | None:
        self.waits_asked.append(wait_seconds)
        return self._calls_left


class NoFrontDoor:
    """A lane's port where no front door answers, as on a machine whose cdd server is from before there was one."""

    def status(self) -> None:
        return None


class RecordingProcess:
    """A process that records that it was asked to stop."""

    def __init__(self) -> None:
        self.pid = 0
        self.stopped = False

    def stop(self, wait_seconds: float) -> None:
        self.stopped = True


class StartedProcess(LaunchedProcess):
    """The process the server's own start started, or none."""

    def __init__(self, named: RecordingProcess | None) -> None:
        super().__init__("the cdd server", Path("cdd-server.pid"))
        self.named = named

    @property
    def running(self) -> RecordingProcess | None:
        return self.named

    def stop(self, wait_seconds: float) -> None:
        if self.named is not None:
            self.named.stop(wait_seconds)


class PortStub:
    """The server's port, naming one holder and recording each time it was asked who holds it."""

    def __init__(self, port: int, holder: RecordingProcess | None) -> None:
        self.port = port
        self._holder = holder
        self.asked: list[int] = []

    def holder(self) -> RecordingProcess | None:
        self.asked.append(self.port)
        return self._holder
