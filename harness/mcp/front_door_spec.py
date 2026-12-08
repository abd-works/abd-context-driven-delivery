"""How a lane's front door tells a busy cdd server from a dead one: by the heartbeat the server writes, and only past a
stale heartbeat by a ping. The server's process is this process and its ping is faked to go unanswered, so the spec
starts no server and opens no socket; front_door_heavy_spec.py pings a real closed port."""
import json
import os
import shutil
import tempfile
import time
from pathlib import Path

from expects import be_false, be_none, be_true, expect
from mamba import after, before, context, description, it

from harness.mcp.front_door import HEARTBEAT_STALE_SECONDS, BackServer, Heartbeat


class _Unanswering(BackServer):
    """A server behind the front door whose ping goes unanswered, as a closed port's would, without the seconds a real
    refused connection takes on Windows."""

    def ping(self, seconds: float = 0) -> None:
        return None


def _written(heartbeat: Heartbeat, seconds_ago: float) -> None:
    heartbeat.path.write_text(json.dumps({"pid": os.getpid(), "port": 1, "at": time.time() - seconds_ago}), encoding="utf-8")


with description("a cdd server's heartbeat") as self:
    with before.each:
        self.folder = Path(tempfile.mkdtemp(prefix="cdd-heartbeat-"))
        self.heartbeat = Heartbeat(self.folder / "server.json")

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that the server never wrote"):
        with it("should have no age"):
            expect(self.heartbeat.age).to(be_none)

        with it("should not be fresh"):
            expect(self.heartbeat.is_fresh).to(be_false)

    with context("written a moment ago"):
        with it("should be fresh"):
            _written(self.heartbeat, 1)
            expect(self.heartbeat.is_fresh).to(be_true)

    with context("written longer ago than a busy server ever leaves it"):
        with it("should be stale"):
            _written(self.heartbeat, HEARTBEAT_STALE_SECONDS + 1)
            expect(self.heartbeat.is_fresh).to(be_false)


with description("a cdd server behind the front door") as self:
    with before.each:
        self.folder = Path(tempfile.mkdtemp(prefix="cdd-heartbeat-"))
        self.heartbeat_path = self.folder / "server.json"

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that answers no ping while its heartbeat is fresh, as a server busy on a long call"):
        with it("should not be taken for dead"):
            _written(Heartbeat(self.heartbeat_path), 1)
            expect(_Unanswering(1, os.getpid(), self.heartbeat_path).is_dead).to(be_false)

    with context("that answers no ping and whose heartbeat is stale"):
        with it("should be taken for dead"):
            _written(Heartbeat(self.heartbeat_path), HEARTBEAT_STALE_SECONDS + 1)
            expect(_Unanswering(1, os.getpid(), self.heartbeat_path).is_dead).to(be_true)

    with context("whose process has ended, however fresh its heartbeat"):
        with it("should be taken for dead"):
            _written(Heartbeat(self.heartbeat_path), 1)
            expect(_Unanswering(1, 0, self.heartbeat_path).is_dead).to(be_true)
