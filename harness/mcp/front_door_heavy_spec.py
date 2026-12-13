"""A lane's cdd server behind its front door, as chats meet it across a restart (Theme 1 of the connectivity root
causes): a chat calling all through a restart loses no call, a server holding its interpreter on a long call is never
taken for dead, and a read the restart cuts off is answered once more by the new server. Heavy: these start a real
front door and real cdd servers on free ports, from a throwaway cdd home, and restart them."""

import http.client
import json
import os
import shutil
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from expects import be_above, be_below, be_empty, be_true, equal, expect
from mamba import after, before, context, description, it

from harness.mcp._examples.news_wait.news_wait import WAIT_SECONDS as _NEWS_WAIT_SECONDS
from harness.mcp.front_door import HEARTBEAT_STALE_SECONDS, STATE_FILE, BackServer, FrontDoor, _LocalPort, _Server as FrontDoorServer
from harness.mcp.lane_front_door import LaneFrontDoor
from harness.mcp.mcp_address import McpAddress
from harness.mcp.spec_support import SpecChat, SpecServer, UserHome
from harness.process.process import RunningProcess
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CALL_OUTCOMES = "harness.mcp._examples.call_outcomes.call_outcomes:CallOutcomes"
_NEWS_WAIT = "harness.mcp._examples.news_wait.news_wait:NewsWait"
# How long the busy call holds the server's interpreter: longer than a ping's wait and the old busy wait together.
_HELD_SECONDS = 20
# How long the cut-off read takes: longer than a new server takes to start through the CDD launcher, so the read is
# still running when the door swaps; and how long the restart lets the old server finish its calls here.
_READ_SECONDS = 20
_RESTART_WAIT_SECONDS = 1
_JOIN_SECONDS = 120
# How many requests a chat makes in a row through the front door: enough that a connection opened for each would show.
_ASKED_IN_A_ROW = 20


def _started(spec) -> None:
    spec.user_home = UserHome()
    spec.user_home.enter()
    spec.server = SpecServer((_CALL_OUTCOMES, _NEWS_WAIT))
    spec.server.start()
    spec.server.daemon.servers.restart_wait_seconds = _RESTART_WAIT_SECONDS
    spec.chat = SpecChat(spec.server, Path(SPEC_FOLDERS.made(prefix="front-door-project-")))
    spec.chat.answer("call-outcomes.balance")


def _stopped(spec) -> None:
    spec.server.stop()
    spec.user_home.leave()


def _server_behind(spec) -> int:
    return spec.server.daemon.front_door.status().back.pid


def _on_a_thread(target) -> tuple[threading.Thread, dict]:
    outcome: dict = {}

    def run() -> None:
        try:
            outcome["answer"] = target()
        except Exception as failure:  # The example reads what happened, so the failure is kept.
            outcome["failure"] = f"{type(failure).__name__}: {failure}"

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return thread, outcome


with description("a chat calling the cdd server in a loop while the lane restarts") as self:
    with before.all:
        _started(self)
        self.before_restart = _server_behind(self)
        self.answers = []
        calling = {"on": True}

        def call_in_a_loop() -> None:
            while calling["on"]:
                self.answers.append(self.chat.call("call-outcomes.balance"))

        loop = threading.Thread(target=call_in_a_loop, daemon=True)
        loop.start()
        time.sleep(1)
        self.server.daemon.restart()
        self.server.daemon.restart()
        time.sleep(1)
        calling["on"] = False
        loop.join(_JOIN_SECONDS)
        self.after_restart = _server_behind(self)

    with after.all:
        _stopped(self)

    with it("should answer every call the chat made"):
        expect([answer for answer in self.answers if answer != (42, "")]).to(be_empty)

    with it("should have made calls all through the restarts"):
        expect(len(self.answers)).to(be_above(10))

    with it("should answer from a new server behind the front door"):
        expect(self.after_restart).not_to(equal(self.before_restart))


with description("a cdd server holding its interpreter on a long call") as self:
    with before.all:
        _started(self)
        self.busy_server = _server_behind(self)
        busy, self.busy_outcome = _on_a_thread(lambda: self.chat.answer("call-outcomes.hold_interpreter", seconds=_HELD_SECONDS))
        time.sleep(3)
        # What a chat's start runs, the connect script's ensure, while the server answers no ping.
        self.server.daemon.ensure()
        time.sleep(_HELD_SECONDS / 2)
        self.server.daemon.ensure()
        busy.join(_JOIN_SECONDS)
        self.server_after = _server_behind(self)

    with after.all:
        _stopped(self)

    with it("should answer the long call once it is done, from the same server"):
        expect(self.busy_outcome.get("answer", self.busy_outcome)).to(equal(self.busy_server))

    with it("should not have replaced the busy server"):
        expect(self.server_after).to(equal(self.busy_server))


with description("a read still running on the cdd server when the lane restarts") as self:
    with before.all:
        _started(self)
        self.old_server = _server_behind(self)
        reading, self.outcome = _on_a_thread(lambda: self.chat.answer("call-outcomes.read_ledger_slowly", seconds=_READ_SECONDS))
        time.sleep(1)
        self.server.daemon.restart()
        reading.join(_JOIN_SECONDS)
        self.new_server = _server_behind(self)

    with after.all:
        _stopped(self)

    with it("should answer the chat from the new server"):
        expect(self.outcome.get("answer", self.outcome)).to(equal(self.new_server))

    with it("should have been cut off on the old server"):
        expect(self.new_server).not_to(equal(self.old_server))


# cdd.restart is asked of the server it replaces: that server answers it, then ends, without waiting for a call that
# only waits for news, such as the chat bar's guidance read, which would hold the restart for its whole wait.
with description("a chat restarting its lane's cdd server while another chat waits for news") as self:
    with before.all:
        _started(self)
        self.old_server = _server_behind(self)
        waiting_chat = SpecChat(self.server, Path(SPEC_FOLDERS.made(prefix="front-door-waiting-")))
        _on_a_thread(lambda: waiting_chat.call("news-wait.news_after", version=1))
        time.sleep(1)
        restarting = time.monotonic()
        self.restarted = self.chat.answer("cdd.restart")
        self.new_server = _server_behind(self)
        old = RunningProcess(self.old_server)
        while old.alive and time.monotonic() - restarting < _JOIN_SECONDS:
            time.sleep(0.2)
        self.old_ended_after = time.monotonic() - restarting
        self.balance = self.chat.answer("call-outcomes.balance")

    with after.all:
        _stopped(self)

    with it("should answer the restart with how many tools the new server lists"):
        expect(self.restarted["tools"]).to(be_above(0))

    with it("should swap a new server in"):
        expect(self.new_server).not_to(equal(self.old_server))

    with it("should end the server it replaced without waiting for the call that waits for news"):
        expect(self.old_ended_after).to(be_below(_NEWS_WAIT_SECONDS - 1))

    with it("should answer the chat's next call from the new server"):
        expect(self.balance).to(equal(42))


def _closed_port() -> int:
    """A port nothing listens on, so a ping there is refused."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


with description("a cdd server whose port answers nothing and whose heartbeat is stale") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="heartbeat-"))
        heartbeat = self.folder / "server.json"
        heartbeat.write_text(json.dumps({"pid": os.getpid(), "port": 1, "at": time.time() - HEARTBEAT_STALE_SECONDS - 1}), encoding="utf-8")
        self.server = BackServer(_closed_port(), os.getpid(), heartbeat)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should be taken for dead once a real ping is refused"):
        expect(self.server.is_dead).to(be_true)


class _CountingServer(ThreadingHTTPServer):
    """A server behind the front door that answers every request and keeps the port of each connection it was asked
    on, so a spec can tell how many connections the door opened to it. Its keep-alive is HTTP/1.1's, as uvicorn's is."""

    daemon_threads = True

    def __init__(self, closes_after_answering: bool = False) -> None:
        self.ports: list[int] = []
        self.closes_after_answering = closes_after_answering
        super().__init__(("127.0.0.1", 0), _Counted)


class _Counted(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server: _CountingServer

    def log_message(self, *_arguments) -> None:
        pass

    def do_GET(self) -> None:
        self.do_POST()

    def do_POST(self) -> None:
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.server.ports.append(self.client_address[1])
        answer = b'{"ok": true, "value": null}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(answer)))
        self.end_headers()
        self.wfile.write(answer)
        # A server that drops a kept connection without saying so, as one closes an idle keep-alive while the door
        # holds it for the next request.
        self.close_connection = self.server.closes_after_answering


def _door_before(back: _CountingServer, folder: Path) -> tuple[FrontDoorServer, int]:
    """A front door on a free port forwarding to back, as a lane's front door forwards to its cdd server."""
    heartbeat = folder / "server.json"
    heartbeat.write_text(json.dumps({"pid": os.getpid(), "port": back.server_address[1], "at": time.time()}), encoding="utf-8")
    (folder / STATE_FILE).write_text(json.dumps({"back": BackServer(back.server_address[1], os.getpid(), heartbeat).as_data}), encoding="utf-8")
    port = _closed_port()
    door = FrontDoorServer(_LocalPort(port).exclusive_listener(), FrontDoor(folder, port))
    threading.Thread(target=door.serve_forever, daemon=True).start()
    return door, port


def _asked_in_a_row(spec, back: _CountingServer) -> None:
    """A chat's requests, one after another, through a front door before back; each answer it got is kept."""
    spec.folder = Path(SPEC_FOLDERS.made(prefix="front-door-"))
    spec.back = back
    threading.Thread(target=back.serve_forever, daemon=True).start()
    spec.door, port = _door_before(back, spec.folder)
    asking = http.client.HTTPConnection("127.0.0.1", port)
    spec.statuses = []
    for _ in range(_ASKED_IN_A_ROW):
        asking.request("POST", "/asked", b"{}", {"Content-Type": "application/json"})
        answer = asking.getresponse()
        answer.read()
        spec.statuses.append(answer.status)
    asking.close()


def _door_closed(spec) -> None:
    spec.door.shutdown()
    spec.back.shutdown()
    shutil.rmtree(spec.folder, ignore_errors=True)


with description("a chat asking the cdd server many times in a row through the front door") as self:
    with context("that keeps the connection the door opened to it"):
        with before.all:
            _asked_in_a_row(self, _CountingServer())

        with after.all:
            _door_closed(self)

        with it("should forward every request over one connection to the server behind the door"):
            expect([len(self.back.ports), len(set(self.back.ports))]).to(equal([_ASKED_IN_A_ROW, 1]))

    with context("that closes each connection once it answered, without saying so"):
        with before.all:
            _asked_in_a_row(self, _CountingServer(closes_after_answering=True))

        with after.all:
            _door_closed(self)

        with it("should answer every request, each on a new connection"):
            expect([self.statuses, len(set(self.back.ports))]).to(equal([[200] * _ASKED_IN_A_ROW, _ASKED_IN_A_ROW]))


with description("a cdd server asking its lane's front door for a chat's held project on every call") as self:
    with before.all:
        self.door = _CountingServer()
        threading.Thread(target=self.door.serve_forever, daemon=True).start()
        front_door = LaneFrontDoor(McpAddress(self.door.server_address[1]))
        self.held = [front_door.held(f"chat:{asked}") for asked in range(_ASKED_IN_A_ROW)]

    with after.all:
        self.door.shutdown()

    with it("should ask every question over one connection to the front door"):
        expect([self.held, len(set(self.door.ports))]).to(equal([[None] * _ASKED_IN_A_ROW, 1]))
