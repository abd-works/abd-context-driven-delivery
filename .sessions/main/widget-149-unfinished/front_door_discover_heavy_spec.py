"""A chat whose MCP client probes the lane's cdd server with ``server/discover`` before it initializes, as Claude Code
does, across a swap of the server behind the front door (#149). The server refuses the probe with 400 "Missing session
ID" yet names a session id in that answer, and the chat's client keeps that id and initializes under it. Heavy: a real
front door and real cdd servers on a free port, from a throwaway cdd home, and a real swap."""

import http.client
import json
import tempfile
from pathlib import Path

from expects import be_above, contain, equal, expect
from mamba import after, before, description, it

from harness.mcp.front_door import SESSION_HEADER, STATE_FILE
from harness.mcp.spec_support import SpecServer, UserHome

_CALL_OUTCOMES = "harness.mcp._examples.call_outcomes.call_outcomes:CallOutcomes"
_PROTOCOL = "2025-11-25"
_ANSWER_SECONDS = 60
_DISCOVER = {
    "jsonrpc": "2.0",
    "id": "server-discover-probe-1",
    "method": "server/discover",
    "params": {"_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28"}},
}
_INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 0,
    "method": "initialize",
    "params": {"protocolVersion": _PROTOCOL, "capabilities": {}, "clientInfo": {"name": "claude-code", "version": "0"}},
}
_INITIALIZED = {"jsonrpc": "2.0", "method": "notifications/initialized"}
_TOOLS_LIST = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
# A session an earlier front door kept with the probe as its initialize, as the lanes' front-door.json held them.
_KEPT_SESSION = "f70bb97cafaa4c1d9e2b3a4c5d6e7f80"


class _ProbingChat:
    """A chat's MCP client as Claude Code runs it, speaking plain HTTP to the lane's port: it keeps the session id of
    every answer, a refusal's too."""

    def __init__(self, port: int) -> None:
        self.port = port
        self.session = ""

    def opened(self) -> "_ProbingChat":
        self.sent(_DISCOVER, {"mcp-method": "server/discover", "mcp-protocol-version": "2026-07-28"})
        self.sent(_INITIALIZE)
        self.sent(_INITIALIZED)
        return self

    def tool_names(self) -> tuple[int, list[str]]:
        status, text = self.sent(_TOOLS_LIST)
        if status != 200:
            return status, [text]
        data = next(line[len("data: "):] for line in text.splitlines() if line.startswith("data: "))
        return status, [tool["name"] for tool in json.loads(data)["result"]["tools"]]

    def sent(self, message: dict, headers: dict[str, str] | None = None) -> tuple[int, str]:
        named = {SESSION_HEADER: self.session, "mcp-protocol-version": _PROTOCOL} if self.session else {}
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=_ANSWER_SECONDS)
        try:
            connection.request("POST", "/mcp", json.dumps(message).encode("utf-8"), {
                "Accept": "application/json, text/event-stream", "Content-Type": "application/json", **named, **(headers or {}),
            })
            answer = connection.getresponse()
            self.session = answer.getheader(SESSION_HEADER) or self.session
            return answer.status, answer.read().decode("utf-8", errors="replace")
        finally:
            connection.close()


with description("a chat that probed the cdd server with server/discover before it initialized") as self:
    with before.all:
        self.user_home = UserHome()
        self.user_home.enter()
        self.server = SpecServer((_CALL_OUTCOMES,))
        self.server.start()
        self.chat = _ProbingChat(self.server.daemon.port).opened()
        self.before_swap = self.chat.tool_names()
        self.server.daemon.restart()
        self.after_swap = self.chat.tool_names()
        self.log = (self.server.home.folder / "server.log").read_text(encoding="utf-8", errors="replace")

    with after.all:
        self.server.stop()
        self.user_home.leave()

    with it("should list its tools before the swap"):
        expect(len(self.before_swap[1])).to(be_above(0))

    with it("should list the same tools on its session after the swap"):
        expect(self.after_swap).to(equal(self.before_swap))

    with it("should have every session opened again on the new server"):
        expect(self.log).not_to(contain("was not opened"))


with description("a session an earlier front door kept with a server/discover probe as its initialize") as self:
    with before.all:
        self.user_home = UserHome()
        self.user_home.enter()
        home = Path(tempfile.mkdtemp(prefix="cdd-home-"))
        self.server = SpecServer((_CALL_OUTCOMES,), home=home)
        port = self.server.daemon.port
        (home / STATE_FILE).write_text(json.dumps({"sessions": {_KEPT_SESSION: {
            "initialize": json.dumps(_DISCOVER),
            "headers": {"Host": f"127.0.0.1:{port}", "mcp-method": "server/discover", "mcp-protocol-version": "2026-07-28"},
        }}}), encoding="utf-8")
        self.server.start()
        self.chat = _ProbingChat(self.server.daemon.port)
        self.chat.session = _KEPT_SESSION
        self.tools = self.chat.tool_names()

    with after.all:
        self.server.stop()
        self.user_home.leave()

    with it("should list the chat's tools on the kept session"):
        expect(self.tools[0]).to(equal(200))
        expect(len(self.tools[1])).to(be_above(0))
