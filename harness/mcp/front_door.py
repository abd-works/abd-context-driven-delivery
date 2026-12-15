"""The front door of one lane's cdd server: a small process that owns the lane's port and never restarts.

Every chat, the connect script, the board and the apps talk to the lane's port (47800 for the stable lane, 47801 for
the dev lane). The front door holds that port and forwards each request, unchanged, to the cdd server behind it, which
listens on a private port of its own. A restart, for a repin or ``cdd.restart``, starts a new server, waits until it
answers, and asks the front door to swap to it; requests that come during the swap wait for it, and the old server is
then left to finish its calls and stop. No chat meets a moment when nothing answers. A server the front door judged dead
whose process still runs, a hung one, is ended once the door has taken its place, since it would never hear that stop
and would go on holding the files it had open.

The front door keeps what a chat would otherwise lose with the server: its MCP session. It records each session's first
initialize request and the headers it came with, among them the project and the chat, and on a swap replays them to the
new server before forwarding anything, so the new server never sees a session it does not know; the chat goes on
naming the session id it was given, and the front door names the new server's own id for it. The chat's notification
stream stays open on the front door and is reattached to the new server, and the chat is told its tools changed only
when the new server's tool list differs. Values the server asks it to hold for a chat, such as the folder the chat
works in, stay with the front door too. All of it is kept in ``front-door.json`` in the lane's folder, so a front door
that ends and starts again loses nothing.

It tells a busy server from a dead one by the heartbeat file the server writes every few seconds from a thread of its
own, never by one slow ping: a server is dead only when its process ended, or when its heartbeat is stale and it does
not answer a ping either. A dead server is replaced by running the lane's connect script, which starts a new one and
swaps to it; only the server the door forwards to is replaced, never one it swapped away from.

The installer copies this file into each lane's folder and the front door runs from that copy, so it uses the standard
library only and imports nothing of the CDD code it forwards to, which a repin replaces under it. The cdd server and
its daemon import the names below from this module, so both sides share one definition of each.

Its public surface is small: *FrontDoor* (``serve``, ``swap``, ``status``), the *BackServer* it forwards to, and the
*Heartbeat* a server writes. How it forwards, replays sessions and relays notifications is private to the module."""
from __future__ import annotations

import argparse
import ctypes
import faulthandler
import hashlib
import http.client
import json
import os
import queue
import signal
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

HOST = "127.0.0.1"
PING_PATH = "/ping"
MCP_PATH = "/mcp"
# Where the stable lane's server sends a dev-lane chat's tool call for the dev lane's server to answer.
LANE_CALL_PATH = "/lane-call"
# Where a server is asked to finish the calls it is answering, taking no new ones, before its process is stopped: its
# daemon asks the server the front door swapped away from, on that server's own port. Asked on the lane's port, the
# front door refuses it.
STOP_WHEN_IDLE_PATH = "/stop-when-idle"
# The front door's control side, for this machine's own processes: swap to a server, say how it stands, and hold or
# give back a value for a chat.
SWAP_PATH = "/front-door/swap"
STATUS_PATH = "/front-door/status"
HELD_PATH = "/front-door/held"
# The port the caller's end of its connection to the front door uses, which the front door adds to every request it
# forwards: the server finds the chat's Claude Code process by it, since the connection it sees comes from the door.
CALLER_PORT_HEADER = "X-CDD-Caller-Port"
# The header an MCP client names its session with on every request after the first.
SESSION_HEADER = "mcp-session-id"
# The session id the chat was given, which the front door adds to every request it forwards: the server behind the door
# knows the session by an id of its own, which changes with each swap, so it keeps what it holds for the chat's session
# under this one.
CHAT_SESSION_HEADER = "X-CDD-Chat-Session"
# The file the front door keeps its state in, in the lane's folder.
STATE_FILE = "front-door.json"
# The file in the lane's folder each cdd server writes its Python fault to as it dies (*FaultFile*).
FAULT_FILE = "server-faults.log"
# How often a server writes its heartbeat, and how old a heartbeat may be before the server is asked whether it still
# answers. A busy server's heartbeat thread needs the interpreter for a moment every two seconds, which even a long
# graph build leaves it; thirty seconds without one means the process is stuck or gone.
HEARTBEAT_SECONDS = 2.0
HEARTBEAT_STALE_SECONDS = 30.0
# How long a request waits for a server to answer behind the door, while one is started or swapped in, before it fails.
WAIT_FOR_SERVER_SECONDS = 60.0
# How long a ping of the server behind the door may take, and how often the front door looks at the server's health.
PING_SECONDS = 2.0
_WATCH_SECONDS = 2.0
# The fewest seconds between two runs of the connect script to replace a dead server.
_REPLACE_GAP_SECONDS = 30.0
# How often an open notification stream with nothing to say sends a comment, so a chat that went away is noticed.
_STREAM_KEEP_ALIVE_SECONDS = 15.0
# How long a chat's notification stream waits before reattaching to a server whose stream ended.
_REATTACH_PAUSE_SECONDS = 1.0
# What the front door tells a chat when the server it swapped to lists other tools.
TOOLS_CHANGED = {"jsonrpc": "2.0", "method": "notifications/tools/list_changed"}
_INITIALIZED = {"jsonrpc": "2.0", "method": "notifications/initialized"}
# What the front door opens a session with that it has no initialize for, such as one a chat opened with a server from
# before there was a front door: enough for the server to open it.
_RESUMED_INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 0,
    "method": "initialize",
    "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "resumed-by-front-door", "version": "0"}},
}
_MCP_ACCEPT = "application/json, text/event-stream"
# Headers that describe one connection, not the request, so the front door never passes them on, nor records them.
_CONNECTION_HEADERS = {"connection", "keep-alive", "transfer-encoding", "te", "trailer", "upgrade", "proxy-connection", "content-length"}
# Headers a replayed session does not send again: the session itself, the port of a connection long gone, and those
# the replay sets.
_NOT_REPLAYED_HEADERS = {SESSION_HEADER, CALLER_PORT_HEADER.lower(), CHAT_SESSION_HEADER.lower(), "accept", "content-type"}
_LOG_LINES_SHOWN = 20
_READ_SIZE = 65536
# The most connections to one port kept open for the next requests: one for each request asked at once, up to this;
# past it a connection is closed once its answer is read. A connection opened for every request leaves its port waiting
# a minute or more after it closes, so chats calling all the time used up every port of the machine and neither the
# door nor the server could reach the other (card 325963699ff2).
_KEPT_CONNECTIONS = 32
# What a kept connection meets when the other end closed it while it waited, as an idle keep-alive is closed: the request never reached the server, so it is sent again on a new connection.
_CLOSED_WHILE_KEPT = (http.client.RemoteDisconnected, ConnectionResetError, ConnectionAbortedError, BrokenPipeError)
# Windows: ask whether a process runs without signalling it, and start the connect script with no console window.
_SYNCHRONIZE = 0x00100000
_QUERY_LIMITED_INFORMATION = 0x1000
_TERMINATE = 0x0001
# The exit code a hung server the front door ends is given.
_ENDED_EXIT_CODE = 1
_WAIT_TIMEOUT = 0x102
# What Windows answers for the exit code of a process still running.
_STILL_ACTIVE = 259
# The fault file is started again, empty, by a server that finds it past this size.
_FAULT_FILE_MOST_BYTES = 1_000_000
_CREATE_NO_WINDOW = 0x08000000


class Heartbeat:
    """The file a cdd server writes every ``HEARTBEAT_SECONDS`` from a thread of its own: its process, the private port
    it listens on, the checkout it serves and that checkout's commit, and when it wrote. Its daemon reads the port from
    it, and the front door tells a busy server, whose heartbeat is fresh, from a dead one by it."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def beat_in_background(self, port: int, source: Path, commit: str) -> None:
        """Write the heartbeat now and every ``HEARTBEAT_SECONDS`` after, from a thread that needs nothing else of the
        server, so a server whose event loop and worker threads are busy still beats."""
        fields = {"pid": os.getpid(), "port": port, "source": str(source), "commit": commit}
        self._write(fields)
        threading.Thread(target=self._beat, args=(fields,), name="cdd-heartbeat", daemon=True).start()

    def read(self) -> dict[str, Any]:
        """The last heartbeat written; empty when none was yet. One that cannot be read counts as none written, since
        the server writes it whole and again within seconds."""
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    @property
    def age(self) -> float | None:
        """Seconds since the server last wrote its heartbeat; none when it never wrote one."""
        at = self.read().get("at")
        return None if at is None else max(0.0, time.time() - float(at))

    @property
    def is_fresh(self) -> bool:
        age = self.age
        return age is not None and age < HEARTBEAT_STALE_SECONDS

    def _write(self, fields: dict[str, Any]) -> None:
        """Write one heartbeat whole, through a file beside it, so no reader meets half of one."""
        beside = self.path.with_name(f"{self.path.name}.writing")
        beside.write_text(json.dumps({**fields, "at": time.time()}), encoding="utf-8")
        os.replace(beside, self.path)

    def _beat(self, fields: dict[str, Any]) -> None:
        while True:
            time.sleep(HEARTBEAT_SECONDS)
            try:
                self._write(fields)
            except OSError:
                # A full disk or a folder being removed: the next beat tries again, and a stale heartbeat alone stops
                # nothing while the server still answers its ping.
                continue


class FaultFile:
    """The file in the lane's folder (``FAULT_FILE``) each cdd server writes its Python fault to as it dies, through
    ``faulthandler``: an access violation in a C extension, a fatal Python error or an abort ends the process before
    Python can log a line, so the front door that finds the server dead reads the cause here. Each server writes a line
    naming its pid when it starts, and its fault, if it has one, below it."""

    def __init__(self, path: Path) -> None:
        self.path = path
        # The file this process writes its faults to, kept open as long as faulthandler writes to it.
        self._open: Any = None

    @classmethod
    def opening(cls, pid: int) -> str:
        """The line a server with pid writes when it starts, above any fault it writes."""
        return f"the cdd server, pid {pid}, writes its Python faults below"

    def record_faults_of_this_process(self) -> None:
        """Have this process write its Python fault here, with the stack of every thread, as it dies; the file started
        again, empty, when it has grown past ``_FAULT_FILE_MOST_BYTES``."""
        grown = self.path.exists() and self.path.stat().st_size > _FAULT_FILE_MOST_BYTES
        self._open = open(self.path, "w" if grown else "a", encoding="utf-8")
        self._open.write(f"{self.opening(os.getpid())}\n")
        self._open.flush()
        faulthandler.enable(self._open, all_threads=True)

    def fault_of(self, pid: int) -> str:
        """The fault the server with pid wrote, the lines below its opening line up to the next server's, the last
        ``_LOG_LINES_SHOWN`` of them; empty when it wrote none, or the file was never written."""
        try:
            lines = self.path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return ""
        opening = self.opening(pid)
        starts = [number for number, line in enumerate(lines) if line == opening]
        if not starts:
            return ""
        below = []
        for line in lines[starts[-1] + 1:]:
            if line.startswith("the cdd server, pid ") and line.endswith("writes its Python faults below"):
                break
            below.append(line)
        return "\n".join(below[-_LOG_LINES_SHOWN:]).strip()


class BackServer:
    """One cdd server behind the front door: its private port, its process, and its heartbeat file."""

    def __init__(self, port: int, pid: int, heartbeat: Path) -> None:
        self.port = port
        self.pid = pid
        self.heartbeat = Heartbeat(heartbeat)
        # The server's process, held from now on, so its exit code can still be read once it has ended.
        self._process = _Process(pid)
        self._local = _LocalPort(port)
        self.kept = KeptConnections(port)

    def __str__(self) -> str:
        return f"the cdd server, pid {self.pid}, on port {self.port}"

    @classmethod
    def from_data(cls, data: dict[str, Any]) -> BackServer:
        return cls(int(data["port"]), int(data["pid"]), Path(data["heartbeat"]))

    @property
    def as_data(self) -> dict[str, Any]:
        return {"port": self.port, "pid": self.pid, "heartbeat": str(self.heartbeat.path)}

    def ping(self, seconds: float = PING_SECONDS) -> dict[str, Any] | None:
        """The server's own ping answer; none when it does not answer within seconds."""
        try:
            status, _, text = self._local.exchange("GET", PING_PATH, None, {}, seconds)
            answer = json.loads(text)
        except (OSError, http.client.HTTPException, ValueError):
            return None
        return answer if status == 200 and isinstance(answer, dict) and answer.get("ok") else None

    @property
    def is_dead(self) -> bool:
        """Whether the server is gone: its process ended, or its heartbeat is stale and it does not answer a ping. A
        server whose heartbeat is fresh is busy at worst, and is never taken for dead."""
        return not self._process.runs or (not self.heartbeat.is_fresh and self.ping() is None)

    @property
    def is_hung(self) -> bool:
        """Whether the server is dead while its process still runs: its heartbeat is stale and it answers no ping."""
        return self._process.runs and not self.heartbeat.is_fresh and self.ping() is None

    def end(self) -> bool:
        """End the server's process; answers whether it ended it."""
        return self._process.end()

    def death(self, faults: FaultFile) -> str:
        """What the front door can say of why the server died: its process's exit code, which only a front door that
        held the process before it ended can read, and the Python fault it wrote to faults."""
        code = self._process.exit_code
        if code is not None:
            ended = f"its process ended with exit code {code} ({code:#x})"
        elif self._process.runs:
            ended = "its process still runs, but its heartbeat is stale and it answers no ping"
        else:
            ended = "its exit code is unknown"
        fault = faults.fault_of(self.pid)
        return f"{ended}; its Python fault:\n{fault}" if fault else f"{ended}; it wrote no Python fault"

    def _opened(self, record: _SessionRecord) -> str:
        """Open record's session on this server, as the chat opened it on the first one, and answer the id this server
        gave it; raises *_SessionNotReplayed* when it does not open it."""
        headers = {**record.headers, "Accept": _MCP_ACCEPT, "Content-Type": "application/json"}
        status, answered, text = self._local.exchange("POST", MCP_PATH, record.initialize_sent.encode("utf-8"), headers, WAIT_FOR_SERVER_SECONDS)
        session = answered.get(SESSION_HEADER, "")
        if status != 200 or not session:
            raise _SessionNotReplayed(f"{self} did not open the session again: status {status}: {text[:200]}")
        self._local.exchange("POST", MCP_PATH, json.dumps(_INITIALIZED).encode("utf-8"), {**headers, SESSION_HEADER: session}, WAIT_FOR_SERVER_SECONDS)
        return session

    def _connection(self) -> http.client.HTTPConnection:
        return http.client.HTTPConnection(HOST, self.port)


class FrontDoorScript:
    """A copy of this file, which a front door runs from: its version is a hash of its text, so a front door running an
    older copy than the one the lane's folder holds now is told apart and started again."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    @property
    def version(self) -> str:
        return hashlib.sha256(self.path.read_bytes()).hexdigest()


class NoServerBehind(Exception):
    """No cdd server answered behind the front door within the wait."""


class FrontDoor:
    """The front door of one lane: the port it owns, the lane's folder, the server it forwards to, and the sessions and
    held values it keeps there."""

    def __init__(self, home: Path, port: int) -> None:
        self.home = home
        self.port = port
        self.version = FrontDoorScript(Path(__file__)).version
        self._state = _State(home / STATE_FILE)
        self._log = _Log(home / "server.log", port)
        self._faults = FaultFile(home / FAULT_FILE)
        self._streams = _Streams()
        # Requests wait while a swap runs, and hear through the condition when a server is there.
        self._switched = threading.Condition()
        self._swapping = False
        self._swap_lock = threading.Lock()
        self._last_replacement = 0.0
        # Sessions opened before this front door knew them, such as those a chat opened with a server from before there
        # was a front door: the chat may hold no tools, so it is told they changed once it opens its stream.
        self._resumed: set[str] = set()
        # One lock for each session being opened on a server, so a chat's call and its stream that both name it first
        # after a swap open it once.
        self._opening: dict[str, threading.Lock] = {}
        self._opening_guard = threading.Lock()

    def serve(self) -> None:
        """Own the port and answer every request until this process is stopped; a second front door exits at once."""
        listener = _LocalPort(self.port).exclusive_listener()
        if listener is None:
            return
        self._log.write(f"pid {os.getpid()} owns the port" + (f", forwarding to {self._state.back}" if self._state.back else ""))
        self._end_with_owner()
        threading.Thread(target=self._watch, name="cdd-front-door-watch", daemon=True).start()
        _Server(listener, self).serve_forever()

    def swap(self, back: BackServer) -> BackServer | None:
        """Forward to back from now on, once it answers. Each session is opened on back the first time its chat names it
        after the swap (``_back_session``), never all of them while requests wait: the front door keeps every session a
        chat ever opened, hundreds after a few days, and opening each on the new server held every call for most of a
        minute, past the time a call waits, so calls made during a swap failed (card cc4c9a772047). The chats are told
        their tools changed only when back lists other tools. Answers the server swapped away from."""
        with self._swap_lock:
            answer = back.ping()
            if answer is None:
                raise NoServerBehind(f"{back} did not answer, so the front door did not swap to it")
            self._set_swapping(True)
            try:
                previous = self._state.back
                tools_changed = previous is None or (previous.ping() or {}).get("tools_version") != answer.get("tools_version")
                self._state.swapped_to(back, {})
            finally:
                self._set_swapping(False)
        self._log.write(f"forwarding to {back}" + (f" in place of {previous}" if previous else ""))
        if previous is not None:
            previous.kept.close()
            self._end_when_hung(previous)
        self._streams.reattach()
        if tools_changed:
            self._streams.announce(TOOLS_CHANGED)
        return previous

    def status(self) -> dict[str, Any]:
        """How the front door stands: its process and version, the server it forwards to (its address, process, the
        checkout and commit it serves, and its heartbeat's age), and how many sessions it holds."""
        back = self._state.back
        beat = back.heartbeat.read() if back else {}
        return {
            "ok": True,
            "pid": os.getpid(),
            "version": self.version,
            "back": f"{HOST}:{back.port}" if back else None,
            "server": back.as_data if back else None,
            "source": beat.get("source", ""),
            "commit": beat.get("commit", ""),
            "heartbeat_age": back.heartbeat.age if back else None,
            "sessions": len(self._state.sessions),
        }

    def _current(self, unreachable: BackServer | None = None) -> BackServer:
        """The server to forward to, other than unreachable, which refused a connection and is replaced when dead;
        waiting while a swap runs or while none is there, up to ``WAIT_FOR_SERVER_SECONDS``. A server the door swapped
        away from, which a request begun before the swap still named, is replaced by nothing: the door already forwards
        to another."""
        if unreachable is not None and unreachable is self._state.back:
            self._replace_when_dead(unreachable)
        deadline = time.monotonic() + WAIT_FOR_SERVER_SECONDS
        with self._switched:
            while self._swapping or self._state.back is None or self._state.back is unreachable:
                left = deadline - time.monotonic()
                if left <= 0:
                    raise NoServerBehind(f"no cdd server answered behind the front door within {WAIT_FOR_SERVER_SECONDS:g} seconds. Last log lines:\n{self._log.last_lines()}")
                self._switched.wait(min(1.0, left))
            return self._state.back

    def _back_session(self, session: str, back: BackServer, headers: dict[str, str]) -> str:
        """The id session has on back, opening it there first when back does not know it. A session the front door has
        no initialize for, such as one opened before it started, is opened with a plain initialize and the headers of
        the request that named it."""
        named = self._state.back_sessions.get(session)
        if named and back is self._state.back:
            return named
        with self._opening_lock(session):
            named = self._state.back_sessions.get(session)
            if named and back is self._state.back:
                return named
            record = self._state.sessions.get(session)
            if record is None:
                record = _SessionRecord(json.dumps(_RESUMED_INITIALIZE), _SessionRecord.replayed_headers(headers))
                self._resumed.add(session)
            try:
                return self._state.opened(session, record, back, back._opened(record))
            except _SessionNotReplayed as failure:
                self._log.write(f"the session {session[:12]} was not opened on {back}: {failure}")
                raise

    def _opening_lock(self, session: str) -> threading.Lock:
        with self._opening_guard:
            return self._opening.setdefault(session, threading.Lock())

    def _replace_when_dead(self, back: BackServer | None) -> None:
        """Have the lane's connect script start a server and swap to it, when back is dead or none is there; at most
        once each ``_REPLACE_GAP_SECONDS``."""
        if back is not None and not back.is_dead:
            return
        if time.monotonic() - self._last_replacement < _REPLACE_GAP_SECONDS:
            return
        self._last_replacement = time.monotonic()
        gone = f"{back} is dead: {back.death(self._faults)}" if back else "no server is behind the door"
        self._log.write(f"{gone}; running the connect script to start one")
        with open(self._log.path, "a", encoding="utf-8") as output:
            subprocess.Popen(
                [sys.executable, str(self.home / "connect.py"), "--start"],
                cwd=self.home, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                creationflags=_CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )

    def _end_when_hung(self, previous: BackServer) -> None:
        """End previous, the server the door just swapped away from, when it is hung, and say so in the lane's log. A
        server that answers is left to finish its calls and stop; a hung one never hears that, and went on holding a
        chat's state file open for 11 minutes, so every check-in of that chat waited on the new server (card
        b11a00a8e062)."""
        if not previous.is_hung:
            return
        why = previous.death(self._faults)
        if previous.end():
            self._log.write(f"ended the process of {previous}, which it took the place of as dead: {why}")
        else:
            self._log.write(f"could not end the process of {previous}, which it took the place of as dead: {why}")

    def _set_swapping(self, swapping: bool) -> None:
        with self._switched:
            self._swapping = swapping
            self._switched.notify_all()

    def _watch(self) -> None:
        while True:
            time.sleep(_WATCH_SECONDS)
            if not self._swapping:
                self._replace_when_dead(self._state.back)

    def _end_with_owner(self) -> None:
        """End with the process this front door belongs to, such as the spec run that started it, when one is named."""
        owner = _Process(int(os.environ.get("CDD_SERVER_OWNER") or 0))
        if owner.pid > 0:
            threading.Thread(target=self._end_after, args=(owner,), name="cdd-front-door-owner", daemon=True).start()

    def _end_after(self, owner: _Process) -> None:
        while owner.runs:
            time.sleep(_WATCH_SECONDS)
        self._log.write(f"ended: the process it belongs to, pid {owner.pid}, ended")
        os._exit(0)


class _SessionRecord:
    """One chat's MCP session as the front door keeps it: the initialize request the chat opened it with, and the
    headers that request came with, which name the chat's project and the chat."""

    def __init__(self, initialize: str, headers: dict[str, str]) -> None:
        self.initialize = initialize
        self.headers = headers

    @classmethod
    def of_opening(cls, body: bytes, headers: dict[str, str]) -> _SessionRecord | None:
        """The record of a session a chat's request opened, when the request is an ``initialize``; none for any other,
        such as the ``server/discover`` probe Claude Code sends first, which the server refuses with a session id of its
        own that no chat uses: kept, it was replayed at each swap and refused again (card cc4c9a772047)."""
        text = body.decode("utf-8", errors="replace")
        return cls(text, cls.replayed_headers(headers)) if _is_initialize(text) else None

    @property
    def initialize_sent(self) -> str:
        """The request that opens the session on a server: the chat's own initialize, or, for a record kept from a
        request that was none, the front door's own, with the chat's headers."""
        return self.initialize if _is_initialize(self.initialize) else json.dumps(_RESUMED_INITIALIZE)

    @classmethod
    def replayed_headers(cls, headers: dict[str, str]) -> dict[str, str]:
        """The headers of a chat's request worth sending again when its session is replayed."""
        return {name: value for name, value in headers.items() if name.lower() not in _NOT_REPLAYED_HEADERS and name.lower() not in _CONNECTION_HEADERS}

    @property
    def as_data(self) -> dict[str, Any]:
        return {"initialize": self.initialize, "headers": self.headers}


def _is_initialize(text: str) -> bool:
    """Whether text is a JSON-RPC ``initialize`` request."""
    try:
        sent = json.loads(text)
    except ValueError:
        return False
    return isinstance(sent, dict) and sent.get("method") == "initialize"


class _SessionNotReplayed(Exception):
    """A server did not open a session the front door replayed to it."""


class _State:
    """What the front door keeps in ``front-door.json``: the server it forwards to, every chat's session, the id each
    session has on that server, and the values held for chats. Written whole on each change, through a file beside it."""

    def __init__(self, path: Path) -> None:
        self.path = path
        data = self._read()
        self.back = BackServer.from_data(data["back"]) if data.get("back") else None
        self.sessions = {session: _SessionRecord(record["initialize"], record["headers"]) for session, record in data.get("sessions", {}).items()}
        self.back_sessions: dict[str, str] = dict(data.get("back_sessions", {}))
        self.held: dict[str, str] = dict(data.get("held", {}))
        self._lock = threading.RLock()

    def swapped_to(self, back: BackServer, back_sessions: dict[str, str]) -> None:
        with self._lock:
            self.back = back
            self.back_sessions = back_sessions
            self._save()

    def opened(self, session: str, record: _SessionRecord, back: BackServer, back_session: str) -> str:
        """Keep session, opened on back under back_session, with the record it was opened from; answers back_session."""
        with self._lock:
            self.sessions[session] = record
            if back is self.back:
                self.back_sessions[session] = back_session
            self._save()
        return back_session

    def forget(self, session: str) -> None:
        with self._lock:
            self.sessions.pop(session, None)
            self.back_sessions.pop(session, None)
            self._save()

    def hold(self, key: str, value: str) -> None:
        with self._lock:
            self.held[key] = value
            self._save()

    def _save(self) -> None:
        data = {
            "back": self.back.as_data if self.back else None,
            "sessions": {session: record.as_data for session, record in self.sessions.items()},
            "back_sessions": self.back_sessions,
            "held": self.held,
        }
        beside = self.path.with_name(f"{self.path.name}.writing")
        beside.write_text(json.dumps(data), encoding="utf-8")
        os.replace(beside, self.path)

    def _read(self) -> dict[str, Any]:
        """The state saved, or none when the front door never saved one. A file that does not read is set aside beside
        it, under ``.unreadable``, and the front door starts empty: each chat's next request opens its session again."""
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except ValueError:
            os.replace(self.path, self.path.with_name(f"{self.path.name}.unreadable"))
            return {}


class _Log:
    """The lane's server log, which the front door writes its own lines to, beside the servers behind it."""

    def __init__(self, path: Path, port: int) -> None:
        self.path = path
        self._port = port
        self._lock = threading.Lock()

    def write(self, text: str) -> None:
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with self._lock, open(self.path, "a", encoding="utf-8") as log:
            log.write(f"{stamp} front door on port {self._port}: {text}\n")

    def last_lines(self) -> str:
        try:
            return "\n".join(self.path.read_text(encoding="utf-8", errors="replace").splitlines()[-_LOG_LINES_SHOWN:])
        except OSError:
            return ""


class _Streams:
    """The notification streams chats keep open on the front door, one inbox each: the front door puts what it
    announces there, and tells each to reattach to the server after a swap."""

    REATTACH = "reattach"
    ANNOUNCE = "announce"
    EVENT = "event"
    RELAY_ENDED = "relay-ended"

    def __init__(self) -> None:
        self._inboxes: set[queue.Queue] = set()
        self._lock = threading.Lock()

    def opened(self) -> queue.Queue:
        inbox: queue.Queue = queue.Queue()
        with self._lock:
            self._inboxes.add(inbox)
        return inbox

    def closed(self, inbox: queue.Queue) -> None:
        with self._lock:
            self._inboxes.discard(inbox)

    def announce(self, message: dict[str, Any]) -> None:
        self._put((self.ANNOUNCE, None, message))

    def reattach(self) -> None:
        self._put((self.REATTACH, None, None))

    def _put(self, item: tuple[str, Any, Any]) -> None:
        with self._lock:
            for inbox in self._inboxes:
                inbox.put(item)


class _Relay:
    """The notification stream of one chat's session on the server behind the door, read on a thread of its own: each
    event goes into the chat's inbox, marked with this relay, so events of a relay the chat left after a swap are
    dropped."""

    def __init__(self, door: FrontDoor, session: str, headers: dict[str, str], inbox: queue.Queue) -> None:
        self._door = door
        self._session = session
        self._headers = headers
        self._inbox = inbox
        self._connection: http.client.HTTPConnection | None = None
        threading.Thread(target=self._read, name="cdd-front-door-relay", daemon=True).start()

    def close(self) -> None:
        connection = self._connection
        if connection is None or connection.sock is None:
            return
        try:
            connection.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        connection.close()

    def _read(self) -> None:
        try:
            back = self._door._current()
            session = self._door._back_session(self._session, back, self._headers)
            self._connection = back._connection()
            self._connection.request("GET", MCP_PATH, headers={**self._headers, SESSION_HEADER: session, "Accept": "text/event-stream"})
            answer = self._connection.getresponse()
            if answer.status == 200:
                self._relay_events(answer)
        except (OSError, http.client.HTTPException, NoServerBehind, _SessionNotReplayed, AttributeError):
            # AttributeError: http.client trips over its own closed connection when ``close`` ends the relay from the
            # chat's thread while this one reads. The relay ended either way, and the chat's stream reattaches.
            pass
        finally:
            self._inbox.put((_Streams.RELAY_ENDED, self, None))

    def _relay_events(self, answer: http.client.HTTPResponse) -> None:
        event = b""
        while line := answer.readline():
            event += line
            if line in (b"\n", b"\r\n"):
                self._inbox.put((_Streams.EVENT, self, event))
                event = b""


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, listener: socket.socket, door: FrontDoor) -> None:
        self.door = door
        super().__init__(listener.getsockname(), _Request, bind_and_activate=False)
        self.socket.close()
        self.socket = listener

    def handle_error(self, request: Any, client_address: Any) -> None:
        """A caller that hung up mid-answer; the front door goes on answering the others."""


class _Request(BaseHTTPRequestHandler):
    """One request to the front door: its control side answered here, everything else forwarded to the server behind."""

    protocol_version = "HTTP/1.1"
    server: _Server

    def log_message(self, *_arguments: Any) -> None:
        pass

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == STATUS_PATH:
            self._send_json(200, self.server.door.status())
        elif path == HELD_PATH:
            key = parse_qs(urlparse(self.path).query).get("key", [""])[0]
            self._send_json(200, {"value": self.server.door._state.held.get(key)})
        elif path == MCP_PATH and self.headers.get(SESSION_HEADER):
            self._stream_notifications(self.headers[SESSION_HEADER])
        else:
            self._forward(b"")

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if path == SWAP_PATH:
            self._swap(json.loads(body or b"{}"))
        elif path == HELD_PATH:
            asked = json.loads(body or b"{}")
            self.server.door._state.hold(str(asked["key"]), str(asked["value"]))
            self._send_json(200, {"held": True})
        elif path == STOP_WHEN_IDLE_PATH:
            self._send_json(404, {"refused": "the front door is never stopped this way; a server behind it is asked on its own port"})
        else:
            self._forward(body)

    def do_DELETE(self) -> None:
        self._forward(b"")
        if urlparse(self.path).path == MCP_PATH and self.headers.get(SESSION_HEADER):
            self.server.door._state.forget(self.headers[SESSION_HEADER])

    def _swap(self, asked: dict[str, Any]) -> None:
        try:
            previous = self.server.door.swap(BackServer.from_data(asked))
        except NoServerBehind as failure:
            self._send_json(503, {"failure": str(failure)})
            return
        self._send_json(200, {"previous": previous.as_data if previous else None})

    def _forward(self, body: bytes) -> None:
        """Send the request to the server behind the door and stream its answer back as it comes, as a call's progress
        comes. A server that refused the connection never ran the request, so it goes to the server that replaces it."""
        door = self.server.door
        try:
            back = door._current()
            try:
                answer, connection = self._sent(back, body)
            except ConnectionRefusedError:
                back = door._current(unreachable=back)
                answer, connection = self._sent(back, body)
        except (NoServerBehind, _SessionNotReplayed, ConnectionRefusedError) as failure:
            self._send_json(503, {"error": str(failure)})
            return
        try:
            self._send_answer(answer)
        finally:
            back.kept.given_back(connection, answer)

    def _sent(self, back: BackServer, body: bytes) -> tuple[http.client.HTTPResponse, http.client.HTTPConnection]:
        """back's answer to this request, the chat's session named by back's own id for it. A server that answers it
        does not know the session, as one restarted on its own does, has the session opened again and is asked once
        more: it ran nothing."""
        door = self.server.door
        session = self.headers.get(SESSION_HEADER, "") if urlparse(self.path).path == MCP_PATH else ""
        headers = self._forwarded_headers()
        if session:
            headers[SESSION_HEADER] = door._back_session(session, back, headers)
            headers[CHAT_SESSION_HEADER] = session
        connection, answer = back.kept.asked(self.command, self.path, body, headers)
        if session and answer.status == 404:
            answer.read()
            back.kept.given_back(connection, answer)
            door._state.back_sessions.pop(session, None)
            headers[SESSION_HEADER] = door._back_session(session, back, headers)
            connection, answer = back.kept.asked(self.command, self.path, body, headers)
        opened = answer.getheader(SESSION_HEADER)
        record = _SessionRecord.of_opening(body, headers) if not session and opened and self.command == "POST" and answer.status == 200 else None
        if record is not None:
            door._state.opened(opened, record, back, opened)
        return answer, connection

    def _forwarded_headers(self) -> dict[str, str]:
        added = (CALLER_PORT_HEADER.lower(), CHAT_SESSION_HEADER.lower())
        headers = {name: value for name, value in self.headers.items() if name.lower() not in _CONNECTION_HEADERS and name.lower() not in added}
        headers[CALLER_PORT_HEADER] = str(self.client_address[1])
        return headers

    def _send_answer(self, answer: http.client.HTTPResponse) -> None:
        """Send back's answer on, naming the chat's own session id in place of back's."""
        session = self.headers.get(SESSION_HEADER, "")
        self.send_response(answer.status)
        for name, value in answer.getheaders():
            if name.lower() not in _CONNECTION_HEADERS:
                self.send_header(name, session if session and name.lower() == SESSION_HEADER else value)
        length = answer.getheader("Content-Length")
        if length is not None:
            self.send_header("Content-Length", length)
            self.end_headers()
            self.wfile.write(answer.read())
            return
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        while chunk := answer.read1(_READ_SIZE):
            self._send_chunk(chunk)
        self.wfile.write(b"0\r\n\r\n")

    def _stream_notifications(self, session: str) -> None:
        """Hold the chat's notification stream open until it goes away: what the server behind the door sends on its own
        stream for the session, reattached to each server the door swaps to, and what the front door announces."""
        door = self.server.door
        streams = door._streams
        inbox = streams.opened()
        if session not in door._state.sessions or session in door._resumed:
            door._resumed.discard(session)
            inbox.put((_Streams.ANNOUNCE, None, TOOLS_CHANGED))
        headers = self._forwarded_headers()
        relay = _Relay(self.server.door, session, headers, inbox)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header(SESSION_HEADER, session)
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        try:
            while True:
                relay = self._passed_on(inbox, relay, session, headers)
        except OSError:
            pass
        finally:
            relay.close()
            streams.closed(inbox)
            self.close_connection = True

    def _passed_on(self, inbox: queue.Queue, relay: _Relay, session: str, headers: dict[str, str]) -> _Relay:
        """Pass on the next thing for the chat's stream, answering the relay the stream reads from after it."""
        try:
            kind, source, message = inbox.get(timeout=_STREAM_KEEP_ALIVE_SECONDS)
        except queue.Empty:
            self._send_chunk(b": still here\n\n")
            return relay
        if kind == _Streams.EVENT and source is relay:
            self._send_chunk(message)
        elif kind == _Streams.ANNOUNCE:
            self._send_chunk(f"event: message\ndata: {json.dumps(message)}\n\n".encode("utf-8"))
        elif kind == _Streams.REATTACH or (kind == _Streams.RELAY_ENDED and source is relay):
            relay.close()
            if kind == _Streams.RELAY_ENDED:
                time.sleep(_REATTACH_PAUSE_SECONDS)
            return _Relay(self.server.door, session, headers, inbox)
        return relay

    def _send_chunk(self, data: bytes) -> None:
        self.wfile.write(b"%x\r\n%s\r\n" % (len(data), data))
        self.wfile.flush()

    def _send_json(self, status: int, answer: dict[str, Any]) -> None:
        data = json.dumps(answer).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class KeptConnections:
    """The connections to one port on this machine's loopback address kept open between requests, as HTTP/1.1 lets a
    connection carry one request after another: each request takes a kept connection when one is free, else opens a
    new one, and gives it back once its answer is read."""

    def __init__(self, port: int, seconds: float | None = None) -> None:
        self.port = port
        self._seconds = seconds
        self._kept: list[http.client.HTTPConnection] = []
        self._lock = threading.Lock()

    def asked(self, method: str, path: str, body: bytes | None, headers: dict[str, str]) -> tuple[http.client.HTTPConnection, http.client.HTTPResponse]:
        """The answer to one request, on a kept connection when one is free, else on a new one; hand the connection back
        with *given_back* once the answer is read. A kept connection the other end closed while it waited is never asked
        again: the request goes on a new connection."""
        connection = self._free()
        if connection is not None:
            try:
                connection.request(method, path, body, headers)
                return connection, connection.getresponse()
            except _CLOSED_WHILE_KEPT:
                connection.close()
        connection = http.client.HTTPConnection(HOST, self.port, timeout=self._seconds)
        connection.request(method, path, body, headers)
        return connection, connection.getresponse()

    def exchange(self, method: str, path: str, body: bytes | None, headers: dict[str, str]) -> tuple[int, str]:
        """The status and text of one request's answer, its connection kept for the next request."""
        connection, answer = self.asked(method, path, body, headers)
        try:
            return answer.status, answer.read().decode("utf-8", errors="replace")
        finally:
            self.given_back(connection, answer)

    def given_back(self, connection: http.client.HTTPConnection, answer: http.client.HTTPResponse) -> None:
        """Keep connection for the next request once its answer is read whole and the other end keeps it open; else
        close it, as an answer cut off or one whose connection closes cannot carry another."""
        with self._lock:
            if answer.isclosed() and not answer.will_close and len(self._kept) < _KEPT_CONNECTIONS:
                self._kept.append(connection)
                return
        connection.close()

    def close(self) -> None:
        """Close every kept connection, as the door does once it forwards to another server."""
        with self._lock:
            kept, self._kept = self._kept, []
        for connection in kept:
            connection.close()

    def _free(self) -> http.client.HTTPConnection | None:
        with self._lock:
            return self._kept.pop() if self._kept else None


class _LocalPort:
    """A port on this machine's loopback address: asked one request at a time, or claimed for listening."""

    def __init__(self, port: int) -> None:
        self.port = port

    def exchange(self, method: str, path: str, body: bytes | None, headers: dict[str, str], seconds: float) -> tuple[int, dict[str, str], str]:
        """One request to the server on this port: its status, its headers by lower-case name, and its text."""
        connection = http.client.HTTPConnection(HOST, self.port, timeout=seconds)
        try:
            connection.request(method, path, body=body, headers={**({"Content-Type": "application/json"} if body else {}), **headers})
            reply = connection.getresponse()
            return reply.status, {name.lower(): value for name, value in reply.getheaders()}, reply.read().decode("utf-8", errors="replace")
        finally:
            connection.close()

    def exclusive_listener(self) -> socket.socket | None:
        """A listening socket on this port, bound so no other process can take it; none when one already holds it."""
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if sys.platform == "win32":
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            listener.bind((HOST, self.port))
        except OSError:
            listener.close()
            return None
        listener.listen(socket.SOMAXCONN)
        return listener


class _Process:
    """A process on this machine by its id. The front door imports no CDD code, so it asks the system itself whether
    the process runs, as harness/process' *RunningProcess* does: on Windows through ``OpenProcess``, since ``os.kill``
    there ends the process."""

    def __init__(self, pid: int) -> None:
        self.pid = pid
        # On Windows, the process held open from now on, so it is still the same process when asked about later, and
        # its exit code can be read once it has ended; none when it had already ended.
        self._handle = self._held() if sys.platform == "win32" and pid > 0 else None

    def __del__(self) -> None:
        if self._handle:
            ctypes.windll.kernel32.CloseHandle(self._handle)

    @property
    def runs(self) -> bool:
        if self.pid <= 0:
            return False
        if sys.platform == "win32":
            return self._runs_on_windows()
        try:
            os.kill(self.pid, 0)
        except PermissionError:
            return True
        except OSError:
            return False
        return True

    def end(self) -> bool:
        """End the process, when it still runs; answers whether it ended it. On Windows it is opened again to end it
        while the handle held keeps its id from being given to another process."""
        if not self.runs:
            return False
        if sys.platform != "win32":
            try:
                os.kill(self.pid, signal.SIGKILL)
            except OSError:
                return False
            return True
        kernel = ctypes.windll.kernel32
        handle = kernel.OpenProcess(_TERMINATE, False, self.pid)
        if not handle:
            return False
        try:
            return bool(kernel.TerminateProcess(handle, _ENDED_EXIT_CODE))
        finally:
            kernel.CloseHandle(handle)

    @property
    def exit_code(self) -> int | None:
        """The code the process ended with; none while it runs, and where it cannot be read: on Windows when the
        process had ended before it was held, and elsewhere, where only the process that started it can read it."""
        if not self._handle:
            return None
        code = ctypes.c_ulong()
        if not ctypes.windll.kernel32.GetExitCodeProcess(self._handle, ctypes.byref(code)) or code.value == _STILL_ACTIVE:
            return None
        return code.value

    def _held(self) -> int | None:
        return ctypes.windll.kernel32.OpenProcess(_SYNCHRONIZE | _QUERY_LIMITED_INFORMATION, False, self.pid) or None

    def _runs_on_windows(self) -> bool:
        if not self._handle:
            return False
        return ctypes.windll.kernel32.WaitForSingleObject(self._handle, 0) == _WAIT_TIMEOUT


def main() -> None:
    parser = argparse.ArgumentParser(description="Own one lane's port and forward every request to the cdd server behind it.")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--home", required=True)
    arguments = parser.parse_args()
    FrontDoor(Path(arguments.home), arguments.port).serve()


if __name__ == "__main__":
    main()
