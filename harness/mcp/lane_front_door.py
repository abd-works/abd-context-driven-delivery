"""A lane's front door as the rest of CDD reaches it: its control side, over HTTP on the lane's port.

Kept to the standard library, as *McpAddress* is, so the connect script asks how the front door stands without loading
the framework."""
from __future__ import annotations

import http.client
import json
from dataclasses import dataclass
from urllib.parse import quote

from harness.mcp.front_door import HELD_PATH, HOST, STATUS_PATH, SWAP_PATH, BackServer
from harness.mcp.mcp_address import McpAddress

# How long the front door has to answer a question about itself: it answers on a thread of its own, never behind a
# busy server.
_ANSWER_SECONDS = 5.0
# How long a swap may take: the front door opens every chat's session on the new server first.
_SWAP_SECONDS = 120.0


class FrontDoorRefused(Exception):
    """The front door refused what it was asked, such as a swap to a server that does not answer."""

    def __init__(self, port: int, asked: str, reply: str) -> None:
        super().__init__(f"the front door on port {port} refused to {asked}: {reply[:500]}")
        self.port = port


@dataclass(frozen=True)
class FrontDoorStatus:
    """How a lane's front door stands, as it says: its process and version, the server it forwards to, that server's
    checkout and commit, how old its heartbeat is, and how many sessions the door holds."""

    pid: int
    version: str
    back: BackServer | None
    source: str
    commit: str
    heartbeat_age: float | None
    sessions: int

    @property
    def has_live_server(self) -> bool:
        """Whether a server is behind the door and not dead (*BackServer.is_dead*): a busy server keeps its heartbeat
        and is never taken for dead."""
        return self.back is not None and not self.back.is_dead


class LaneFrontDoor:
    """The front door on a lane's port: asked how it stands (``status``), told to forward to a new server (``swap``),
    and asked to hold, or give back, a value for a chat (``hold``, ``held``)."""

    def __init__(self, address: McpAddress) -> None:
        self.address = address

    def status(self) -> FrontDoorStatus | None:
        """How the front door stands; none when nothing answers on the lane's port, or what answers is no front door,
        such as a cdd server from before there was one."""
        try:
            status, text = self._asked("GET", STATUS_PATH, None, _ANSWER_SECONDS)
            answer = json.loads(text)
        except (OSError, http.client.HTTPException, ValueError):
            return None
        if status != 200 or not isinstance(answer, dict) or "version" not in answer:
            return None
        return self._status_from(answer)

    def swap(self, back: BackServer) -> BackServer | None:
        """Have the front door forward to back from now on; answers the server it forwarded to before, if any. Raises
        *FrontDoorRefused* when back does not answer it, leaving the door on the server it had."""
        status, text = self._asked("POST", SWAP_PATH, json.dumps(back.as_data).encode("utf-8"), _SWAP_SECONDS)
        if status != 200:
            raise FrontDoorRefused(self.address.port, f"swap to {back}", text)
        previous = json.loads(text).get("previous")
        return BackServer.from_data(previous) if previous else None

    def hold(self, key: str, value: str) -> None:
        status, text = self._asked("POST", HELD_PATH, json.dumps({"key": key, "value": value}).encode("utf-8"), _ANSWER_SECONDS)
        if status != 200:
            raise FrontDoorRefused(self.address.port, f"hold {key}", text)

    def held(self, key: str) -> str | None:
        status, text = self._asked("GET", f"{HELD_PATH}?key={quote(key)}", None, _ANSWER_SECONDS)
        if status != 200:
            raise FrontDoorRefused(self.address.port, f"give back {key}", text)
        return json.loads(text).get("value")

    def _asked(self, method: str, path: str, body: bytes | None, seconds: float) -> tuple[int, str]:
        connection = http.client.HTTPConnection(HOST, self.address.port, timeout=seconds)
        try:
            connection.request(method, path, body=body, headers={"Content-Type": "application/json"} if body else {})
            reply = connection.getresponse()
            return reply.status, reply.read().decode("utf-8", errors="replace")
        finally:
            connection.close()

    def _status_from(self, answer: dict) -> FrontDoorStatus:
        server = BackServer.from_data(answer["server"]) if answer.get("server") else None
        return FrontDoorStatus(
            int(answer.get("pid") or 0), str(answer["version"]), server, str(answer.get("source") or ""),
            str(answer.get("commit") or ""), answer.get("heartbeat_age"), int(answer.get("sessions") or 0),
        )
