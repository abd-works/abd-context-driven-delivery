"""A cdd server started behind a lane's front door that is slow to answer its first ping, as on 2026-12-11 at 07:19 UTC
(card d5ca25161b35): the server beat at once but its private port did not answer within the minute, while it loaded on a
busy machine, and cdd.restart reported that the lane's server did not start, naming the lane's address. Heavy: a real
process started by *ServersBehind* through the CDD launcher, run from a throwaway checkout whose ``harness.mcp`` claims a
private port, beats its heartbeat (or does not), and answers its ping only after a delay (or never). Only the front door
is a double, so no lane of the person's is touched."""

import json
import os
import shutil
import sys
import time
from pathlib import Path

from expects import be_above, be_below, be_none, contain, expect, have_key
from mamba import after, before, context, description, it

from harness.mcp.cdd_home import CddHome
from harness.mcp.front_door import BackServer
from harness.mcp.lane_front_door import FrontDoorStatus
from harness.mcp.servers_behind import ServersBehind
from harness.process.capped_log_file import CappedLogFile
from harness.process.server_daemon import ServerDidNotStart
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_LANE_PORT = 47997
# The waits the spec gives a new server: for its heartbeat and first answer, and at most while its heartbeat is fresh.
_START_SECONDS = 2.0
_START_MOST_SECONDS = 8.0
# A server that answers after the first wait, but well within the most a fresh heartbeat is waited for.
_ANSWERS_AFTER_SECONDS = 5.0

# The server a throwaway checkout runs as ``python -m harness.mcp``: it claims a private port, beats unless told not to,
# and answers its ping after SLOW_SERVER_ANSWERS_AFTER seconds, or never when that is negative.
_SLOW_SERVER = '''
import argparse, json, os, socket, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer

parser = argparse.ArgumentParser()
parser.add_argument("--port")
parser.add_argument("--heartbeat")
arguments = parser.parse_args()
answers_after = float(os.environ["SLOW_SERVER_ANSWERS_AFTER"])
listener = socket.socket()
listener.bind(("127.0.0.1", 0))
listener.listen(16)
port = listener.getsockname()[1]


def beat():
    while True:
        writing = arguments.heartbeat + ".writing"
        with open(writing, "w", encoding="utf-8") as heartbeat:
            json.dump({"pid": os.getpid(), "port": port, "at": time.time()}, heartbeat)
        os.replace(writing, arguments.heartbeat)
        time.sleep(1)


if os.environ.get("SLOW_SERVER_BEATS") == "1":
    threading.Thread(target=beat, daemon=True).start()
print(f"slow server, pid {os.getpid()}, listening on {port}", flush=True)
time.sleep(answers_after if answers_after >= 0 else 3600)


class Ping(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({"ok": True, "pid": os.getpid()}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_arguments):
        pass


server = HTTPServer(("127.0.0.1", port), Ping, bind_and_activate=False)
server.socket = listener
server.serve_forever()
'''


class _FrontDoor:
    """A lane's front door that forwards to the server it was last swapped to."""

    def __init__(self) -> None:
        self.back: BackServer | None = None

    def status(self) -> FrontDoorStatus:
        return FrontDoorStatus(1, "spec", self.back, "", "", 0.0, 0)

    def swap(self, back: BackServer) -> BackServer | None:
        previous, self.back = self.back, back
        return previous


class _Lane:
    """The lane a *ServersBehind* starts servers for: a throwaway home naming the throwaway checkout and this Python,
    its log and port, and a front door double; its servers run with how the slow server is told to behave."""

    def __init__(self, home: CddHome, answers_after: float, beats: bool) -> None:
        self.home = home
        self.log = CappedLogFile(home.log_path)
        self.port = _LANE_PORT
        self.front_door = _FrontDoor()
        self.front_door_runs_older_code = False
        self.server_environment = {**os.environ, "SLOW_SERVER_ANSWERS_AFTER": str(answers_after), "SLOW_SERVER_BEATS": "1" if beats else "0"}


def _checkout_running_a_slow_server() -> Path:
    checkout = Path(SPEC_FOLDERS.made(prefix="slow-checkout-"))
    (checkout / "harness" / "mcp").mkdir(parents=True)
    (checkout / "harness" / "__init__.py").write_text("", encoding="utf-8")
    (checkout / "harness" / "mcp" / "__init__.py").write_text("", encoding="utf-8")
    (checkout / "harness" / "mcp" / "__main__.py").write_text(_SLOW_SERVER, encoding="utf-8")
    return checkout


def _home_serving(checkout: Path) -> CddHome:
    home = CddHome(SPEC_FOLDERS.made(prefix="slow-home-"))
    runtime = {"source": str(checkout), "mode": "checkout", "python": sys.executable}
    (home.folder / "runtime.json").write_text(json.dumps(runtime), encoding="utf-8")
    return home


with description("a cdd server started behind a lane's front door") as self:
    with before.each:
        self.checkout = _checkout_running_a_slow_server()
        self.home = _home_serving(self.checkout)
        self.servers: ServersBehind | None = None
        self.failure: ServerDidNotStart | None = None

    with after.each:
        if self.servers is not None:
            self.servers.stop("the spec is done")
        shutil.rmtree(self.home.folder, ignore_errors=True)
        shutil.rmtree(self.checkout, ignore_errors=True)

    def started(self, answers_after: float, beats: bool = True) -> float:
        """Start a server behind the door with the spec's waits; answers how many seconds the start took, keeping the
        failure when it did not start."""
        self.lane = _Lane(self.home, answers_after, beats)
        self.servers = ServersBehind(self.lane)
        self.servers.start_seconds = _START_SECONDS
        self.servers.start_most_seconds = _START_MOST_SECONDS
        began = time.monotonic()
        try:
            self.servers.swap_in()
        except ServerDidNotStart as failed:
            self.failure = failed
        return time.monotonic() - began

    def logged(self) -> str:
        return self.home.log_path.read_text(encoding="utf-8", errors="replace")

    with context("that beats at once but answers its ping only after the first wait, as a server loading on a busy machine does"):
        with it("should be waited for past the first wait while its heartbeat is fresh"):
            took = self.started(_ANSWERS_AFTER_SECONDS)
            expect(took).to(be_above(_START_SECONDS))

        with it("should be swapped in behind the door once it answers"):
            self.started(_ANSWERS_AFTER_SECONDS)
            expect(self.lane.front_door.back.ping()).to(have_key("ok"))

    with context("that beats but never answers its ping"):
        with it("should be given up on once the most a fresh heartbeat is waited for has passed"):
            took = self.started(-1)
            expect(took).to(be_above(_START_MOST_SECONDS - 0.5))

        with it("should be reported by its pid and private port, with its heartbeat fresh, not by the lane's address"):
            self.started(-1)
            expect(str(self.failure)).to(contain("did not answer a ping on its private port", "though its heartbeat was fresh"))
            expect(str(self.failure)).not_to(contain(f"http://127.0.0.1:{_LANE_PORT}/mcp"))

        with it("should say in the lane's log that it was stopped, and why"):
            self.started(-1)
            expect(self.logged()).to(contain(f"stopping the cdd server started behind the front door on port {_LANE_PORT} as pid", "it did not answer a ping on its private port"))

        with it("should keep the log's line that it was started, which its own output, written beside it, used to write over"):
            self.started(-1)
            expect(self.logged()).to(contain("started a cdd server behind the front door as pid", "slow server, pid"))

        with it("should leave the door forwarding to no new server"):
            self.started(-1)
            expect(self.lane.front_door.back).to(be_none)

    with context("that never writes its heartbeat"):
        with it("should be given up on after the first wait, not the most a fresh heartbeat is waited for"):
            took = self.started(-1, beats=False)
            expect(took).to(be_below(_START_MOST_SECONDS - 2))

        with it("should be reported as never having written its heartbeat"):
            self.started(-1, beats=False)
            expect(str(self.failure)).to(contain("never wrote its heartbeat"))
