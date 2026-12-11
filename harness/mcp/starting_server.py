"""A cdd server just started behind a lane's front door, watched until it answers its first ping on its private port."""
from __future__ import annotations

import time
from typing import Callable

from harness.mcp.front_door import BackServer, Heartbeat
from harness.mcp.mcp_address import McpAddress
from harness.process.process import RunningProcess

# How long one ping of the new server's private port waits for its reply.
_PING_REPLY_SECONDS = 2.0


class StartingServer:
    """A cdd server just started behind a lane's front door, on the private port its heartbeat names, until it answers a
    ping there. It is waited for while its process runs: up to ``first_seconds`` for its heartbeat and its first answer,
    and past that for as long as its heartbeat stays fresh, up to ``most_seconds``. A server that beats is alive and
    still loading, as one starting on a busy machine is (card d5ca25161b35), and giving up on it stops a server that
    was about to answer. ``not_answering`` says which server it was, on which private port, and what it did meanwhile,
    so a restart that fails reports that server, not the lane's address."""

    def __init__(self, process: RunningProcess, heartbeat: Heartbeat, lane_port: int, first_seconds: float, most_seconds: float,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self._process = process
        self.heartbeat = heartbeat
        self._lane_port = lane_port
        self._first_seconds = first_seconds
        self._most_seconds = most_seconds
        self._clock = clock
        self._began = clock()

    def __str__(self) -> str:
        return f"the cdd server started behind the front door on port {self._lane_port} as pid {self.pid}"

    @property
    def pid(self) -> int:
        """The server's own process, as its heartbeat names it, else the process started: that may only be a launcher of
        the server, such as a virtual environment's pythonw.exe."""
        return int(self.heartbeat.read().get("pid") or self._process.pid)

    @property
    def waited(self) -> float:
        """Seconds since the server was started."""
        return self._clock() - self._began

    @property
    def is_waited_for(self) -> bool:
        """Whether the server is still given time to answer: its process runs, and the first wait has not passed, or its
        heartbeat is fresh and the most it is waited for has not passed."""
        if not self._process.alive:
            return False
        if self.waited < self._first_seconds:
            return True
        return self.waited < self._most_seconds and self.heartbeat.is_fresh

    def answering(self) -> BackServer | None:
        """The server, once it answers a ping on the private port its heartbeat names; none before."""
        beat = self.heartbeat.read()
        port = int(beat.get("port") or 0)
        if not port or not self._pinged(port):
            return None
        return BackServer(port, int(beat["pid"]), self.heartbeat.path)

    def _pinged(self, port: int) -> bool:
        return McpAddress(port).ping_answer(_PING_REPLY_SECONDS) is not None

    @property
    def not_answering(self) -> str:
        """What the server did instead of answering, as the end of a sentence about it: whether it wrote its heartbeat,
        on which private port it was asked, and whether it ended, still beat, or stopped beating."""
        port = self.heartbeat.read().get("port")
        waited = f"{self.waited:.0f} seconds after it was started"
        if not port:
            return f"ended before it wrote its heartbeat, {waited}" if not self._process.alive else f"never wrote its heartbeat, {waited}"
        if not self._process.alive:
            return f"ended before it answered a ping on its private port {port}, {waited}"
        if self.heartbeat.is_fresh:
            return (f"did not answer a ping on its private port {port}, {waited}, though its heartbeat was fresh: it runs, but "
                    "is too busy or hung to answer")
        return f"did not answer a ping on its private port {port}, {waited}, and its heartbeat stopped {self.heartbeat.age:.0f} seconds ago"
