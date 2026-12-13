"""A lane whose front door runs an older copy of its own code than the checkout it serves holds, as after a change to
the front door was committed: an install's restart (*McpDaemon.restart*) and cdd.restart each start the door again on
the checkout's copy, and every chat keeps its session (cards fe762bc7ebbd, a917aab10e66). Heavy: these start a real
front door and real cdd servers on a free port, from a throwaway cdd home, and restart them."""

import http.client
import json
import time
from pathlib import Path

from expects import be_above, equal, expect
from mamba import after, before, context, description, it

from harness.mcp.front_door import FrontDoorScript
from harness.mcp.mcp_daemon import CONNECT_SCRIPT
from harness.mcp.mcp_address import PROJECT_HEADER
from harness.mcp.spec_support import SpecChat, SpecServer, UserHome
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CALL_OUTCOMES = "harness.mcp._examples.call_outcomes.call_outcomes:CallOutcomes"
_REPO_ROOT = Path(__file__).resolve().parents[2]
_CHECKOUT_FRONT_DOOR = _REPO_ROOT / "harness" / "mcp" / "front_door.py"
# A line that makes the lane's copy of the front door another version than the checkout's, as an older copy is.
_OLDER = "\n# an older copy of the front door\n"
# How long cdd.restart has to start the door again, on the thread that retires the server asked, after it answers.
_RENEWED_SECONDS = 120
_POLL_SECONDS = 0.5
# How long an install's restart lets the server it replaces finish its calls here.
_RESTART_WAIT_SECONDS = 1
_ANSWER_SECONDS = 30
_ACCEPTED = "application/json, text/event-stream"


def _started_on_older_door(spec) -> None:
    """A lane on a throwaway cdd home whose front door was started from an older copy of its code than the checkout's,
    with one chat's session opened through it and a spec chat that has called it."""
    spec.user_home = UserHome()
    spec.user_home.enter()
    spec.server = SpecServer((_CALL_OUTCOMES,))
    spec.server.install()
    older = spec.server.home.front_door_script
    older.write_text(older.read_text(encoding="utf-8") + _OLDER, encoding="utf-8")
    spec.server.daemon.ensure()
    spec.server.daemon.servers.restart_wait_seconds = _RESTART_WAIT_SECONDS
    spec.project = SPEC_FOLDERS.made(prefix="older-door-project-")
    spec.session = _opened_session(spec)
    spec.chat = SpecChat(spec.server, Path(spec.project))
    spec.chat.answer("call-outcomes.balance")
    spec.door_before = spec.server.daemon.front_door.status()


def _stopped(spec) -> None:
    spec.server.stop()
    spec.user_home.leave()


def _asked(spec, body: dict, session: str = "") -> http.client.HTTPResponse:
    connection = http.client.HTTPConnection("127.0.0.1", spec.server.daemon.port, timeout=_ANSWER_SECONDS)
    headers = {"Content-Type": "application/json", "Accept": _ACCEPTED, PROJECT_HEADER: spec.project}
    if session:
        headers["mcp-session-id"] = session
    connection.request("POST", "/mcp", json.dumps(body).encode("utf-8"), headers)
    reply = connection.getresponse()
    reply.read()
    connection.close()
    return reply


def _opened_session(spec) -> str:
    """A chat's MCP session opened through the front door, as a chat opens one: initialize, then initialized."""
    initialize = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "older-door-spec", "version": "0"}}}
    session = _asked(spec, initialize).getheader("mcp-session-id")
    _asked(spec, {"jsonrpc": "2.0", "method": "notifications/initialized"}, session)
    return session


def _pinged_on(spec, session: str) -> int:
    """The status the lane answers a ping on session with: 200 while the session is known, 404 once it is not."""
    return _asked(spec, {"jsonrpc": "2.0", "id": 2, "method": "ping"}, session).status


def _door_renewed(spec) -> None:
    """Wait for the front door to answer from a new process and to forward to a new server. The new door starts out
    forwarding to the server the old one kept, which asked for the restart, and is told to swap a moment later, so a
    door read as soon as it answers still names the old server."""
    deadline = time.monotonic() + _RENEWED_SECONDS
    while time.monotonic() < deadline:
        status = spec.server.daemon.front_door.status()
        if status is not None and status.pid != spec.door_before.pid and status.back is not None and status.back.pid != spec.door_before.back.pid:
            return
        time.sleep(_POLL_SECONDS)


with description("a lane whose front door runs an older copy of its code than the checkout it serves") as self:
    with context("that an install restarts"):
        with before.all:
            _started_on_older_door(self)
            # An install copies the checkout's front door into the lane's home, then restarts the lane.
            self.server.home.install(_REPO_ROOT, CONNECT_SCRIPT)
            self.server.daemon.restart()
            self.door_after = self.server.daemon.front_door.status()

        with after.all:
            _stopped(self)

        with it("should start the front door again in a new process"):
            expect(self.door_after.pid).not_to(equal(self.door_before.pid))

        with it("should run the checkout's copy of its code"):
            expect(self.door_after.version).to(equal(FrontDoorScript(_CHECKOUT_FRONT_DOOR).version))

        with it("should keep every session the old door held"):
            expect(self.door_after.sessions).to(equal(self.door_before.sessions))

        with it("should keep the chat's session, so its next request is answered under the same session id"):
            expect(_pinged_on(self, self.session)).to(equal(200))

        with it("should answer the chat's next call from a new server"):
            expect(self.chat.answer("call-outcomes.balance")).to(equal(42))

    with context("that a chat restarts with cdd.restart"):
        with before.all:
            _started_on_older_door(self)
            self.restarted = self.chat.answer("cdd.restart")
            _door_renewed(self)
            self.door_after = self.server.daemon.front_door.status()

        with after.all:
            _stopped(self)

        with it("should answer the restart, before the old door stops"):
            expect(self.restarted["is_restarted"]).to(equal(True))

        with it("should start the front door again in a new process"):
            expect(self.door_after.pid).not_to(equal(self.door_before.pid))

        # cdd.restart copies the checkout's front door into the lane's home first, so no install is needed.
        with it("should run the checkout's copy of its code"):
            expect(self.door_after.version).to(equal(FrontDoorScript(_CHECKOUT_FRONT_DOOR).version))

        with it("should keep every session the old door held"):
            expect(self.door_after.sessions).to(be_above(self.door_before.sessions - 1))

        with it("should keep the chat's session, so its next request is answered under the same session id"):
            expect(_pinged_on(self, self.session)).to(equal(200))

        with it("should forward to a new server"):
            expect(self.door_after.back.pid).not_to(equal(self.door_before.back.pid))
