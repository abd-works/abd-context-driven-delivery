"""Where the cdd server answers and the headers a request names its chat with, kept to the standard library: the connect
script imports this on every chat's start, inside the time Claude Code gives a headers helper, so a server that already
answers is found without loading the framework that starts one."""
from __future__ import annotations

import asyncio
import http.client
import json
import os
import socket
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from harness.mcp.front_door import LANE_CALL_PATH, MCP_PATH, PING_PATH, STOP_WHEN_IDLE_PATH

SERVER_PORT_ENV = "CDD_SERVER_PORT"
DEFAULT_SERVER_PORT = 47800
PROJECT_HEADER = "X-CDD-Project"
# The Claude Code chat a request comes from, so the server can follow that chat into whatever folder it works in now.
CHAT_HEADER = "X-CDD-Chat"
# The Claude Code process a request comes from. Its session file names the folder the session works in now, which stays
# right after the desktop app moves a chat out of the spare folder it started in.
CHAT_PROCESS_HEADER = "X-CDD-Chat-Process"
# Sent by a view, such as the Story editor through the board server's language adapter, on every request: an edit it
# makes is a person's edit on a view (``ChangeSource.UI``), answered with the node as the graph holds it, not a chat's.
VIEW_HEADER = "X-CDD-View"
# The wait for an operation annotated ``@long_call``.
LONG_CALL_SECONDS = 600
# How long a restart, or a stop of the server's process, waits for the calls the server is answering to end before it
# stops it with them still running: a restart held up longer than this means something is stuck, and every chat waits
# on the closed server meanwhile.
RESTART_WAIT_SECONDS = 30
# How much longer than the server's own wait a stop waits for it to say its calls ended.
_STOP_REPLY_MARGIN_SECONDS = 10
# What one lane's server asks the other for when a chat of the other's lists its tools: the tools it serves, as data.
BUILTIN_LIST_TOOLS = "cdd.list_tools"
# The dev lane's home sits inside the stable lane's, in this folder, so one ``CDD_HOME`` names both.
DEV_LANE_FOLDER = "dev"
# The dev lane answers on the port after the stable lane's, so a throwaway pair from a spec stays a pair.
DEV_PORT_AFTER_STABLE = 1
# How long a connection to the loopback port may take before nothing is taken to listen there.
_CONNECT_SECONDS = 0.5


class LaneUnreachable(Exception):
    """The server on the other lane did not take or answer a tool call sent to it."""

    def __init__(self, port: int, detail: str) -> None:
        super().__init__(f"the cdd server on port {port} did not answer a tool call sent from the other lane: {detail}")
        self.port = port


class LaneConnectionReset(LaneUnreachable):
    """The server on the other lane took a tool call and closed the connection before answering it, as one that restarts
    or stops while answering does: the call may have run in part, so it is not sent again here."""

    def __init__(self, port: int, detail: str) -> None:
        super().__init__(port, f"it closed the connection while answering, so it restarted or stopped: {detail}")


class PingReplyUnreadable(Exception):
    """A ping answered with anything but a cdd server's own reply (status 200, a JSON object that says ``ok``), such as
    another program's 404 page or text that is not JSON: the program answering on the port is no cdd server, or not
    one this code can read. Read as nothing answering, the next start would stop that program and take its port, or
    try the port and fail for a reason nobody sees."""

    def __init__(self, port: int, reply: str, why: str) -> None:
        super().__init__(f"the program answering on port {port} is no cdd server this code can read: {why}: {reply[:200]!r}")
        self.port = port
        self.reply = reply


class SentCall(Protocol):
    """A tool call one lane's server can hand the other's: it writes itself as JSON data (``ToolCall.as_sent``)."""

    def as_sent(self) -> dict[str, Any]: ...


@dataclass(frozen=True)
class LaneReply:
    """What the other lane's server answered a call it was handed: the tool's answer, or the failure that stopped it,
    named by its kind and message, so the chat sees the failure it would have seen there."""

    answer: Any = None
    failure: dict[str, str] = field(default_factory=dict)

    @classmethod
    def failed(cls, failure: BaseException) -> LaneReply:
        """The reply naming failure by its class and message."""
        return cls(failure={"kind": type(failure).__name__, "message": str(failure)})

    @classmethod
    def read(cls, data: dict[str, Any]) -> LaneReply:
        """The reply the other lane wrote as JSON (``as_data``)."""
        return cls(data.get("answer"), dict(data.get("failure") or {}))

    @property
    def as_data(self) -> dict[str, Any]:
        return {"failure": self.failure} if self.failure else {"answer": self.answer}


class McpAddress:
    """The loopback port the one cdd server listens on: the ``CDD_SERVER_PORT`` a spec or a throwaway server sets, else
    the default."""

    HOST = "127.0.0.1"

    def __init__(self, port: int | None = None) -> None:
        self.port = port or int(os.environ.get(SERVER_PORT_ENV) or DEFAULT_SERVER_PORT)

    @classmethod
    def of_home(cls, folder: Path) -> McpAddress:
        """The address of the server that runs from the cdd home in folder: the dev lane's, on the port after the
        stable lane's, when folder is the dev lane's home; else the stable lane's."""
        stable = cls()
        return cls(stable.port + DEV_PORT_AFTER_STABLE) if Path(folder).name == DEV_LANE_FOLDER else stable

    @property
    def url(self) -> str:
        return f"http://{self.HOST}:{self.port}{MCP_PATH}"

    def asked(self, method: str, path: str, body: bytes | None, seconds: float) -> tuple[int, str]:
        """The status and text of what answers method on path at this port within seconds, sent body as JSON when
        given; raises OSError or *http.client.HTTPException* when nothing answers there."""
        connection = http.client.HTTPConnection(self.HOST, self.port, timeout=seconds)
        try:
            connection.request(method, path, body=body, headers={"Content-Type": "application/json"} if body else {})
            reply = connection.getresponse()
            return reply.status, reply.read().decode("utf-8", errors="replace")
        finally:
            connection.close()

    def ping_answer(self, reply_seconds: float) -> dict | None:
        """What the server says about itself when pinged, or ``None`` when nothing answers on the port within
        reply_seconds. Any other HTTP reply means some program answers there, so one that is not a cdd server's (a
        status other than 200, text that is not JSON, JSON that does not say ``ok``) raises *PingReplyUnreadable*."""
        connection = http.client.HTTPConnection(self.HOST, self.port)
        try:
            connection.sock = socket.create_connection((self.HOST, self.port), timeout=_CONNECT_SECONDS)
            connection.sock.settimeout(reply_seconds)
            connection.request("GET", PING_PATH)
            reply = connection.getresponse()
            status, text = reply.status, reply.read().decode("utf-8", errors="replace")
        except (OSError, http.client.HTTPException):
            return None
        finally:
            connection.close()
        return self._ping_reply(status, text)

    def _ping_reply(self, status: int, text: str) -> dict:
        """The cdd server's ping reply; any other reply raises *PingReplyUnreadable*, saying why it is none."""
        if status != 200:
            raise PingReplyUnreadable(self.port, text, f"it answered the ping with status {status}")
        try:
            answer = json.loads(text)
        except json.JSONDecodeError as unreadable:
            raise PingReplyUnreadable(self.port, text, "its ping reply is not JSON") from unreadable
        if not (isinstance(answer, dict) and answer.get("ok")):
            raise PingReplyUnreadable(self.port, text, "its ping reply does not say ok")
        return answer

    def calls_left_after_waiting(self, wait_seconds: float) -> int | None:
        """Ask the server on this port to take no new calls and to wait up to wait_seconds for the ones it is answering
        to end, before its process is stopped; answers how many still run then. None when nothing on the port takes
        the question, such as a server from before it was asked, which is then stopped as before."""
        # The server waits for its calls, then for the cut-off ones it answers once more elsewhere, each within its time
        # limit.
        connection = http.client.HTTPConnection(self.HOST, self.port, timeout=wait_seconds + LONG_CALL_SECONDS + _STOP_REPLY_MARGIN_SECONDS)
        try:
            body = json.dumps({"wait_seconds": wait_seconds})
            connection.request("POST", STOP_WHEN_IDLE_PATH, body=body, headers={"Content-Type": "application/json"})
            reply = connection.getresponse()
            text = reply.read().decode("utf-8", errors="replace")
        except (OSError, http.client.HTTPException):
            return None
        finally:
            connection.close()
        return self._calls_left(reply.status, text)

    def _calls_left(self, status: int, text: str) -> int | None:
        """How many calls the server says still run; None for a reply that is not its answer."""
        if status != 200:
            return None
        try:
            return int(json.loads(text)["running_calls"])
        except (json.JSONDecodeError, KeyError, TypeError, ValueError):
            return None

    async def lane_call(self, call: SentCall, reply_seconds: float, handed: Callable[[], None]) -> LaneReply:
        """Hand call to the server on this port and await its reply on the event loop, up to reply_seconds, holding no
        thread: the tool's answer, or the failure that stopped it. handed is called once the server has the call, its
        request sent on a connection made, so a wait before then is not told as the call's work on that server (card
        999bee98868e)."""
        body = json.dumps(call.as_sent()).encode("utf-8")
        request = (f"POST {LANE_CALL_PATH} HTTP/1.1\r\nHost: {self.HOST}:{self.port}\r\nContent-Type: application/json\r\n"
                   f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n").encode("ascii") + body
        try:
            async with asyncio.timeout(reply_seconds):
                reader, writer = await asyncio.open_connection(self.HOST, self.port)
                try:
                    writer.write(request)
                    await writer.drain()
                    handed()
                    return LaneReply.read(json.loads(await self._reply_body(reader)))
                finally:
                    writer.close()
        except (ConnectionResetError, asyncio.IncompleteReadError, _ClosedBeforeAnswering) as reset:
            raise LaneConnectionReset(self.port, str(reset) or type(reset).__name__) from reset
        except (OSError, TimeoutError, ValueError) as failure:
            raise LaneUnreachable(self.port, str(failure) or type(failure).__name__) from failure

    async def _reply_body(self, reader: asyncio.StreamReader) -> bytes:
        """The body of the HTTP reply reader reads, sent whole by its length or in chunks; a connection closed before
        any reply raises *_ClosedBeforeAnswering*."""
        if not await reader.readline():
            raise _ClosedBeforeAnswering("the connection closed with no reply")
        headers: dict[str, str] = {}
        while (line := await reader.readline()) not in (b"\r\n", b"\n", b""):
            name, _, value = line.decode("latin-1").partition(":")
            headers[name.strip().lower()] = value.strip()
        if "content-length" in headers:
            return await reader.readexactly(int(headers["content-length"]))
        if headers.get("transfer-encoding", "").lower() != "chunked":
            return await reader.read()
        body = b""
        while size := int((await reader.readline()).split(b";")[0].strip() or b"0", 16):
            body += await reader.readexactly(size)
            await reader.readline()
        return body


class _ClosedBeforeAnswering(Exception):
    """The server closed the connection before it sent any reply, as one that restarts or stops while answering does."""
