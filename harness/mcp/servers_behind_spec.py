"""cdd.restart when the lane's front door runs an older copy of its own code than the lane's folder holds.

An install copies the front door's code into the lane's folder, and on a lane serving a checkout from disk it restarts
nothing; cdd.restart then swapped only the server behind the door, and the door kept running its old code, which reopened
every session at the swap (card fe762bc7ebbd). The front door and the servers are doubles here, so this spec starts and
stops no process and opens no socket.

Also a lane whose server runs other code than its home names, as the dev lane's did for a day (issue 250)."""
import json
import os
import shutil
import time
from pathlib import Path
from unittest.mock import patch

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.mcp.cdd_home import CddHome
from harness.mcp.front_door import BackServer, FrontDoorScript
from harness.mcp.lane_front_door import FrontDoorRefused, FrontDoorStatus
from harness.mcp.mcp_address import McpAddress
from harness.mcp.mcp_daemon import McpDaemon
from harness.mcp.mcp_daemon_doubles import NoFrontDoor, PortStub
from harness.mcp.servers_behind import ServersBehind
from harness.process.capped_log_file import CappedLogFile
from harness.process.lock_file import LockFile
from harness.process.process_priority import ProcessPriority
from harness.process.server_daemon import ServerDidNotStart
from space.session.spec_support.spec_folders import SPEC_FOLDERS

PORT = 47998
THIS_SERVER = BackServer(50001, 101, Path("this.json"))
NEW_SERVER = BackServer(50002, 102, Path("new.json"))


class _FrontDoor:
    """A lane's front door that says which version of its code it runs, and records each swap in the lane's story."""

    def __init__(self, version: str, story: list[str]) -> None:
        self.version = version
        self.back: BackServer | None = THIS_SERVER
        self._story = story

    def status(self) -> FrontDoorStatus:
        return FrontDoorStatus(1, self.version, self.back, "", "", 0.0, 0)

    def swap(self, back: BackServer) -> BackServer | None:
        self._story.append(f"door {self.version} swapped to {back.port}")
        previous, self.back = self.back, back
        return previous


class _Lane:
    """The lane a *ServersBehind* belongs to: its home, its log and port, its front door, and whether that door runs
    older code; renewing the door starts it again on the new code, or fails as a door that does not start does."""

    def __init__(self, home: CddHome, door: _FrontDoor, runs_older_code: bool, renewal_fails: bool = False) -> None:
        self.home = home
        self.log = CappedLogFile(home.log_path)
        self.port = PORT
        self.front_door = door
        self.front_door_renewal_reason = "its front door runs older code" if runs_older_code else ""
        self.story = door._story
        self._renewal_fails = renewal_fails

    def renew_front_door(self) -> None:
        if self._renewal_fails:
            raise OSError("the new front door did not answer")
        self.story.append("door renewed")
        self.front_door.version = "new"


class _ServersStartedAtOnce(ServersBehind):
    """The servers behind the door, where the server a restart starts answers at once and the server retired is only
    recorded, since the real one ends the process it runs in."""

    def __init__(self, lane: _Lane) -> None:
        super().__init__(lane)
        self.answer_passed_on_seconds = 0.0

    def _started(self) -> BackServer:
        return NEW_SERVER

    def _retire_this_process(self, previous: BackServer) -> None:
        self._daemon.story.append(f"retired {previous.port}")


def _restarted(lane: _Lane) -> BackServer:
    servers = _ServersStartedAtOnce(lane)
    started = servers.swap_in_for_this_server()
    servers.restart_answered()
    if servers.retiring is not None:
        servers.retiring.join(5)
    return started


# How long a spec watches a front door to start again that is still waiting for the restart's answer.
_WATCHED_SECONDS = 0.05


with description("cdd.restart asked of the server behind a lane's front door") as self:
    with before.each:
        self.home = CddHome(SPEC_FOLDERS.made(prefix="home-"))
        self.story: list[str] = []

    with after.each:
        shutil.rmtree(self.home.folder, ignore_errors=True)

    with context("whose front door runs the code the lane's folder holds"):
        with it("should swap the new server in on that door, then retire this server"):
            _restarted(_Lane(self.home, _FrontDoor("same", self.story), runs_older_code=False))
            expect(self.story).to(equal([f"door same swapped to {NEW_SERVER.port}", f"retired {THIS_SERVER.port}"]))

    with context("whose front door runs an older copy of its code"):
        with it("should start the door again on the new code before the new server is swapped in, so the old door never swaps"):
            _restarted(_Lane(self.home, _FrontDoor("old", self.story), runs_older_code=True))
            expect(self.story).to(equal(["door renewed", f"door new swapped to {NEW_SERVER.port}", f"retired {THIS_SERVER.port}"]))

        with it("should leave the door running until the restart is answered, so the chat that asked hears the answer"):
            lane = _Lane(self.home, _FrontDoor("old", self.story), runs_older_code=True)
            servers = _ServersStartedAtOnce(lane)
            servers.swap_in_for_this_server()
            servers.retiring.join(_WATCHED_SECONDS)
            told_before_answer = list(self.story)
            servers.restart_answered()
            servers.retiring.join(5)
            expect(told_before_answer).to(equal([]))

        with it("should answer the restart with the new server"):
            started = _restarted(_Lane(self.home, _FrontDoor("old", self.story), runs_older_code=True))
            expect(started).to(equal(NEW_SERVER))

        with context("that does not start again"):
            with it("should swap the new server in on the door that answers, so the lane serves the new code anyway"):
                _restarted(_Lane(self.home, _FrontDoor("old", self.story), runs_older_code=True, renewal_fails=True))
                expect(self.story).to(equal([f"door old swapped to {NEW_SERVER.port}", f"retired {THIS_SERVER.port}"]))

            with it("should say in the lane's log that the door was not started again, and why"):
                _restarted(_Lane(self.home, _FrontDoor("old", self.story), runs_older_code=True, renewal_fails=True))
                logged = [line.split(" ", 1)[1] for line in self.home.log_path.read_text(encoding="utf-8").splitlines()]
                expect(logged).to(equal([f"the front door on port {PORT} was not started again: the new front door did not answer"]))


with description("a lane's front door") as self:
    with before.each:
        self.home = CddHome(SPEC_FOLDERS.made(prefix="home-"))
        self.home.folder.mkdir(parents=True, exist_ok=True)
        self.home.front_door_script.write_text("# the front door's code as the lane's folder holds it\n", encoding="utf-8")
        self.current = FrontDoorScript(self.home.front_door_script).version

    with after.each:
        shutil.rmtree(self.home.folder, ignore_errors=True)

    def lane_with(self, door) -> McpDaemon:
        return McpDaemon(self.home, McpAddress(PORT), PortStub(PORT, None), door)

    with context("running the copy of its code the lane's folder holds"):
        with it("should give no reason to start it again"):
            expect(self.lane_with(_FrontDoor(self.current, [])).front_door_renewal_reason).to(equal(""))

        # One an earlier CDD started came last for the processor, disk and memory, as the server behind it did (2026-12-15).
        with context("below the priority of other programs"):
            with it("should be started again for that"):
                with patch.object(ProcessPriority, "of", lambda _pid: ProcessPriority(0x4000, 1, 2)):
                    expect(self.lane_with(_FrontDoor(self.current, [])).front_door_renewal_reason).to(equal("its front door runs below normal priority"))

    with context("running another copy, as after an install copied a new one"):
        with it("should be started again for running older code"):
            expect(self.lane_with(_FrontDoor("an older hash", [])).front_door_renewal_reason).to(equal("its front door runs older code"))

    with context("that does not answer"):
        with it("should give no reason, since there is none to start again"):
            expect(self.lane_with(NoFrontDoor()).front_door_renewal_reason).to(equal(""))


_OLD_CODE = "runtime-659072877b3d"
_NEW_CODE = "runtime-a2de3baad680"
# Older than the moment a runtime record is left to the pin that wrote it, which restarts the server itself.
_WRITTEN_A_WHILE_AGO_SECONDS = 3600


class _LiveServer(BackServer):
    """A server behind the door whose heartbeat is fresh, whatever the spec's own machine runs."""

    @property
    def is_dead(self) -> bool:
        return False


class _DoorServing:
    """A lane's front door, its live server running the code in source; it swaps to each new server, which runs the
    code the lane's home names, or refuses."""

    def __init__(self, home: CddHome, source: str, refuses: bool = False) -> None:
        self._home = home
        self._source = source
        self._refuses = refuses
        self.swaps = 0

    def status(self) -> FrontDoorStatus:
        return FrontDoorStatus(1, "same", _LiveServer(50001, 101, Path("this.json")), self._source, "", 0.0, 0)

    def swap(self, back: BackServer) -> BackServer | None:
        self.swaps += 1
        if self._refuses:
            raise FrontDoorRefused(PORT, f"swap to {back}", "it does not answer")
        self._source = str(self._home.source)
        return None


class _StartedServers(ServersBehind):
    """The servers behind the door, where a new server answers at once, or fails to start, and a stopped one is only
    recorded."""

    def __init__(self, daemon: McpDaemon, starts: bool = True) -> None:
        super().__init__(daemon)
        self.starts = starts
        self.started = 0
        self.stopped: list[int] = []

    def _started(self) -> BackServer:
        self.started += 1
        if not self.starts:
            raise ServerDidNotStart(self._daemon, "the new server never wrote its heartbeat", "its last line")
        return NEW_SERVER

    def _stopped(self, server: BackServer, reason: str) -> None:
        self.stopped.append(server.port)


with description("a lane whose home names the code its server is to run") as self:
    with before.each:
        self.home = CddHome(SPEC_FOLDERS.made(prefix="home-"))
        for build in (_OLD_CODE, _NEW_CODE):
            (self.home.folder / build).mkdir(parents=True)
        self.names(_NEW_CODE)

    with after.each:
        shutil.rmtree(self.home.folder, ignore_errors=True)

    def names(self, build: str, mode: str = "pinned", written_seconds_ago: float = _WRITTEN_A_WHILE_AGO_SECONDS) -> None:
        record = {"source": str(self.home.folder / build), "mode": mode, "worktree": "C:/dev/feature"}
        self.home.runtime_record.write_text(json.dumps(record), encoding="utf-8")
        written = time.time() - written_seconds_ago
        os.utime(self.home.runtime_record, (written, written))

    def lane_running(self, build: str, starts: bool = True, refuses: bool = False) -> _StartedServers:
        self.door = _DoorServing(self.home, str(self.home.folder / build), refuses)
        daemon = McpDaemon(self.home, McpAddress(PORT), PortStub(PORT, None), self.door)
        daemon.servers = _StartedServers(daemon, starts)
        return daemon.servers

    def logged(self) -> str:
        return self.home.log_path.read_text(encoding="utf-8") if self.home.log_path.is_file() else ""

    with context("with its server on other code, as after a pin whose restart never came"):
        with it("should have its server restarted on the named code at the next start"):
            servers = self.lane_running(_OLD_CODE)
            servers.ensure()
            expect(self.door.status().source).to(equal(str(self.home.folder / _NEW_CODE)))

        with it("should say in its log which code ran and which was named"):
            self.lane_running(_OLD_CODE).ensure()
            expect(self.logged()).to(contain(f"still runs the code in {self.home.folder / _OLD_CODE}, not the code in {self.home.folder / _NEW_CODE}"))

        with it("should be left alone while another start holds it"):
            servers = self.lane_running(_OLD_CODE)
            other = LockFile(self.home.folder / "server-start.lock", 0)
            other.claim()
            servers.ensure()
            other.release()
            expect(servers.started).to(equal(0))

        with it("should be left alone by code a call runs inside that server, which the restart would end"):
            servers = self.lane_running(_OLD_CODE)
            self.home.state_file.write({"pid": os.getpid()})
            servers.ensure()
            expect(servers.started).to(equal(0))

    with context("named a moment ago by a pin that restarts the server itself"):
        with it("should not be restarted by a start as well"):
            self.names(_NEW_CODE, written_seconds_ago=0)
            servers = self.lane_running(_OLD_CODE)
            servers.ensure()
            expect(servers.started).to(equal(0))

    with context("with its server on other code, whose restart does not finish"):
        with before.each:
            self.servers = self.lane_running(_OLD_CODE, starts=False)
            self.servers.ensure()

        with it("should say in its log that the server was not restarted, what still runs, and why"):
            expect(self.logged()).to(contain("was not restarted on the code in", f"its server still runs the code in {self.home.folder / _OLD_CODE}",
                                             "the new server never wrote its heartbeat"))

        with it("should not be tried again by later starts"):
            self.servers.ensure()
            expect(self.servers.started).to(equal(1))

        with it("should tell whoever asks how it runs that its restart failed, why, and how to ask for another"):
            expect(self.servers.shortfall).to(contain("failed: the new server never wrote its heartbeat; to restart it, run", "--pin-runtime` in C:", "feature"))

        with it("should be tried again once the home names the code anew"):
            self.names(_NEW_CODE, written_seconds_ago=_WRITTEN_A_WHILE_AGO_SECONDS - 60)
            self.servers.ensure()
            expect(self.servers.started).to(equal(2))

        with it("should be tried again when a pin or an install asks"):
            self.servers.starts = True
            self.servers.restart()
            expect(self.servers.shortfall).to(equal(""))

    with context("naming the checkout its server runs from disk, restarted to read what was edited there"):
        with it("should tell the one that asked, when the new server does not start, that the edits are not served"):
            servers = self.lane_running(_NEW_CODE, starts=False)
            expect(servers.restart).to(raise_error(ServerDidNotStart, contain("its server still runs the code it started with")))

    with context("whose start was ended before its restart finished"):
        with it("should be told as a restart that did not finish, and not tried again"):
            servers = self.lane_running(_OLD_CODE)
            servers._named_code.begin_restart()
            servers.ensure()
            expect((servers.started, "did not finish" in servers.shortfall)).to(equal((0, True)))

    with context("restarted as a pin asks, whose new server does not start"):
        with it("should tell the pin that the new code is not served, and which code still runs"):
            servers = self.lane_running(_OLD_CODE, starts=False)
            expect(servers.restart).to(raise_error(ServerDidNotStart, contain("was not restarted on the code in", _NEW_CODE, "still runs the code in", _OLD_CODE)))

    with context("whose front door does not swap to the new server"):
        with before.each:
            self.servers = self.lane_running(_OLD_CODE, refuses=True)

        with it("should tell the pin so, as of any restart that fails"):
            expect(self.servers.restart).to(raise_error(ServerDidNotStart, contain("refused to swap to")))

        with it("should stop the new server, which nothing would ever call"):
            try:
                self.servers.restart()
            except ServerDidNotStart:
                pass
            expect(self.servers.stopped).to(equal([NEW_SERVER.port]))

    with context("with its server on the named code"):
        with it("should be left alone"):
            servers = self.lane_running(_NEW_CODE)
            servers.ensure()
            expect((servers.started, servers.shortfall)).to(equal((0, "")))

    with context("naming a checkout served from disk, edited since its server started"):
        with it("should be left alone, since its server runs that checkout"):
            self.names(_NEW_CODE, mode="checkout")
            (self.home.folder / _NEW_CODE / "edited.py").write_text("edited = True\n", encoding="utf-8")
            servers = self.lane_running(_NEW_CODE)
            servers.ensure()
            expect(servers.started).to(equal(0))

    with context("that names no code, as once its served feature is gone"):
        with it("should be left alone"):
            servers = self.lane_running(_OLD_CODE)
            self.home.runtime_record.unlink()
            servers.ensure()
            expect(servers.started).to(equal(0))
