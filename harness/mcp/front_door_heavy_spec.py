"""A lane's cdd server behind its front door, as chats meet it across a restart (Theme 1 of the connectivity root
causes): a chat calling all through a restart loses no call, a server holding its interpreter on a long call is never
taken for dead, and a read the restart cuts off is answered once more by the new server. Heavy: these start a real
front door and real cdd servers on free ports, from a throwaway cdd home, and restart them."""

import json
import os
import shutil
import socket
import tempfile
import threading
import time
from pathlib import Path

from expects import be_above, be_below, be_empty, be_true, equal, expect
from mamba import after, before, description, it

from harness.mcp._examples.news_wait.news_wait import WAIT_SECONDS as _NEWS_WAIT_SECONDS
from harness.mcp.front_door import HEARTBEAT_STALE_SECONDS, BackServer
from harness.mcp.spec_support import SpecChat, SpecServer, UserHome
from harness.process.process import RunningProcess

_CALL_OUTCOMES = "harness.mcp._examples.call_outcomes.call_outcomes:CallOutcomes"
_NEWS_WAIT = "harness.mcp._examples.news_wait.news_wait:NewsWait"
# How long the busy call holds the server's interpreter: longer than a ping's wait and the old busy wait together.
_HELD_SECONDS = 20
# How long the cut-off read takes: longer than a new server takes to start through the CDD launcher, so the read is
# still running when the door swaps; and how long the restart lets the old server finish its calls here.
_READ_SECONDS = 20
_RESTART_WAIT_SECONDS = 1
_JOIN_SECONDS = 120


def _started(spec) -> None:
    spec.user_home = UserHome()
    spec.user_home.enter()
    spec.server = SpecServer((_CALL_OUTCOMES, _NEWS_WAIT))
    spec.server.start()
    spec.server.daemon.servers.restart_wait_seconds = _RESTART_WAIT_SECONDS
    spec.chat = SpecChat(spec.server, Path(tempfile.mkdtemp(prefix="cdd-front-door-project-")))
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
        waiting_chat = SpecChat(self.server, Path(tempfile.mkdtemp(prefix="cdd-front-door-waiting-")))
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
        self.folder = Path(tempfile.mkdtemp(prefix="cdd-heartbeat-"))
        heartbeat = self.folder / "server.json"
        heartbeat.write_text(json.dumps({"pid": os.getpid(), "port": 1, "at": time.time() - HEARTBEAT_STALE_SECONDS - 1}), encoding="utf-8")
        self.server = BackServer(_closed_port(), os.getpid(), heartbeat)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should be taken for dead once a real ping is refused"):
        expect(self.server.is_dead).to(be_true)
