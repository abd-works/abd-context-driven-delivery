"""How a lane's front door tells a busy cdd server from a dead one: by the heartbeat the server writes, and only past a
stale heartbeat by a ping. The server's process is this process and its ping is faked to go unanswered, so the spec
starts no server and opens no socket; front_door_heavy_spec.py pings a real closed port."""
import json
import os
import shutil
import time
from pathlib import Path

from expects import be_false, be_none, be_true, contain, equal, expect
from mamba import after, before, context, description, it

from harness.mcp.front_door import HEARTBEAT_STALE_SECONDS, STATE_FILE, BackServer, FaultFile, FrontDoor, Heartbeat, _SessionRecord
from space.session.spec_support.spec_folders import SPEC_FOLDERS


class _Unanswering(BackServer):
    """A server behind the front door whose ping goes unanswered, as a closed port's would, without the seconds a real
    refused connection takes on Windows."""

    def ping(self, seconds: float = 0) -> None:
        return None


def _written(heartbeat: Heartbeat, seconds_ago: float) -> None:
    heartbeat.path.write_text(json.dumps({"pid": os.getpid(), "port": 1, "at": time.time() - seconds_ago}), encoding="utf-8")


with description("a cdd server's heartbeat") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="heartbeat-"))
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
        self.folder = Path(SPEC_FOLDERS.made(prefix="heartbeat-"))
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


# Card b5f1327aa861, fix-plan step 11: the server died twice and the front door only said it "is dead"; nothing named
# its exit code or a Python fault. A server writes its faults to the lane's fault file under a line naming its pid.
with description("the lane's fault file, which each cdd server writes its Python fault to as it dies") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="faults-"))
        self.faults = FaultFile(self.folder / "server-faults.log")

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that no server wrote"):
        with it("should hold no fault of a server"):
            expect(self.faults.fault_of(41)).to(equal(""))

    with context("in which a server wrote a fault after a later server started"):
        with before.each:
            self.faults.path.write_text(
                f"{FaultFile.opening(41)}\nFatal Python error: Segmentation fault\n\nCurrent thread 0x1 (most recent call first):\n  File \"graph.py\", line 9 in build\n"
                f"{FaultFile.opening(42)}\n",
                encoding="utf-8",
            )

        with it("should hold that server's fault"):
            expect(self.faults.fault_of(41)).to(equal('Fatal Python error: Segmentation fault\n\nCurrent thread 0x1 (most recent call first):\n  File "graph.py", line 9 in build'))

        with it("should hold no fault of the later server"):
            expect(self.faults.fault_of(42)).to(equal(""))


with description("a dead cdd server, as the front door says why it died") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="faults-"))
        self.faults = FaultFile(self.folder / "server-faults.log")

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("whose process this front door never saw end"):
        with it("should say its exit code is unknown and that it wrote no fault"):
            expect(BackServer(1, 0, self.folder / "server.json").death(self.faults)).to(equal("its exit code is unknown; it wrote no Python fault"))

    with context("that wrote a fault"):
        with it("should name the fault"):
            self.faults.path.write_text(f"{FaultFile.opening(0)}\nFatal Python error: Aborted\n", encoding="utf-8")
            expect(BackServer(1, 0, self.folder / "server.json").death(self.faults)).to(equal("its exit code is unknown; its Python fault:\nFatal Python error: Aborted"))


# Card cc4c9a772047: a swap opened every session the front door kept, hundreds, on the new server while every call
# waited, most of a minute, so calls made during a swap failed; and the server/discover probe Claude Code sends first
# was kept as a session's initialize, which the new server refused with "Missing session ID" at every swap.
_INITIALIZE = json.dumps({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "claude-code", "version": "2"}}})
_DISCOVER_PROBE = json.dumps({"jsonrpc": "2.0", "id": "server-discover-probe-1", "method": "server/discover", "params": {}})
# How many sessions the front door keeps in the example: as many as a lane kept after a few days.
_SESSIONS_KEPT = 300


class _Opening(BackServer):
    """A server behind the front door that answers its ping and opens each session it is sent, counting them, without a
    socket."""

    def __init__(self, port: int, heartbeat: Path) -> None:
        super().__init__(port, os.getpid(), heartbeat)
        self.opened: list[str] = []

    def ping(self, seconds: float = 0) -> dict:
        return {"ok": True, "tools_version": "1"}

    def _opened(self, record: _SessionRecord) -> str:
        self.opened.append(record.initialize_sent)
        return f"{self.port}-session-{len(self.opened)}"


def _door_keeping(folder: Path, back: BackServer, sessions: int) -> FrontDoor:
    """A front door forwarding to back, keeping as many chat sessions, each opened with an initialize."""
    kept = {f"chat-session-{number}": {"initialize": _INITIALIZE, "headers": {}} for number in range(sessions)}
    (folder / STATE_FILE).write_text(json.dumps({"back": back.as_data, "sessions": kept}), encoding="utf-8")
    door = FrontDoor(folder, 0)
    # The server it forwards to is back itself, whose ping answers at once, not one read back from its state.
    door._state.back = back
    return door


with description("a chat's request that opens a session on the cdd server, as the front door keeps it") as self:
    with context("that is an initialize"):
        with it("should be kept, to open the session again on the next server"):
            expect(_SessionRecord.of_opening(_INITIALIZE.encode(), {}).initialize_sent).to(equal(_INITIALIZE))

    with context("that is the server/discover probe Claude Code sends before its initialize"):
        with it("should not be kept"):
            expect(_SessionRecord.of_opening(_DISCOVER_PROBE.encode(), {})).to(be_none)

    with context("kept from a server/discover probe before such probes were left out"):
        with it("should open the session again with an initialize of the front door's own"):
            expect(json.loads(_SessionRecord(_DISCOVER_PROBE, {}).initialize_sent)["method"]).to(equal("initialize"))


with description("a front door keeping many chats' sessions, swapping to a new cdd server") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="front-door-"))
        self.old = _Opening(1, self.folder / "old.json")
        self.new = _Opening(2, self.folder / "new.json")
        self.door = _door_keeping(self.folder, self.old, _SESSIONS_KEPT)
        self.door.swap(self.new)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should open none of them on the new server while calls wait"):
        expect(self.new.opened).to(equal([]))

    with context("that a chat then names in a call, and in its notification stream"):
        with before.each:
            self.named = [self.door._back_session("chat-session-7", self.new, {}) for _ in range(2)]

        with it("should open that session on the new server once, with the chat's initialize"):
            expect(self.new.opened).to(equal([_INITIALIZE]))

        with it("should name it by the id the new server gave it each time"):
            expect(self.named).to(equal(["2-session-1", "2-session-1"]))


# Card b11a00a8e062: the front door judged the server pid 20808 dead (its heartbeat stale, no ping answered), started
# another and swapped to it, but left 20808 running: hung, it kept a chat's chat.json open for 11 minutes, so every
# check-in of that chat on the new server waited on it. A server it judged dead whose process still runs is ended once
# the door has taken its place; a server that is only being restarted is left to finish its calls and stop.
class _Hung(_Opening):
    """A server behind the front door whose process still runs but answers no ping, its heartbeat as old as written;
    ending it is counted, never done, since its process is this one."""

    def __init__(self, port: int, heartbeat: Path) -> None:
        super().__init__(port, heartbeat)
        self.ended = 0

    def ping(self, seconds: float = 0) -> None:
        return None

    def end(self) -> bool:
        self.ended += 1
        return True


class _Healthy(_Hung):
    """A server behind the front door that answers its ping, as one being restarted does; ending it is counted."""

    def ping(self, seconds: float = 0) -> dict:
        return {"ok": True, "tools_version": "1"}


class _ReplacingDoor(FrontDoor):
    """A front door that counts each server it would replace as dead, without running the connect script."""

    def __init__(self, home: Path, port: int) -> None:
        super().__init__(home, port)
        self.replaced: list[BackServer | None] = []

    def _replace_when_dead(self, back: BackServer | None) -> None:
        self.replaced.append(back)


with description("a front door swapping away from a cdd server") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="front-door-"))
        self.new = _Opening(2, self.folder / "new.json")

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that it judged dead while its process still runs, as a hung server"):
        with before.each:
            self.old = _Hung(1, self.folder / "old.json")
            _written(self.old.heartbeat, HEARTBEAT_STALE_SECONDS + 1)
            _door_keeping(self.folder, self.old, 0).swap(self.new)

        with it("should end that server's process"):
            expect(self.old.ended).to(equal(1))

        with it("should say in the lane's log that it ended it"):
            expect((self.folder / "server.log").read_text(encoding="utf-8")).to(contain("ended the process of the cdd server, pid"))

    with context("that answers, as a server being restarted"):
        with before.each:
            self.old = _Healthy(1, self.folder / "old.json")
            _written(self.old.heartbeat, 1)
            _door_keeping(self.folder, self.old, 0).swap(self.new)

        with it("should leave it to finish its calls and stop"):
            expect(self.old.ended).to(equal(0))


with description("a front door whose request met a refused connection") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="front-door-"))
        self.door = _ReplacingDoor(self.folder, 0)
        self.behind = _Opening(2, self.folder / "new.json")
        self.door._state.back = self.behind

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("from a server it no longer forwards to, as one it swapped away from that has since ended"):
        with it("should forward to the server behind it, replacing nothing"):
            gone = BackServer(1, 0, self.folder / "old.json")
            expect([self.door._current(unreachable=gone), self.door.replaced]).to(equal([self.behind, []]))

