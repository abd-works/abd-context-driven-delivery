"""cdd.restart when the lane's front door runs an older copy of its own code than the lane's folder holds.

An install copies the front door's code into the lane's folder, and on a lane serving a checkout from disk it restarts
nothing; cdd.restart then swapped only the server behind the door, and the door kept running its old code, which reopened
every session at the swap (card fe762bc7ebbd). The front door and the servers are doubles here, so this spec starts and
stops no process and opens no socket."""
import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.mcp.cdd_home import CddHome
from harness.mcp.front_door import BackServer, FrontDoorScript
from harness.mcp.lane_front_door import FrontDoorStatus
from harness.mcp.mcp_address import McpAddress
from harness.mcp.mcp_daemon import McpDaemon
from harness.mcp.mcp_daemon_doubles import NoFrontDoor, PortStub
from harness.mcp.servers_behind import ServersBehind
from harness.process.capped_log_file import CappedLogFile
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
        self.front_door_runs_older_code = runs_older_code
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
                expect(logged).to(equal([f"the front door on port {PORT} was not started again on its new code: the new front door did not answer"]))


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
        with it("should not be taken for one running older code"):
            expect(self.lane_with(_FrontDoor(self.current, [])).front_door_runs_older_code).to(equal(False))

    with context("running another copy, as after an install copied a new one"):
        with it("should be taken for one running older code"):
            expect(self.lane_with(_FrontDoor("an older hash", [])).front_door_runs_older_code).to(equal(True))

    with context("that does not answer"):
        with it("should not be taken for one running older code, since there is none to start again"):
            expect(self.lane_with(NoFrontDoor()).front_door_runs_older_code).to(equal(False))
