"""Test doubles for *McpDaemon*'s boundaries, shared by its unit spec and its heavy spec: the server's address, which
answers no ping, and the server's port, which names the process holding it."""
from __future__ import annotations

from harness.mcp.mcp_address import McpAddress


class SilentAddress(McpAddress):
    """The server's address with nothing answering on it: a ping finds no server, at once, without opening a socket."""

    def ping_answer(self, reply_seconds: float) -> dict | None:
        return None


class RecordingProcess:
    """A process that records that it was asked to stop."""

    def __init__(self) -> None:
        self.pid = 0
        self.stopped = False

    def stop(self, wait_seconds: float) -> None:
        self.stopped = True


class PortStub:
    """The server's port, naming one holder and recording each time it was asked who holds it."""

    def __init__(self, port: int, holder: RecordingProcess | None) -> None:
        self.port = port
        self._holder = holder
        self.asked: list[int] = []

    def holder(self) -> RecordingProcess | None:
        self.asked.append(self.port)
        return self._holder
