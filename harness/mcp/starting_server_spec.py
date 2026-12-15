"""A cdd server just started behind a lane's front door, waited for until it answers its first ping (card d5ca25161b35).
Its process, its ping and the clock are doubles; its heartbeat is a real file in a throwaway folder. The same start with
a real process, launcher and socket is slow_server_start_heavy_spec.py."""
import json
import shutil
import time
from pathlib import Path

from expects import be_false, be_none, be_true, contain, equal, expect
from mamba import after, before, context, description, it

from harness.mcp.front_door import Heartbeat
from harness.mcp.starting_server import StartingServer
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_LANE_PORT = 47800
_PRIVATE_PORT = 63426
_SERVER_PID = 14484
_LAUNCHER_PID = 14000
_FIRST_SECONDS = 60.0
_MOST_SECONDS = 180.0


class _Process:
    """The process started: a launcher of the server, still running or ended."""

    def __init__(self) -> None:
        self.pid = _LAUNCHER_PID
        self.alive = True


class _Clock:
    """Seconds since the server was started, moved on by the spec."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class _StartingServerPinged(StartingServer):
    """A starting server whose ping is answered or not, as the spec says, without a socket."""

    answers = False

    def _pinged(self, port: int) -> bool:
        return self.answers and port == _PRIVATE_PORT


with description("a cdd server just started behind a lane's front door") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="starting-"))
        self.heartbeat = Heartbeat(self.folder / "beat.json")
        self.process = _Process()
        self.clock = _Clock()
        self.server = _StartingServerPinged(self.process, self.heartbeat, _LANE_PORT, _FIRST_SECONDS, _MOST_SECONDS, self.clock)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    def beat(self, seconds_ago: float = 0.0) -> None:
        self.heartbeat.path.write_text(json.dumps({"pid": _SERVER_PID, "port": _PRIVATE_PORT, "at": time.time() - seconds_ago}), encoding="utf-8")

    with context("that has not written its heartbeat"):
        with it("should be waited for within the first wait"):
            self.clock.now = _FIRST_SECONDS - 1
            expect(self.server.is_waited_for).to(be_true)

        with it("should not be waited for past the first wait"):
            self.clock.now = _FIRST_SECONDS + 1
            expect(self.server.is_waited_for).to(be_false)

        with it("should be named by the process started, which is all it knows of it"):
            expect(str(self.server)).to(equal(f"the cdd server started behind the front door on port {_LANE_PORT} as pid {_LAUNCHER_PID}"))

        with it("should be reported as never having written its heartbeat"):
            self.clock.now = _FIRST_SECONDS + 1
            expect(self.server.not_answering).to(equal("never wrote its heartbeat, 61 seconds after it was started"))

    with context("that beats but does not answer its ping, as a server loading on a busy machine does"):
        with before.each:
            self.beat()

        with it("should be waited for past the first wait while its heartbeat is fresh"):
            self.clock.now = _FIRST_SECONDS + 1
            expect(self.server.is_waited_for).to(be_true)

        with it("should not be waited for past the most a fresh heartbeat is waited for"):
            self.clock.now = _MOST_SECONDS + 1
            expect(self.server.is_waited_for).to(be_false)

        with it("should not be answering"):
            expect(self.server.answering()).to(be_none)

        with it("should be named by the server's own process, as its heartbeat names it"):
            expect(str(self.server)).to(equal(f"the cdd server started behind the front door on port {_LANE_PORT} as pid {_SERVER_PID}"))

        with it("should be reported by its private port, with its heartbeat fresh"):
            self.clock.now = _MOST_SECONDS + 1
            expect(self.server.not_answering).to(equal(
                f"did not answer a ping on its private port {_PRIVATE_PORT}, 181 seconds after it was started, though its heartbeat "
                "was fresh: it runs, but is too busy or hung to answer"))

    with context("whose heartbeat stopped"):
        with before.each:
            self.beat(seconds_ago=45)

        with it("should not be waited for past the first wait"):
            self.clock.now = _FIRST_SECONDS + 1
            expect(self.server.is_waited_for).to(be_false)

        with it("should be reported with how long ago its heartbeat stopped"):
            self.clock.now = _FIRST_SECONDS + 1
            expect(self.server.not_answering).to(contain(f"did not answer a ping on its private port {_PRIVATE_PORT}", "and its heartbeat stopped 45 seconds ago"))

    with context("whose process ended"):
        with before.each:
            self.beat()
            self.process.alive = False

        with it("should not be waited for, even within the first wait"):
            expect(self.server.is_waited_for).to(be_false)

        with it("should be reported as ended before it answered"):
            expect(self.server.not_answering).to(equal(f"ended before it answered a ping on its private port {_PRIVATE_PORT}, 0 seconds after it was started"))

    with context("that answers its ping"):
        with before.each:
            self.beat()
            self.server.answers = True

        with it("should be answered as the server on its private port"):
            expect(self.server.answering().port).to(equal(_PRIVATE_PORT))

        with it("should be answered as the server's own process, not the launcher started"):
            expect(self.server.answering().pid).to(equal(_SERVER_PID))
