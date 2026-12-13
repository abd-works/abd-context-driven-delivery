"""A lane's front door swapping to a new cdd server while it keeps hundreds of chats' sessions, as a lane does after a
few days (card cc4c9a772047): a call a chat makes during the swap is answered by the new server within seconds, its
session opened there with the chat's own initialize, and the server/discover probe Claude Code sends before its
initialize is never kept as a session. Heavy: a real front door on a free port, before two servers on free ports that
answer as the MCP SDK's streamable HTTP transport does, each initialize taking as long as a busy new server takes."""

import http.client
import json
import os
import shutil
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from expects import be_below, contain, equal, expect
from mamba import after, before, description, it

from harness.mcp.front_door import MCP_PATH, SESSION_HEADER, STATE_FILE, BackServer, FrontDoor, _LocalPort, _Server as FrontDoorServer
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# How many sessions the front door keeps: as many as the stable lane kept on 2026-12-11, 266.
_SESSIONS_KEPT = 300
# How long the new server takes to open one session: a server just started is busy warming its graphs.
_INITIALIZE_SECONDS = 0.1
# How long a call made during the swap may take: far less than the minute a swap of every kept session held it.
_CALL_SECONDS = 5
# How long after the swap starts the chat calls: long enough that a swap opening every kept session is still opening them.
_SWAP_UNDER_WAY_SECONDS = 0.5
_INITIALIZE = {"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "claude-code", "version": "2"}}}
_DISCOVER_PROBE = {"jsonrpc": "2.0", "id": "server-discover-probe-1", "method": "server/discover", "params": {}}
_CALL = {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "item.answer", "arguments": {}}}


class _McpLikeServer(ThreadingHTTPServer):
    """A cdd server as the MCP SDK's streamable HTTP transport answers: an initialize opens a session and names it; any
    other request with no session is refused with 400 "Missing session ID", though a session id is still named, as the
    SDK names one for the server/discover probe; a session it never opened is answered 404. Each initialize takes
    _INITIALIZE_SECONDS, and every initialize and call it answers is kept."""

    daemon_threads = True

    def __init__(self, name: str) -> None:
        self.name = name
        self.sessions: set[str] = set()
        self.initialized: list[dict] = []
        self.calls: list[str] = []
        super().__init__(("127.0.0.1", 0), _McpLike)


class _McpLike(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server: _McpLikeServer

    def log_message(self, *_arguments) -> None:
        pass

    def do_GET(self) -> None:
        self._answer(200, {"ok": True, "tools_version": "1"} if self.path == "/ping" else {})

    def do_POST(self) -> None:
        sent = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        session = self.headers.get(SESSION_HEADER)
        if session is None and sent.get("method") == "initialize":
            time.sleep(_INITIALIZE_SECONDS)
            opened = uuid.uuid4().hex
            self.server.sessions.add(opened)
            self.server.initialized.append(sent)
            return self._answer(200, {"jsonrpc": "2.0", "id": sent.get("id"), "result": {}}, opened)
        if session is None:
            return self._answer(400, {"jsonrpc": "2.0", "id": "server-error", "error": {"code": -32600, "message": "Bad Request: Missing session ID"}}, uuid.uuid4().hex)
        if session not in self.server.sessions:
            return self._answer(404, {"jsonrpc": "2.0", "error": {"code": -32001, "message": "Session not found"}})
        if sent.get("method") == "tools/call":
            self.server.calls.append(session)
        return self._answer(200, {"jsonrpc": "2.0", "id": sent.get("id"), "result": {"answered_by": self.server.name}})

    def _answer(self, status: int, answer: dict, session: str = "") -> None:
        text = json.dumps(answer).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(text)))
        if session:
            self.send_header(SESSION_HEADER, session)
        self.end_headers()
        self.wfile.write(text)


def _serving(name: str) -> _McpLikeServer:
    server = _McpLikeServer(name)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _back(server: _McpLikeServer, folder: Path) -> BackServer:
    heartbeat = folder / f"{server.name}.json"
    heartbeat.write_text(json.dumps({"pid": os.getpid(), "port": server.server_address[1], "at": time.time()}), encoding="utf-8")
    return BackServer(server.server_address[1], os.getpid(), heartbeat)


def _posted(port: int, body: dict, session: str = "") -> tuple[int, str, dict]:
    """A chat's POST to the front door: its status, the session id it names, and its answer."""
    asking = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", **({SESSION_HEADER: session} if session else {})}
    asking.request("POST", MCP_PATH, json.dumps(body).encode("utf-8"), headers)
    answer = asking.getresponse()
    text = answer.read()
    asking.close()
    return answer.status, answer.getheader(SESSION_HEADER) or "", json.loads(text or b"{}")


with description("a front door keeping hundreds of chats' sessions, swapping to a new cdd server while a chat calls") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="front-door-swap-"))
        self.old = _serving("old")
        self.new = _serving("new")
        kept = {uuid.uuid4().hex: {"initialize": json.dumps(_INITIALIZE), "headers": {}} for _ in range(_SESSIONS_KEPT)}
        (self.folder / STATE_FILE).write_text(json.dumps({"back": _back(self.old, self.folder).as_data, "sessions": kept}), encoding="utf-8")
        port = _LocalPort(0).exclusive_listener()
        self.door = FrontDoorServer(port, FrontDoor(self.folder, port.getsockname()[1]))
        door_port = port.getsockname()[1]
        threading.Thread(target=self.door.serve_forever, daemon=True).start()
        # The chat opens its session as Claude Code does: the server/discover probe first, refused, then an initialize.
        _posted(door_port, _DISCOVER_PROBE)
        _, self.session, _ = _posted(door_port, _INITIALIZE)
        swapping = threading.Thread(target=self.door.door.swap, args=(_back(self.new, self.folder),), daemon=True)
        swapping.start()
        # The call comes once the swap is under way, as the person's item.answer came during the swaps of 2026-12-11.
        time.sleep(_SWAP_UNDER_WAY_SECONDS)
        started = time.monotonic()
        self.status, _, self.answer = _posted(door_port, _CALL, self.session)
        self.call_seconds = time.monotonic() - started
        swapping.join(60)
        self.kept_initializes = [json.loads(record["initialize"])["method"] for record in json.loads((self.folder / STATE_FILE).read_text(encoding="utf-8"))["sessions"].values()]

    with after.all:
        self.door.shutdown()
        self.old.shutdown()
        self.new.shutdown()
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should answer the call the chat made during the swap"):
        expect(self.status).to(equal(200))

    with it("should answer it within seconds"):
        expect(self.call_seconds).to(be_below(_CALL_SECONDS))

    with it("should open on the new server only the sessions chats named since"):
        expect(len(self.new.initialized)).to(be_below(3))

    with it("should keep no server/discover probe as a session"):
        expect(self.kept_initializes).not_to(contain("server/discover"))
