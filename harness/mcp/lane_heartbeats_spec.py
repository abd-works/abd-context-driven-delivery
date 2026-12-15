"""The heartbeats folder of a lane's home, where each cdd server behind the front door writes its heartbeat and the pid
file of its start. A server stopped from outside, as a restart on Windows stops one, leaves both, and ~/.cdd/heartbeats
held 156 such files on 2026-12-13 (card eb3ecfb2cd64), so a starting server removes those of servers that have ended.

The folder is a throwaway one, and a server's process is this spec's own (alive) or an id no process has (ended)."""
import json
import os
import shutil
import time
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.mcp.lane_heartbeats import LaneHeartbeats
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# No process runs with an id this large, so a file naming it is one a server wrote before it ended.
_ENDED = 999_999_999
_HOUR_AND_MORE_AGO = time.time() - 2 * 60 * 60


def _beat(folder: Path, name: str, pid: int, source: str = "C:/dev/served") -> None:
    (folder / f"{name}.json").write_text(json.dumps({"pid": pid, "port": 1, "source": source, "commit": "", "at": 0}), encoding="utf-8")


def _pid_file(folder: Path, name: str, pid: int) -> None:
    (folder / f"{name}.pid").write_text(json.dumps({"name": "cdd server", "pid": pid, "started_at": None}), encoding="utf-8")


def _left(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.iterdir())


with description("the heartbeats of a lane's cdd servers") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="heartbeats-"))
        self.heartbeats = LaneHeartbeats(self.folder)
        _beat(self.folder, "live", os.getpid(), "C:/dev/live")
        _pid_file(self.folder, "live", os.getpid())
        _beat(self.folder, "ended", _ENDED, "C:/dev/ended")
        _pid_file(self.folder, "ended", _ENDED)
        (self.folder / "ended.json.writing").write_text("", encoding="utf-8")

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should name the checkout each live server runs"):
        expect(self.heartbeats.live_sources()).to(equal(["C:/dev/live"]))

    with context("whose ended servers' files are removed"):
        with before.each:
            self.removed = self.heartbeats.remove_ended()

        with it("should answer how many ended servers' files it removed"):
            expect(self.removed).to(equal(1))

        with it("should remove the ended server's heartbeat, its pid file and its half-written heartbeat"):
            expect(_left(self.folder)).to(equal(["live.json", "live.pid"]))

    with context("with a heartbeat naming an ended process beside a pid file naming a live one"):
        with it("should keep both, since the server's process still runs"):
            _beat(self.folder, "starting", _ENDED)
            _pid_file(self.folder, "starting", os.getpid())
            self.heartbeats.remove_ended()
            expect([name for name in _left(self.folder) if name.startswith("starting")]).to(equal(["starting.json", "starting.pid"]))

    with context("with a pid file whose heartbeat was never written"):
        with it("should remove it once its process has ended"):
            _pid_file(self.folder, "never-beat", _ENDED)
            self.heartbeats.remove_ended()
            expect([name for name in _left(self.folder) if name.startswith("never-beat")]).to(equal([]))

    with context("with a pid file that cannot be read beside a heartbeat naming an ended process"):
        with it("should keep both, since which process the server started cannot be told"):
            _beat(self.folder, "unreadable", _ENDED)
            (self.folder / "unreadable.pid").write_text("{not json", encoding="utf-8")
            self.heartbeats.remove_ended()
            expect([name for name in _left(self.folder) if name.startswith("unreadable")]).to(equal(["unreadable.json", "unreadable.pid"]))

    with context("with a half-written heartbeat that names no process"):
        with before.each:
            self.unnamed = self.folder / "unnamed.json.writing"
            self.unnamed.write_text("", encoding="utf-8")

        with it("should keep it while a server could still be starting"):
            self.heartbeats.remove_ended()
            expect(self.unnamed.exists()).to(equal(True))

        with it("should remove it once it is over an hour old"):
            os.utime(self.unnamed, (_HOUR_AND_MORE_AGO, _HOUR_AND_MORE_AGO))
            self.heartbeats.remove_ended()
            expect(self.unnamed.exists()).to(equal(False))

    with context("that is not there"):
        with it("should remove nothing"):
            expect(LaneHeartbeats(self.folder / "missing").remove_ended()).to(equal(0))
