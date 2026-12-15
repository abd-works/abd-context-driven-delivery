"""A lane's front door swapping away from a hung cdd server ends its process (card b11a00a8e062): the door had judged the
server pid 20808 dead, its heartbeat stale and no ping answered, swapped to a new one and left 20808 running, holding a
chat's chat.json open for 11 minutes. Heavy: the hung server is a real process of its own, which listens on no port and
writes no heartbeat, so its ping meets a real closed port."""

import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

from expects import be_false, contain, expect
from mamba import after, before, description, it

from harness.mcp.front_door import HEARTBEAT_STALE_SECONDS, STATE_FILE, BackServer, FrontDoor
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# How long the hung server's process may take to end once the door has ended it.
_ENDED_SECONDS = 10.0


class _Answering(BackServer):
    """The new server behind the door, which answers its ping without a socket."""

    def ping(self, seconds: float = 0) -> dict:
        return {"ok": True, "tools_version": "1"}


def _closed_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


with description("a front door swapping away from a hung cdd server, a real process of its own") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="hung-server-"))
        self.hung = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
        heartbeat = self.folder / "hung.json"
        heartbeat.write_text(json.dumps({"pid": self.hung.pid, "port": 1, "at": time.time() - HEARTBEAT_STALE_SECONDS - 1}), encoding="utf-8")
        old = BackServer(_closed_port(), self.hung.pid, heartbeat)
        (self.folder / STATE_FILE).write_text(json.dumps({"back": old.as_data}), encoding="utf-8")
        door = FrontDoor(self.folder, 0)
        door._state.back = old
        door.swap(_Answering(_closed_port(), os.getpid(), self.folder / "new.json"))
        deadline = time.monotonic() + _ENDED_SECONDS
        while self.hung.poll() is None and time.monotonic() < deadline:
            time.sleep(0.1)

    with after.all:
        if self.hung.poll() is None:
            self.hung.kill()
        self.hung.wait()
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should end the hung server's process"):
        expect(self.hung.poll() is None).to(be_false)

    with it("should say in the lane's log that it ended it"):
        expect((self.folder / "server.log").read_text(encoding="utf-8")).to(contain(f"ended the process of the cdd server, pid {self.hung.pid}"))
