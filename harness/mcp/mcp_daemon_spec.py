"""Stopping the cdd server, including one that holds its port and never answers, such as a deadlocked one.

The server's address and its port are stubbed at the boundaries *McpDaemon* asks them through, so
this spec opens no socket and starts and stops no process. ``mcp_daemon_heavy_spec.py`` states the same behaviors
against a real closed port and a real port that never answers. The cdd server process says in its log when it answers
and when it ends, so a server that stopped answering and was started again can be traced (issue 112)."""
import json
import os
import shutil
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.mcp.cdd_home import CddHome
from harness.mcp.mcp_address import RESTART_WAIT_SECONDS, McpAddress
from harness.mcp.mcp_daemon import McpDaemon, ServedCheckout, ServingProcess
from harness.mcp.mcp_daemon_doubles import BusyAddress, NoFrontDoor, PortStub, RecordingProcess, SilentAddress, StartedProcess
from harness.process.left_behind_clearing import LeftBehindClearing, RemovedFolder
from harness.process.examples.outside_job_examples import CHAT_ENVIRONMENT, LauncherStub
from harness.process.launcher import LaunchedProcess
from harness.process.process_priority import ProcessPriority
from space.session.spec_support.spec_folders import SPEC_FOLDERS

PORT = 47999
SERVED = Path("C:/dev/served")
PRIVATE_PORT = 63426


def _lines_logged(home: CddHome) -> list[str]:
    """The lines written to the server's log, each without the time it starts with."""
    return [line.split(" ", 1)[1] for line in home.log_path.read_text(encoding="utf-8").splitlines()]


# No process runs with an id this large, so a heartbeat naming it is one a server wrote before it ended.
_ENDED_SERVER = 999_999_999
# How long the spec waits for the clearing's thread, which waits for nothing once its delay is none.
_THREAD_JOIN_SECONDS = 5


def _runtime_build_in(home: CddHome, commit: str, bytes_held: int) -> Path:
    """A runtime build folder in home, holding one file of bytes_held bytes."""
    folder = home.folder / f"runtime-{commit}"
    folder.mkdir(parents=True)
    (folder / "AGENTS.md").write_bytes(b"x" * bytes_held)
    return folder


def _heartbeat_in(home: CddHome, name: str, pid: int) -> Path:
    """The heartbeat a server of process pid wrote in home."""
    home.heartbeats.folder.mkdir(parents=True, exist_ok=True)
    beat = home.heartbeats.folder / f"{name}.json"
    beat.write_text(json.dumps({"pid": pid, "port": 1, "source": str(SERVED), "commit": "", "at": 0}), encoding="utf-8")
    return beat


def _held_folder() -> list[RemovedFolder]:
    raise OSError("a folder is held")


with description("the cdd server stopped") as self:
    with before.each:
        self.address = SilentAddress(PORT)
        self.home = CddHome(SPEC_FOLDERS.made(prefix="home-"))

    with after.each:
        shutil.rmtree(self.home.folder, ignore_errors=True)

    def daemon_with(self, holder: RecordingProcess | None, started: RecordingProcess | None) -> McpDaemon:
        self.port_stub = PortStub(PORT, holder)
        daemon = McpDaemon(self.home, self.address, self.port_stub, NoFrontDoor())
        daemon.process = StartedProcess(started)
        return daemon

    with context("that holds its port without answering"):
        with it("should stop the process it started"):
            hung = RecordingProcess()
            self.daemon_with(hung, hung).stop()
            expect(hung.stopped).to(equal(True))

    # connect.py --start stopped whatever held the lane's port, even another program's server (failure 15).
    with context("whose port another program holds"):
        with it("should stop nothing"):
            other = RecordingProcess()
            self.daemon_with(other, None).stop()
            expect(other.stopped).to(equal(False))


# A repin or an install restarts the server; a call it is answering, such as a validate, must not be cut off half way. A
# server from before its lane had a front door is stopped once its calls end, and the front door takes the port.
with description("the cdd server restarted, from before its lane had a front door") as self:
    with before.each:
        self.home = CddHome(SPEC_FOLDERS.made(prefix="home-"))

    with after.each:
        shutil.rmtree(self.home.folder, ignore_errors=True)

    def restarted_with(self, calls_left: int | None) -> None:
        self.address = BusyAddress(PORT, calls_left)
        McpDaemon(self.home, self.address, PortStub(PORT, None), NoFrontDoor()).restart()

    with context("that answers calls"):
        with it("should wait no longer than thirty seconds, since a restart held up longer means something is stuck"):
            expect(RESTART_WAIT_SECONDS).to(equal(30))

        with it("should first wait for its calls to end, for thirty seconds at most"):
            self.restarted_with(0)
            expect(self.address.waits_asked).to(equal([RESTART_WAIT_SECONDS]))

        with it("should log nothing more about calls that all ended"):
            self.restarted_with(0)
            expect([line for line in _lines_logged(self.home) if "calls still running" in line]).to(equal([]))

    with context("with calls still running after the wait"):
        with it("should say in its log how many it restarted on"):
            self.restarted_with(2)
            expect([line for line in _lines_logged(self.home) if "calls still running" in line]).to(equal([f"restarting the cdd server at {self.address.url}, pid 0, with 2 calls still running after {RESTART_WAIT_SECONDS} seconds"]))

    # A server from before it could be asked to wait answers the question with no count.
    with context("that cannot be asked to wait for its calls"):
        with it("should restart as before"):
            self.restarted_with(None)
            expect(self.address.waits_asked).to(equal([RESTART_WAIT_SECONDS]))


# The person's own Claude Code settings folder, the same for every chat, which the server reads.
_SETTINGS_FOLDER = {"CLAUDE_CONFIG_DIR": "C:/Users/dev/.claude"}


def _home_serving_a_checkout() -> CddHome:
    """A home whose lane serves an empty checkout of its own, as the server's start environment needs one."""
    home = CddHome(SPEC_FOLDERS.made(prefix="home-"))
    checkout = home.folder / "checkout"
    checkout.mkdir()
    (home.folder / "runtime.json").write_text(json.dumps({"source": str(checkout), "mode": "checkout"}), encoding="utf-8")
    return home


def _chat_variables_in(environment: dict[str, str]) -> list[str]:
    """The names of the starting chat's variables environment holds."""
    return [name for name in CHAT_ENVIRONMENT if name in environment]


# Every cdd server held the whole environment of the chat whose connect script started it, its messaging token and its
# account and organisation ids among it (card 370801940f61).
with description("the cdd server started from a chat") as self:
    with before.each:
        self.home = _home_serving_a_checkout()
        self.launcher = LauncherStub()
        with patch.dict(os.environ, {**CHAT_ENVIRONMENT, **_SETTINGS_FOLDER}):
            daemon = McpDaemon(self.home, SilentAddress(PORT), PortStub(PORT, None), NoFrontDoor())
            daemon.process = LaunchedProcess("the cdd server's front door", self.home.folder / "server.pid", self.launcher)
            daemon.spawn()
            self.front_door = self.launcher.started[-1][2]
            self.behind = daemon.server_environment

    with after.each:
        shutil.rmtree(self.home.folder, ignore_errors=True)

    with it("should start its front door with none of the chat's token, key or ids"):
        expect(_chat_variables_in(self.front_door)).to(equal([]))

    with it("should start its front door with the computer's own variables, such as its PATH"):
        expect(self.front_door["PATH"]).to(equal(os.environ["PATH"]))

    with it("should start its front door with the person's own Claude Code settings folder"):
        expect(self.front_door["CLAUDE_CONFIG_DIR"]).to(equal(_SETTINGS_FOLDER["CLAUDE_CONFIG_DIR"]))

    with it("should start a server behind the front door with none of the chat's token, key or ids"):
        expect(_chat_variables_in(self.behind)).to(equal([]))

    with it("should start a server behind the front door with the home it serves"):
        expect(self.behind["CDD_HOME"]).to(equal(str(self.home.folder)))


with description("the cdd server process") as self:
    with before.each:
        self.home = CddHome(SPEC_FOLDERS.made(prefix="home-"))
        self.serving = ServingProcess(self.home, McpAddress(PORT))
        self.serving.priority = ProcessPriority.normal()

    with after.each:
        shutil.rmtree(self.home.folder, ignore_errors=True)

    # On 2026-12-15 such a server stood still for 81 seconds on a busy machine, and its log did not say why.
    with context("that publishes its address, started below the priority of other programs"):
        with it("should log what it waits behind them for, and how to have it started at normal priority"):
            self.serving.priority = ProcessPriority(0x4000, 1, 2)
            self.serving.publish(SERVED, SimpleNamespace(getsockname=lambda: (McpAddress.HOST, PRIVATE_PORT)))
            expect(_lines_logged(self.home)[-1]).to(contain("for the processor, the disk, memory", "run the CDD install"))

    with context("that has published its address"):
        with before.each:
            # The listening socket the server claimed, which says only its private port.
            self.serving.publish(SERVED, SimpleNamespace(getsockname=lambda: (McpAddress.HOST, PRIVATE_PORT)))

        with it("should log that it answers, with its pid, its private port, the front door's port and the code it serves"):
            expect(_lines_logged(self.home)).to(equal([f"the cdd server, pid {os.getpid()}, answers on its private port {PRIVATE_PORT} behind "
                                                       f"the front door on port {PORT}, serving {SERVED}"]))

        with context("that has ended"):
            with before.each:
                self.serving.withdraw("its listener stopped")

            with it("should log that it ended, with its pid, its port and why"):
                expect(_lines_logged(self.home)[-1]).to(equal(f"the cdd server, pid {os.getpid()}, on port {PORT} ended: its listener stopped"))

    # Card f894abe55676: a spec run's server whose home the spec deleted as it stopped could not write that it ended, since
    # its log was pending deletion; the error ended the watching thread and the server ran on past its run, holding the
    # run's folder.
    with context("that belongs to a run whose process has ended, its home being deleted"):
        with before.each:
            self.ended = []
            with patch.object(self.serving.log, "write_line", side_effect=PermissionError("the log is pending deletion")), \
                    patch("harness.mcp.mcp_daemon.PROCESS_ENDING", SimpleNamespace(end=lambda: self.ended.append(True))):
                try:
                    self.serving._end_after(SimpleNamespace(alive=False, pid=_ENDED_SERVER))
                except PermissionError:
                    pass

        with it("should end the process all the same"):
            expect(self.ended).to(equal([True]))

    # Card eb3ecfb2cd64: drive C: filled, since a server stopped from outside leaves its graph folders, the runtime builds
    # its lane no longer serves and its heartbeat. The graph's sweep is a step of the clearing's own, standing for every
    # step a higher layer registers, so this spec touches no folder outside its home.
    with context("that clears, as it starts, what ended processes and older code left behind"):
        with before.each:
            self.served = _runtime_build_in(self.home, "aaaaaaaaaaaa", bytes_held=10)
            self.unused = _runtime_build_in(self.home, "bbbbbbbbbbbb", bytes_held=300)
            self.home.runtime_record.write_text(json.dumps({"source": str(self.served), "mode": CddHome.PINNED, "commit": "aaaaaaaaaaaa"}), encoding="utf-8")
            self.ended_heartbeat = _heartbeat_in(self.home, "ended", _ENDED_SERVER)
            self.live_heartbeat = _heartbeat_in(self.home, "live", os.getpid())
            self.serving.clearing = LeftBehindClearing()
            self.serving.clearing.clear_with(lambda: [RemovedFolder(Path("C:/temp/cdd-graph-answers-1-ended"), 1000)])

        with context("that has cleared"):
            with before.each:
                self.serving.clear_left_behind()

            with it("should log how much it freed, from how many folders, and how many ended servers' heartbeats it removed"):
                expect(_lines_logged(self.home)[-1]).to(equal(
                    f"the cdd server, pid {os.getpid()}, as it started, freed 1.3 KB by removing 2 folders ended processes and older "
                    "code left behind; removed the heartbeat files of 1 ended server"))

            with it("should remove the runtime build no lane serves"):
                expect(self.unused.exists()).to(equal(False))

            with it("should keep the runtime build its lane serves"):
                expect(self.served.is_dir()).to(equal(True))

            with it("should remove the heartbeat of the server that ended"):
                expect(self.ended_heartbeat.exists()).to(equal(False))

            with it("should keep its own heartbeat"):
                expect(self.live_heartbeat.exists()).to(equal(True))

        with context("with a step that fails"):
            with before.each:
                self.serving.clearing.clear_with(_held_folder)
                self.serving.clear_left_behind()

            with it("should name the step's failure in its line, beside what the other steps freed"):
                expect(_lines_logged(self.home)[-1]).to(equal(
                    f"the cdd server, pid {os.getpid()}, as it started, freed 1.3 KB by removing 2 folders ended processes and older "
                    "code left behind; could not clear: OSError: a folder is held; removed the heartbeat files of 1 ended server"))

        with context("that is started on a thread of its own"):
            with before.each:
                self.serving.clearing_delay_seconds = 0
                self.serving.clear_left_behind_later().join(_THREAD_JOIN_SECONDS)

            with it("should clear once it has waited"):
                expect(self.unused.exists()).to(equal(False))


# Issue 250: the dev lane's server went on running when the feature it served was gone and its record withdrawn; the next
# feature's install then pinned its commit and left that server on the old code, reporting it as running.
with description("a checkout installed into a lane that names no code") as self:
    def installed_with(self, is_running: bool) -> list[str]:
        asked: list[str] = []
        home = SimpleNamespace(is_installed=False, install=lambda checkout, script: asked.append("pinned"))
        daemon = SimpleNamespace(home=home, is_running=lambda: is_running, status=lambda running: running,
                                 restart=lambda: asked.append("restarted"), ensure=lambda: asked.append("ensured"))
        ServedCheckout(daemon, SERVED).ensure()
        return asked

    with context("while a server still runs there"):
        with it("should have that server restarted on the code the install pinned"):
            expect(self.installed_with(is_running=True)).to(equal(["pinned", "restarted"]))

    with context("with no server running"):
        with it("should have one started"):
            expect(self.installed_with(is_running=False)).to(equal(["pinned", "ensured"]))


# Card 703a6e508e51: an update of a pinned lane names the commit it pinned, with what the pin reported, such as an edit
# that clashed with the commit, and the server's status after its restart, which the install prints. The home and the
# server are doubles, so no build is made and no server restarts.
with description("a pinned lane brought up to date") as self:
    with before.each:
        self.pinned = []
        home = SimpleNamespace(CHECKOUT="checkout", mode="pinned", install=lambda checkout, script: None,
                               serve_current=lambda checkout, keeps_edits: self.pinned.append(keeps_edits) or "abc123def456; the new commit also changed notes.md")
        daemon = SimpleNamespace(home=home, restart=lambda: "restarted", status=lambda running: f"cdd server {running}")
        self.served = ServedCheckout(daemon, SERVED)

    with it("should answer the commit pinned, what the pin reported, then the server's status"):
        expect(self.served.update()).to(equal("pinned abc123def456; the new commit also changed notes.md; cdd server restarted"))

    with it("should keep the person's edits unless told otherwise"):
        self.served.update()
        expect(self.pinned).to(equal([True]))

    with it("should pass on being told to replace them"):
        self.served.update(keeps_edits=False)
        expect(self.pinned).to(equal([False]))
