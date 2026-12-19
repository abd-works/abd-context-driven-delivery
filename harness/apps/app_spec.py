"""An app a person opens beside the chat: the one registry of apps, the status each reads from its folder and ports,
and the server a chat starts it with.

Installing again is proved with npm and the machine's ports stubbed at the boundaries *App* calls, so this spec starts
no process; the e2e spec kanban_app_install_e2e_spec.py runs real npm."""
import json
import logging
import os
import shutil
import socket
import subprocess
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

from expects import be_a, be_none, contain, contain_exactly, equal, expect, raise_error
from mamba import after, before, context, description, it

import harness.apps.app as app_module
from harness.apps.app import APPS, CHECKOUT, PROBE_KEPT_SECONDS, App, AppServerBusy, AppNotRegistered, AppNotStarted, AppPackage, AppPage, AppServer, AppServerNotRestarted, AppServerStartsUnreadable, AppSourcesUnreadable, Apps, AppStatus, NodeScript, Npm, NpmRun, PortProbe, SharedPackages
from harness.git.folder_deletion import FolderDeletion
from harness.agent_tools.chat_pointer import ChatPointer
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.installation.data_class import data_of
from harness.process.lock_file import LockFile
from harness.process.orphan_start import OrphanStart
from harness.process.process import ProcessNotStopped, RunningProcess
from space.session.spec_support.spec_folders import SPEC_FOLDERS


# How long the second of two openers at once is given to start a server of its own before the first one's answers.
OTHER_OPENER_SECONDS = 0.05


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class MachinePorts(PortProbe):
    """This machine's ports, stubbed at the boundary an app server's status reads: a port answers once something listens
    on it here, and no real port is asked, so no check waits out a closed port's timeout. Counts each probe. Each port
    listened on names the process listening, unless the machine lists no listeners, as a system without the tools to
    list them does."""

    def __init__(self, lists_listeners: bool = True) -> None:
        self._listening: dict[int, tuple[int, str, str]] = {}
        self.lists_listeners = lists_listeners
        self.probes = 0
        # How many times the process listening on a port was asked for.
        self.holder_asks = 0
        # The ports whose process refuses to stop, as one this user may not end does.
        self.refusing_stop: set[int] = set()

    def answers(self, port: int) -> bool:
        self.probes += 1
        return port in self._listening

    def holder(self, port: int) -> RunningProcess | None:
        self.holder_asks += 1
        if not self.lists_listeners or port not in self._listening:
            return None
        process, command_line, working_folder = self._listening[port]
        return ListeningProcess(self, port, process, command_line, working_folder)

    def listen(self, port: int, process: int = 4242, command_line: str = "", working_folder: str = "") -> None:
        self._listening[port] = (process, command_line, working_folder)

    def close(self, port: int) -> None:
        self._listening.pop(port, None)


class ListeningProcess(RunningProcess):
    """The process the stubbed ports name as listening on a port, with the command line it was started by and the folder
    it works in, empty when the system does not say: stopping it leaves the port closed."""

    def __init__(self, machine: MachinePorts, port: int, process: int, command_line: str, working_folder: str = "") -> None:
        super().__init__(process)
        self._machine = machine
        self._port = port
        self._command_line = command_line
        self._working_folder = working_folder

    @property
    def command_line(self) -> str:
        return self._command_line

    @property
    def working_folder(self) -> str:
        return self._working_folder

    def stop(self, wait_seconds: float) -> None:
        if self._port in self._machine.refusing_stop:
            raise ProcessNotStopped(self.pid)
        self._machine.close(self._port)


def package_in(folder: Path, scripts: dict[str, str]) -> None:
    (folder / "package.json").write_text(json.dumps({"name": "throwaway-app", "scripts": scripts}), encoding="utf-8")


with description("an app") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="app-"))
        self.port = free_port()
        self.ports = MachinePorts()
        self.app = App("Throwaway", AppPackage(self.folder), AppPage(AppServer(NodeScript(self.folder, "serve.js"), (self.port,), self.ports), "/story-map"))

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("whose folder holds no package.json"):
        with it("should read not installed"):
            expect(self.app.status).to(equal(AppStatus.NOT_INSTALLED))

        with it("should refuse to install, saying what is missing and how to fix it"):
            expect(lambda: self.app.install()).to(raise_error(AppNotStarted, contain(f"{self.folder} holds no package.json", f"Run npm install in {self.folder}")))

    with context("whose package builds a page"):
        with before.each:
            package_in(self.folder, {"build": "vite build", "start": "node serve.js"})
            (self.folder / "node_modules").mkdir()

        with it("should read not installed until its page is built"):
            expect(self.app.status).to(equal(AppStatus.NOT_INSTALLED))

        with it("should read not running once its page is built and nothing answers on its port"):
            (self.folder / "dist").mkdir()
            expect(self.app.status).to(equal(AppStatus.DOWN))

    with context("installed, with no page to build"):
        with before.each:
            package_in(self.folder, {"start": "node serve.js"})
            (self.folder / "node_modules").mkdir()

        with context("and nothing answering on its port"):
            with it("should read not running"):
                expect(self.app.status).to(equal(AppStatus.DOWN))

            with it("should answer on no port"):
                expect(self.app.port).to(be_none)

            # The chat bar shows where the app will answer once its server starts on the first of its ports.
            with it("should give its url on the first of its ports"):
                expect(self.app.url).to(equal(f"http://127.0.0.1:{self.port}/story-map"))

        with context("and its server answering on its port"):
            with before.each:
                self.ports.listen(self.port)

            with it("should read running"):
                expect(self.app.status).to(equal(AppStatus.RUNNING))

            with it("should send its label, status, port, url and server as its data"):
                server = {"folder": self.folder.as_posix(), "command": ["node", "serve.js"]}
                expect(data_of(self.app)).to(equal({"label": "Throwaway", "status": "running", "port": self.port, "url": f"http://127.0.0.1:{self.port}/story-map", "server": server, "left_running": None}))


class RecordingNpm(Npm):
    """npm stubbed at the boundary *App* calls: each command written down, and what the real one would make, node_modules
    on install and dist on a build, made in the app's folder. The e2e spec kanban_app_install_e2e_spec.py runs real npm."""

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[str] = []

    def run(self, folder: Path, *arguments: str) -> NpmRun:
        self.calls.extend(arguments)
        made = {"install": "node_modules", "run": "dist"}.get(arguments[0])
        if made:
            (folder / made).mkdir(exist_ok=True)
        return NpmRun(0)


class ServingLane:
    """A lane whose cdd server serves the code in a folder, on the ports files name, with a home of its own in a spec
    folder, where the app servers it starts are written down; a pin moves source to the build it made."""

    def __init__(self, source: Path) -> None:
        self.home = type("ServedHome", (), {"is_installed": True, "source": source, "folder": Path(SPEC_FOLDERS.made(prefix="lane-home-"))})()

    def app_ports(self, ports: tuple[int, ...]) -> tuple[int, ...]:
        return ports


class StoppedClock:
    """A clock that stands still until moved on, so an example ages an app server's answer without waiting."""

    def __init__(self) -> None:
        self.seconds = 0.0

    def __call__(self) -> float:
        return self.seconds

    def move_on(self, seconds: float) -> None:
        self.seconds += seconds


class StartedHere(AppServer):
    """An app server whose start listens on its port among the stubbed ports instead of running its script, so starting
    it runs no process; counts its starts."""

    def __init__(self, ports: MachinePorts, clock: StoppedClock, script: NodeScript | None = None, lane: ServingLane | None = None) -> None:
        super().__init__(script or NodeScript(Path("app"), "serve.js"), (8778,), ports, lane or ServingLane(Path("served")), clock)
        self._machine = ports
        self.starts = 0

    def _start_detached(self) -> RunningProcess:
        self.starts += 1
        started = 5000 + self.starts
        self._machine.listen(self.ports[0], started, " ".join(self.command))
        return RunningProcess(started)


class OpenedTwiceAtOnce(StartedHere):
    """The first of two openers of one app at once: while its server is starting, the other opener asks for it too, and
    is given a moment to start one of its own, as a second chat opening the app does."""

    def __init__(self, ports: MachinePorts, clock: StoppedClock, lane: ServingLane, other: StartedHere) -> None:
        super().__init__(ports, clock, lane=lane)
        self.other = other
        self.other_opening = threading.Thread(target=other.start)

    def _start_detached(self) -> RunningProcess:
        self.other_opening.start()
        self.other_opening.join(OTHER_OPENER_SECONDS)
        return super()._start_detached()


class LoggedLines(logging.Handler):
    """What the app servers write to the log, kept for an example to read."""

    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []
        # The port and the process each line names, its first two values, so an example reads them without its words.
        self.named: list[tuple[object, object]] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())
        self.named.append(tuple(record.args[:2]) if isinstance(record.args, tuple) else ())


# Whether this system ignores capitals in a path, as Windows does.
CAPITALS_IGNORED = os.path.normcase("A") == "a"


def linked_folder(real: Path, link: Path) -> None:
    """Make link a folder that leads to real: a junction on Windows, which needs no right to make links."""
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(real), str(link))
        return
    link.symlink_to(real, target_is_directory=True)


# The board's script lies below its server's folder, as board_app.py names it.
BOARD_SCRIPT = "packages/session-board/serve.ts"


def served_copy(prefix: str) -> Path:
    """A copy of this checkout's code a lane serves, holding the board's script, in a spec folder."""
    served = Path(SPEC_FOLDERS.made(prefix=prefix))
    (served / "space" / "kanban" / "app").mkdir(parents=True)
    (served / "space" / "kanban" / "app" / "serve.js").write_text("", encoding="utf-8")
    return served


class OrphansStarted(OrphanStart):
    """Orphan starts stubbed at the boundary *AppServer* starts its server through: each command and folder written down,
    and the server then listening on its port among the stubbed ports, so no process runs."""

    def __init__(self, ports: MachinePorts, port: int) -> None:
        super().__init__("python")
        self._machine = ports
        self._port = port
        self.started: list[tuple[list[str], Path]] = []

    def start(self, command: list[str], folder: Path) -> RunningProcess:
        self.started.append((command, folder))
        self._machine.listen(self._port)
        return RunningProcess(4242)


class RunningServer(AppServer):
    """An app server whose process is stubbed: it runs until stopped, and starts on its port, or refuses with why."""

    def __init__(self, port: int, is_running: bool = True, refusal: str = "") -> None:
        super().__init__(NodeScript(Path("app"), "serve.js"), (port,), MachinePorts(), ServingLane(Path("served")))
        self.is_running = is_running
        self.refusal = refusal
        self.starts = 0

    @property
    def port(self) -> int | None:
        return self.ports[0] if self.is_running else None

    def _stopped(self) -> bool:
        was_running, self.is_running = self.is_running, False
        return was_running

    def _started(self) -> int:
        if self.is_running:
            return self.ports[0]
        self.starts += 1
        if self.refusal:
            raise AppServerNotRestarted(self, self.refusal)
        self.is_running = True
        return self.ports[0]


with description("an app installed again") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="app-"))
        self.imported = Path(SPEC_FOLDERS.made(prefix="adapter-"))
        self.npm = RecordingNpm()
        package_in(self.folder, {"build": "vite build"})
        (self.folder / "main.tsx").write_text("export {}", encoding="utf-8")
        (self.imported / "adapter.ts").write_text("export {}", encoding="utf-8")
        self.server = RunningServer(free_port())
        self.app = App("Throwaway", AppPackage(self.folder, (self.imported,), self.npm), AppPage(self.server))
        self.app.install()
        self.npm.calls.clear()

    with after.each:
        for folder in (self.folder, self.imported):
            shutil.rmtree(folder, ignore_errors=True)

    def npm_calls(self) -> list[str]:
        return self.npm.calls

    with context("with nothing changed since"):
        with it("should read current"):
            expect(self.app.package.is_current).to(equal(True))

        with it("should run no npm"):
            self.app.install()
            expect(self.npm_calls()).to(equal([]))

        with it("should open without running npm"):
            self.app.open(call=ToolCall())
            expect(self.npm_calls()).to(equal([]))

        with it("should leave its running server running when opened, starting no other"):
            self.app.open(call=ToolCall())
            expect(self.server.starts).to(equal(0))

        # A page sends its failures only to the chat its link names, so an app an agent opens for the person links that
        # chat and the project it works on, as the chat bar's own link does.
        with context("by a chat"):
            with before.each:
                self.chat = "ab679c82-9535-4498-8f6d-40c6c663797b"
                self.call = ToolCall(project=self.folder, request=ToolRequest(ChatPointer(self.chat)))

            with it("should answer a link naming the chat and the project"):
                expect(self.app.open(call=self.call).url).to(equal(f"http://127.0.0.1:{self.server.ports[0]}/?{urlencode({'project': str(self.folder.resolve()), 'chat': self.chat})}"))

            with it("should leave the registered app's own link naming no chat"):
                self.app.open(call=self.call)
                expect(self.app.url).to(equal(f"http://127.0.0.1:{self.server.ports[0]}/"))

        with context("by a call that names no chat or project"):
            with it("should answer the page's own link"):
                expect(self.app.open(call=ToolCall()).url).to(equal(f"http://127.0.0.1:{self.server.ports[0]}/"))

        # An agent that opens the app through MCP has no chat bar to start its server, so a board an install or a
        # restart left stopped would stay down.
        with context("and its server not running"):
            with before.each:
                self.server.is_running = False

            with it("should start its server when opened"):
                self.app.open(call=ToolCall())
                expect(self.app.status).to(equal(AppStatus.RUNNING))

    with context("whose package file changed"):
        with before.each:
            package_in(self.folder, {"build": "vite build", "start": "node serve.js"})

        with it("should not read current"):
            expect(self.app.package.is_current).to(equal(False))

        with it("should install its packages and build its page again"):
            self.app.install()
            expect(self.npm_calls()).to(equal(["install", "run", "build"]))

    with context("whose source changed"):
        with it("should build its page again when it is opened"):
            (self.folder / "main.tsx").write_text("export const changed = 1", encoding="utf-8")
            self.app.open(call=ToolCall())
            expect(self.npm_calls()).to(equal(["run", "build"]))

        with it("should build its page again without installing its packages"):
            (self.folder / "main.tsx").write_text("export const changed = 1", encoding="utf-8")
            self.app.install()
            expect(self.npm_calls()).to(equal(["run", "build"]))

    with context("whose imported folder changed"):
        with it("should build its page again"):
            (self.imported / "adapter.ts").write_text("export const changed = 1", encoding="utf-8")
            self.app.install()
            expect(self.npm_calls()).to(equal(["run", "build"]))

    with context("whose imported folder was written again with the same contents"):
        with it("should run no npm"):
            (self.imported / "adapter.ts").write_text("export {}", encoding="utf-8")
            self.app.install()
            expect(self.npm_calls()).to(equal([]))

    with context("whose built page was removed"):
        with it("should build its page again"):
            shutil.rmtree(self.folder / "dist")
            self.app.install()
            expect(self.npm_calls()).to(equal(["run", "build"]))


# A deploy writes the language adapters (the generated routes a server serves) and the practices' web packages (the
# generated classes and presentations a page draws) outside each app's folder. An app's registration named only some
# of them, so app.open read the Graph app and the Story UI as current after a deploy: the Graph app's server kept its
# old routes, and the Story UI's built page was never built again (card e4e461902b97).
with description("an app whose tsconfig names a folder outside it") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="app-"))
        self.aliased = Path(SPEC_FOLDERS.made(prefix="aliased-"))
        self.npm = RecordingNpm()
        package_in(self.folder, {"build": "vite build"})
        (self.folder / "main.tsx").write_text("export {}", encoding="utf-8")
        aliased = Path(os.path.relpath(self.aliased, self.folder)).as_posix()
        tsconfig = {"compilerOptions": {"baseUrl": ".", "paths": {"@cdd/*": [f"{aliased}/*"], "react": ["./node_modules/@types/react"]}}}
        (self.folder / "tsconfig.json").write_text(json.dumps(tsconfig), encoding="utf-8")
        (self.aliased / "routes.ts").write_text("export {}", encoding="utf-8")
        (self.aliased / "README.md").write_text("routes", encoding="utf-8")
        self.server = RunningServer(free_port())
        self.app = App("Throwaway", AppPackage(self.folder, npm=self.npm), AppPage(self.server))
        self.app.install()
        self.npm.calls.clear()

    with after.each:
        for folder in (self.folder, self.aliased):
            shutil.rmtree(folder, ignore_errors=True)

    with context("whose script file there changed"):
        with before.each:
            (self.aliased / "routes.ts").write_text("export const changed = 1", encoding="utf-8")

        with it("should build its page again when opened"):
            self.app.open(call=ToolCall())
            expect(self.npm.calls).to(equal(["run", "build"]))

        with it("should restart its server when opened"):
            self.app.open(call=ToolCall())
            expect(self.server.starts).to(equal(1))

    # A practice's guidance and Python sit beside its web package, and no build reads them.
    with context("whose markdown file there changed"):
        with it("should run no npm when opened"):
            (self.aliased / "README.md").write_text("routes changed", encoding="utf-8")
            self.app.open(call=ToolCall())
            expect(self.npm.calls).to(equal([]))

    # A practice's examples and fixtures (_examples) hold TypeScript no page imports.
    with context("whose script file in a folder starting with an underscore changed"):
        with it("should run no npm when opened"):
            (self.aliased / "_examples").mkdir()
            (self.aliased / "_examples" / "example.ts").write_text("export {}", encoding="utf-8")
            self.app.open(call=ToolCall())
            expect(self.npm.calls).to(equal([]))

    with context("whose tsconfig cannot be read"):
        with it("should refuse, naming the file"):
            (self.folder / "tsconfig.json").write_text("{ not json", encoding="utf-8")
            expect(lambda: self.app.package.is_current).to(raise_error(AppSourcesUnreadable, contain("tsconfig.json")))


with description("an app's server"):
    with it("should start a TypeScript script with node through tsx"):
        expect(AppServer(NodeScript(Path("app"), "packages/session-board/serve.ts"), (8778,)).command).to(equal(["node", "--import", "tsx", "packages/session-board/serve.ts"]))

    with it("should start a JavaScript script with node alone"):
        expect(AppServer(NodeScript(Path("app"), "serve.js"), (8778,)).command).to(equal(["node", "serve.js"]))

    with context("that is not running"):
        with it("should stop nothing when stopped"):
            expect(AppServer(NodeScript(Path("app"), "serve.js"), (8778,), MachinePorts()).stop()).to(equal(False))

        # A lane's cdd server is ended with its whole process tree when it is replaced, so a server it started as its own
        # child went with it, and the Graph app's page said only "Failed to fetch" (theme 2, 2026-12-16).
        with it("should start it as an orphan process, apart from the cdd server's process tree"):
            ports = MachinePorts()
            orphans = OrphansStarted(ports, 8778)
            AppServer(NodeScript(Path("app"), "serve.js"), (8778,), ports, ServingLane(Path("served")), starter=orphans).start()
            expect(orphans.started).to(equal([(["node", "serve.js"], Path("app"))]))

        # A starter that cannot start the command, such as one that finds no node, was reported only as nothing
        # answering on the server's ports, with what the starter said thrown away (review of card 655cd85c8ec8).
        with context("with an orphan start whose starter cannot start the command"):
            with before.each:
                said = subprocess.CompletedProcess([], 1, stdout="", stderr="FileNotFoundError: [WinError 2] node was not found")
                starter = OrphanStart("python", run=lambda *_, **__: said)
                self.server = AppServer(NodeScript(Path("app"), "serve.js"), (8778,), MachinePorts(), ServingLane(Path("served")), starter=starter)

            with it("should refuse with AppServerNotRestarted, saying what the starter said"):
                expect(self.server.start).to(raise_error(AppServerNotRestarted, contain("node was not found")))

    # A board drawn many times asks each app's status each time, and on Windows each probe of a closed port waits out its
    # timeout, so the server answers what it last found for a few seconds, or until it is started or stopped.
    with context("whose ports were probed once"):
        with before.each:
            self.ports = MachinePorts()
            self.clock = StoppedClock()
            self.server = StartedHere(self.ports, self.clock)
            self.server.port

        with it("should answer what it found without probing them again"):
            self.server.port
            expect(self.ports.probes).to(equal(1))

        # A server someone else started or stopped shows within a few seconds.
        with context("more than five seconds ago"):
            with before.each:
                self.ports.listen(8778)
                self.clock.move_on(5.1)

            with it("should probe them again and answer the port that now answers"):
                expect(self.server.port).to(equal(8778))

        # A server keeps serving the folder it started in. After a repin it served the build the lane had left, which
        # was deleted under it, while app.open answered "running" (card 11caa2a0a4c0, 2026-12-16).
        with context("and that it then started in the folder it runs in"):
            with before.each:
                self.server.start()

            with it("should find it running when started again, starting no other"):
                self.server.start()
                expect(self.server.starts).to(equal(1))

        with context("and that it started in a build its lane has since left"):
            with before.each:
                self.lane = ServingLane(served_copy("served-before-"))
                self.server = StartedHere(self.ports, self.clock, NodeScript(CHECKOUT / "space" / "kanban" / "app", "serve.js"), self.lane)
                self.server.start()
                self.lane.home.source = served_copy("served-after-")

            with it("should start it again in the folder it runs in now"):
                self.server.start()
                expect(self.server.starts).to(equal(2))

            with it("should answer from the server started again, the first one stopped"):
                self.server.start()
                expect(self.ports.holder(8778).pid).to(equal(5002))

        with context("and that its own script answers on its port from its own folder, where nobody wrote down starting it"):
            with before.each:
                self.ports.listen(8778, 7777, "node serve.js --port 8778", str(Path("app").absolute()))

            with it("should start it again in the folder it runs in, since which build that one serves is not known"):
                self.server.start()
                expect(self.server.starts).to(equal(1))

        with context("and that its own script answers on its port by its whole path in its own folder"):
            with before.each:
                self.ports.listen(8778, 7777, f"node {(Path('app') / 'serve.js').absolute()} --port 8778")

            with it("should start it again in the folder it runs in"):
                self.server.start()
                expect(self.server.starts).to(equal(1))

        # A server another project of the same layout started holds a script of the same name, such as the Graph app's
        # start.ts, and stopping it would end that project's page (review of card 978e80c04a20).
        with context("and that a script of its name answers on its port from another project's folder"):
            with before.each:
                self.other_project = Path(SPEC_FOLDERS.made(prefix="other-project-"))
                self.logged = LoggedLines()
                logging.getLogger("harness.apps.app").addHandler(self.logged)

            with after.each:
                logging.getLogger("harness.apps.app").removeHandler(self.logged)

            with it("should leave it running when the folder it works in is the other project's"):
                self.ports.listen(8778, 7777, "node serve.js --port 8778", str(self.other_project))
                self.server.start()
                expect(self.server.starts).to(equal(0))

            with it("should leave it running when its command names the script by its whole path in the other project"):
                self.ports.listen(8778, 7777, f"node {self.other_project / 'serve.js'} --port 8778")
                self.server.start()
                expect(self.server.starts).to(equal(0))

            with it("should say in the log which program it left on its port"):
                self.ports.listen(8778, 7777, "node serve.js --port 8778", str(self.other_project))
                self.server.start()
                expect(self.logged.named).to(equal([(8778, 7777)]))

        # A server nobody wrote down may run from a build its lane has left, started before builds were written down.
        with context("and that its own script answers on its port from a build its lane has left, where nobody wrote down starting it"):
            with before.each:
                self.lane = ServingLane(served_copy("served-now-"))
                self.server = StartedHere(self.ports, self.clock, NodeScript(CHECKOUT / "space" / "kanban" / "app", "serve.js"), self.lane)
                left = self.lane.home.folder / "runtime-0123456789ab" / "space" / "kanban" / "app"
                self.ports.listen(8778, 7777, "node serve.js --port 8778", str(left))

            with it("should start it again in the folder it runs in now"):
                self.server.start()
                expect(self.server.starts).to(equal(1))

        # A script named by its name alone, from a folder the system does not say, may be another project's, and
        # stopping that would end their page (review of card de1b330199ba).
        with context("and that a script of its name answers on its port, where nobody wrote down starting it and its folder cannot be read"):
            with before.each:
                self.ports.listen(8778, 7777, "node serve.js --port 8778")
                self.logged = LoggedLines()
                logging.getLogger("harness.apps.app").addHandler(self.logged)

            with after.each:
                logging.getLogger("harness.apps.app").removeHandler(self.logged)

            with it("should leave it running, starting no other"):
                self.server.start()
                expect(self.server.starts).to(equal(0))

            with it("should say in the log which port and process it left"):
                self.server.start()
                expect(self.logged.named).to(equal([(8778, 7777)]))

            with it("should give the log the command line it left"):
                self.server.start()
                expect(self.logged.lines).to(contain_exactly(contain("node serve.js --port 8778")))

            # After an install the person would go on using the old code with no sign (review of card ce26463bfdc3).
            with it("should tell whoever opened the app the port and process it left, and to stop it to start the current code"):
                self.server.start()
                answer = data_of(App("Throwaway", AppPackage(Path("app")), AppPage(self.server)))
                expect(answer["left_running"]).to(contain("8778", "7777", "may serve code from before", "stop process 7777"))

            with it("should tell nothing once that server is gone and its own is started"):
                self.server.start()
                self.ports.close(8778)
                self.server.start()
                expect(self.server.left_running).to(be_none)

            # An install stops every app server; the process the warning named is then gone, and its number may be
            # given to another (review of card 2cd172f04c16).
            with it("should tell nothing once it is stopped"):
                self.server.start()
                self.server.stop()
                expect(self.server.left_running).to(be_none)

            with it("should tell nothing once a restart finds nothing running"):
                self.server.start()
                self.ports.close(8778)
                self.server.restart()
                expect(self.server.left_running).to(be_none)

            # A stop that fails leaves the old server answering, so the warning still holds (review of 144c4a840cd1).
            with it("should still tell it when the stop fails"):
                self.server.start()
                self.ports.refusing_stop.add(8778)
                try:
                    self.server.stop()
                except AppServerNotRestarted:
                    pass
                expect(self.server.left_running).to(contain("7777"))

            # The person stops the old process by hand, and the next health report must not still say it is there.
            with it("should tell nothing once nothing answers on the port"):
                self.server.start()
                self.ports.close(8778)
                self.clock.move_on(PROBE_KEPT_SECONDS + 0.1)
                expect(self.server.left_running).to(be_none)

            with it("should tell nothing once another process holds the port"):
                self.server.start()
                self.ports.listen(8778, 8888, "node serve.js --port 8778")
                self.clock.move_on(PROBE_KEPT_SECONDS + 0.1)
                expect(self.server.left_running).to(be_none)

            # A machine that cannot say who listens names no holder, and the old server may still be there
            # (review of card c8c22405c510).
            with it("should still tell it while its port answers on a machine that no longer says who listens"):
                self.server.start()
                self.ports.lists_listeners = False
                self.clock.move_on(PROBE_KEPT_SECONDS + 0.1)
                expect(self.server.left_running).to(contain("7777"))

            # The board's server serves two apps, so one health report reads its warning twice.
            with it("should ask the machine who listens once for reads close together, as one health report makes"):
                self.server.start()
                self.clock.move_on(PROBE_KEPT_SECONDS + 0.1)
                asked = self.ports.holder_asks
                self.server.left_running
                self.server.left_running
                expect(self.ports.holder_asks - asked).to(equal(1))

        # A folder reached through a link, or by a short name such as JEFFA~1, names the same folder as its real path.
        with context("and that its own script answers on its port from its folder reached through a link"):
            with before.each:
                self.real = Path(SPEC_FOLDERS.made(prefix="linked-app-"))
                self.server = StartedHere(self.ports, self.clock, NodeScript(self.real, "serve.js"))
                self.link = Path(SPEC_FOLDERS.made(prefix="app-link-")) / "app"
                linked_folder(self.real, self.link)

            with after.each:
                os.unlink(self.link)

            with it("should start it again, named from the folder it works in"):
                self.ports.listen(8778, 7777, "node serve.js --port 8778", str(self.link))
                self.server.start()
                expect(self.server.starts).to(equal(1))

            with it("should start it again, named by its whole path"):
                self.ports.listen(8778, 7777, f"node {self.link / 'serve.js'} --port 8778")
                self.server.start()
                expect(self.server.starts).to(equal(1))

        # Windows ignores capitals in a path, so a folder written in other capitals is the same folder there.
        with context("and that its own script answers on its port from its folder written in other capitals"):
            with before.each:
                self.real = Path(SPEC_FOLDERS.made(prefix="capitals-app-"))
                self.server = StartedHere(self.ports, self.clock, NodeScript(self.real, "serve.js"))
                self.ports.listen(8778, 7777, "node serve.js --port 8778", str(self.real).upper())

            with it("should start it again where the system ignores capitals, and leave it running where it does not"):
                self.server.start()
                expect(self.server.starts).to(equal(1 if CAPITALS_IGNORED else 0))

        with context("and that its own script answers on its port by its whole path, with quotes that do not pair"):
            with before.each:
                self.ports.listen(8778, 7777, f'node "{(Path("app") / "serve.js").absolute()} --port 8778')

            with it("should split the command line at its spaces and start it again"):
                self.server.start()
                expect(self.server.starts).to(equal(1))

        # The board's old server held its port after a repin: its script, packages/session-board/serve.ts, lies below
        # its folder, and the check compared the folder above the script with the server's (review of card b5d0dbb514f7).
        with context("whose script lies below its folder, as the board's does"):
            with before.each:
                self.board = Path(SPEC_FOLDERS.made(prefix="board-"))
                self.server = StartedHere(self.ports, self.clock, NodeScript(self.board, BOARD_SCRIPT))
                self.other_project = Path(SPEC_FOLDERS.made(prefix="other-board-"))

            with it("should start again its own server nobody wrote down, named from the folder it works in"):
                self.ports.listen(8778, 7777, f"node --import tsx {BOARD_SCRIPT}", str(self.board))
                self.server.start()
                expect(self.server.starts).to(equal(1))

            with it("should start again its own server nobody wrote down, named by its whole path"):
                self.ports.listen(8778, 7777, f"node --import tsx {self.board / BOARD_SCRIPT}")
                self.server.start()
                expect(self.server.starts).to(equal(1))

            with it("should leave another project's server of that script running, named from the folder it works in"):
                self.ports.listen(8778, 7777, f"node --import tsx {BOARD_SCRIPT}", str(self.other_project))
                self.server.start()
                expect(self.server.starts).to(equal(0))

            with it("should leave another project's server of that script running, named by its whole path"):
                self.ports.listen(8778, 7777, f"node --import tsx {self.other_project / BOARD_SCRIPT}")
                self.server.start()
                expect(self.server.starts).to(equal(0))

            with context("in this checkout, with a server nobody wrote down left in a build its lane has left"):
                with before.each:
                    self.lane = ServingLane(served_copy("served-board-"))
                    self.server = StartedHere(self.ports, self.clock, NodeScript(CHECKOUT / "space" / "kanban" / "app", BOARD_SCRIPT), self.lane)
                    self.left = self.lane.home.folder / "runtime-0123456789ab" / "space" / "kanban" / "app"

                with it("should start it again, named from the folder it works in"):
                    self.ports.listen(8778, 7777, f"node --import tsx {BOARD_SCRIPT}", str(self.left))
                    self.server.start()
                    expect(self.server.starts).to(equal(1))

                with it("should start it again, named by its whole path"):
                    self.ports.listen(8778, 7777, f"node --import tsx {self.left / BOARD_SCRIPT}")
                    self.server.start()
                    expect(self.server.starts).to(equal(1))

        # A folder with a space in it is quoted on the command line, and split at the space it named two other paths.
        with context("whose folder has a space in it"):
            with before.each:
                self.spaced = Path(SPEC_FOLDERS.made(prefix="spaced-")) / "my app"
                self.spaced.mkdir()
                self.server = StartedHere(self.ports, self.clock, NodeScript(self.spaced, "serve.js"))
                self.other_project = Path(SPEC_FOLDERS.made(prefix="spaced-other-")) / "other app"

            with it("should start again its own server nobody wrote down, named by its quoted whole path"):
                self.ports.listen(8778, 7777, f'node "{self.spaced / "serve.js"}" --port 8778')
                self.server.start()
                expect(self.server.starts).to(equal(1))

            with it("should leave another project's server running, named by its quoted whole path"):
                self.ports.listen(8778, 7777, f'node "{self.other_project / "serve.js"}" --port 8778')
                self.server.start()
                expect(self.server.starts).to(equal(0))

        # A program that is not this app, holding its port, is somebody else's: stopping it could end their work.
        with context("and that another program nobody wrote down starting answers on its port"):
            with before.each:
                self.ports.listen(8778, 7777, "python -m http.server 8778")
                self.logged = LoggedLines()
                logging.getLogger("harness.apps.app").addHandler(self.logged)

            with after.each:
                logging.getLogger("harness.apps.app").removeHandler(self.logged)

            with it("should leave it running, starting no other"):
                self.server.start()
                expect(self.server.starts).to(equal(0))

            with it("should say in the log which program it left on its port"):
                self.server.start()
                expect(self.logged.named).to(equal([(8778, 7777)]))

        # Two chats open one app at once: each saw nothing on the port, started a server, and the second stopped the
        # first's as one nobody wrote down (review of card 11caa2a0a4c0).
        with context("and that two openers open at once"):
            with before.each:
                lane = ServingLane(Path("served"))
                self.other = StartedHere(self.ports, self.clock, lane=lane)
                self.first = OpenedTwiceAtOnce(self.ports, self.clock, lane, self.other)
                self.first.start()
                self.first.other_opening.join()

            with it("should start one server between them"):
                expect(self.first.starts + self.other.starts).to(equal(1))

        # Another opener of the app that never finishes holds its port's lock; the refusal named only a process id.
        with context("and that another opener holds its port past the wait"):
            with before.each:
                self.lane = ServingLane(Path("served"))
                self.server = StartedHere(self.ports, self.clock, lane=self.lane)
                self.other_opener = LockFile(self.lane.home.folder / "app-server-8778.lock", 0)
                self.other_opener.claim()
                self.short_wait = patch.object(app_module, "HOLD_SECONDS", 0.05)
                self.short_wait.start()

            with after.each:
                self.short_wait.stop()
                self.other_opener.release()

            with it("should refuse, naming the app server's script and folder and its port"):
                expect(self.server.start).to(raise_error(AppServerBusy, contain("node serve.js", "app", "8778")))

        with context("whose lane's record of the servers it started cannot be read"):
            with before.each:
                self.lane = ServingLane(Path("served"))
                self.server = StartedHere(self.ports, self.clock, lane=self.lane)
                self.record = self.lane.home.folder / "app-servers.json"
                self.record.write_text("{not json", encoding="utf-8")

            with it("should refuse, naming the file"):
                expect(self.server.start).to(raise_error(AppServerStartsUnreadable, contain(str(self.record))))

        # A spec stands in for a server by listening from its own process, and stopping that would stop the spec.
        with context("and that the process asking answers on its port itself"):
            with before.each:
                self.ports.listen(8778, os.getpid())

            with it("should leave it as it is, since stopping it would stop whoever asked"):
                self.server.start()
                expect(self.server.starts).to(equal(0))

        with context("on a machine that lists no process listening on its port"):
            with before.each:
                self.ports = MachinePorts(lists_listeners=False)
                self.server = StartedHere(self.ports, self.clock)
                self.ports.listen(8778, 7777)

            with it("should leave the server answering there as it is, since it can neither tell its folder nor stop it"):
                self.server.start()
                expect(self.server.starts).to(equal(0))

        with context("and that is then started"):
            with it("should answer the port it now answers on"):
                self.server.start()
                expect(self.server.port).to(equal(8778))

    with context("in this checkout, with its lane serving a copy that holds its script"):
        with before.each:
            self.served = Path(SPEC_FOLDERS.made(prefix="served-"))
            (self.served / "space" / "kanban" / "app").mkdir(parents=True)
            (self.served / "space" / "kanban" / "app" / "serve.js").write_text("", encoding="utf-8")

        with after.each:
            shutil.rmtree(self.served, ignore_errors=True)

        with it("should run in the served copy, as the cdd server runs that code"):
            server = AppServer(NodeScript(CHECKOUT / "space" / "kanban" / "app", "serve.js"), (8778,), MachinePorts(), ServingLane(self.served))
            expect(server.folder).to(equal((self.served / "space" / "kanban" / "app").as_posix()))

        # An install stops the app servers, pins a new build, and starts them again: started in the build it had
        # left, the board's server ran in a folder the pin was deleting, and only its own folder was left
        # (runtime-b3f3a0c777c2 held only space/kanban/app, card 11caa2a0a4c0).
        with it("should run in the copy its lane serves now, after a pin moved the lane to another"):
            lane = ServingLane(Path(SPEC_FOLDERS.made(prefix="served-before-")))
            server = AppServer(NodeScript(CHECKOUT / "space" / "kanban" / "app", "serve.js"), (8778,), MachinePorts(), lane)
            server.folder
            lane.home.source = self.served
            expect(server.folder).to(equal((self.served / "space" / "kanban" / "app").as_posix()))

        with it("should run where it is when the served copy does not hold its script"):
            server = AppServer(NodeScript(CHECKOUT / "space" / "kanban" / "app", "absent.js"), (8778,), MachinePorts(), ServingLane(self.served))
            expect(server.folder).to(equal((CHECKOUT / "space" / "kanban" / "app").as_posix()))

    with context("outside this checkout"):
        with it("should run where it is"):
            outside = Path(tempfile.gettempdir()) / "spec-app"
            server = AppServer(NodeScript(outside, "serve.js"), (8778,), MachinePorts(), ServingLane(Path(tempfile.gettempdir())))
            expect(server.folder).to(equal(outside.as_posix()))


with description("the registry of apps") as self:
    with before.each:
        self.held = APPS.registered
        self.folder = Path(SPEC_FOLDERS.made(prefix="app-"))

    with after.each:
        for app in self.held:
            app.register()
        shutil.rmtree(self.folder, ignore_errors=True)

    # Each spec registers its app under the Graph app's label, so putting the apps held before back leaves none behind.
    with it("should load a registered app by its label"):
        registered = App("Graph", AppPackage(self.folder), AppPage(AppServer(NodeScript(self.folder, "serve.js"), (free_port(),)))).register()
        expect(App.load("Graph")).to(equal(registered))

    with it("should replace an app registered again under its label rather than list it twice"):
        again = App("Graph", AppPackage(self.folder), AppPage(AppServer(NodeScript(self.folder, "serve.js"), (free_port(),)))).register()
        expect([app for app in APPS.registered if app.label == "Graph"]).to(equal([again]))

    with it("should load a registered app by its label in any case"):
        registered = App("Graph", AppPackage(self.folder), AppPage(AppServer(NodeScript(self.folder, "serve.js"), (free_port(),)))).register()
        expect([App.load(label) for label in ("graph", "GRAPH", " Graph ")]).to(equal([registered] * 3))

    with it("should refuse a label no module registered"):
        expect(lambda: App.load("Nowhere")).to(raise_error(AppNotRegistered))


with description("the app servers an install stops") as self:
    with before.each:
        self.apps = Apps()
        self.board = RunningServer(8778)
        self.files = RunningServer(8790)
        self.graph = RunningServer(8770, is_running=False)
        for label, server in (("Kanban", self.board), ("Story UI", self.board), ("Files", self.files), ("Graph", self.graph)):
            self.apps.register(App(label, AppPackage(Path("app")), AppPage(server)))

    with it("should name each app whose server was running"):
        expect(self.apps.stop_servers().labels).to(equal(["Kanban", "Story UI", "Files"]))

    with it("should leave every server stopped"):
        self.apps.stop_servers()
        expect([self.board.is_running, self.files.is_running]).to(equal([False, False]))

    with context("that are started again once the install is done"):
        with it("should say each server's apps and the port it answers on"):
            expect(self.apps.stop_servers().start_again()).to(equal(["Kanban, Story UI on 8778", "Files on 8790"]))

        with it("should start a server two apps share once"):
            self.apps.stop_servers().start_again()
            expect(self.board.starts).to(equal(1))

        with it("should leave a server that was not running stopped"):
            self.apps.stop_servers().start_again()
            expect(self.graph.starts).to(equal(0))

    with context("one of which does not start again"):
        with before.each:
            self.board.refusal = "nothing answered on 8778 within 30 s"

        with it("should say why it did not start and how to start it by hand"):
            started = self.apps.stop_servers().start_again()
            expect(started[0]).to(contain("Kanban, Story UI did not start", "nothing answered on 8778 within 30 s", "run that command in app"))

        with it("should still start the others"):
            self.apps.stop_servers().start_again()
            expect(self.files.is_running).to(equal(True))

    with context("none of which was running"):
        with it("should have nothing to start again"):
            stopped = Apps().stop_servers()
            expect(stopped.start_again()).to(equal([]))


# The board's server runs from the Kanban's package and serves the Story UI too, so the Story UI opened on code whose
# Kanban package is not installed would start a server that cannot run.
with description("an app whose server another app's package runs") as self:
    with before.each:
        self.held = APPS.registered
        self.board_folder = Path(SPEC_FOLDERS.made(prefix="board-"))
        self.editor_folder = Path(SPEC_FOLDERS.made(prefix="editor-"))
        for folder in (self.board_folder, self.editor_folder):
            package_in(folder, {})
        self.npm = RecordingNpm()
        self.server = RunningServer(free_port(), is_running=False)
        App("Kanban", AppPackage(self.board_folder, npm=self.npm), AppPage(self.server)).register()
        self.editor = App("Story UI", AppPackage(self.editor_folder, npm=self.npm), AppPage(self.server, "/story-map")).register()

    with after.each:
        for app in self.held:
            app.register()
        for folder in (self.board_folder, self.editor_folder):
            shutil.rmtree(folder, ignore_errors=True)

    with context("with neither package installed"):
        with it("should install the other app's packages too when opened"):
            self.editor.open(call=ToolCall())
            expect((self.board_folder / "node_modules").is_dir()).to(equal(True))

        with it("should start their server once both are installed"):
            self.editor.open(call=ToolCall())
            expect(self.server.starts).to(equal(1))

    with context("with both packages installed and unchanged"):
        with before.each:
            for app in APPS.sharing_server_with(self.editor):
                app.install()
            self.npm.calls.clear()

        with it("should open without running npm"):
            self.editor.open(call=ToolCall())
            expect(self.npm.calls).to(equal([]))


# A pin builds the commit into a runtime folder of its own, and the server runs its apps from there, so the install
# that pins installs each app's packages in that runtime before the chats move to it.
with description("the apps installed into a build of the checkout") as self:
    with before.each:
        self.checkout = Path(SPEC_FOLDERS.made(prefix="checkout-"))
        self.build = Path(SPEC_FOLDERS.made(prefix="runtime-"))
        self.npm = RecordingNpm()
        self.apps = Apps()
        for label in ("Kanban", "Graph"):
            (self.checkout / label).mkdir()
            self.apps.register(App(label, AppPackage(self.checkout / label, npm=self.npm), AppPage(RunningServer(free_port()))))
        (self.build / "Kanban").mkdir()
        package_in(self.build / "Kanban", {})

    with after.each:
        for folder in (self.checkout, self.build):
            shutil.rmtree(folder, ignore_errors=True)

    with it("should install the packages in the build, not in the checkout"):
        self.apps.install_into(self.checkout, self.build)
        expect([(self.build / "Kanban" / "node_modules").is_dir(), (self.checkout / "Kanban" / "node_modules").exists()]).to(equal([True, False]))

    with it("should say which app it installed, and where"):
        expect(self.apps.install_into(self.checkout, self.build)).to(equal([f"Kanban installed in {self.build / 'Kanban'}"]))

    with context("whose npm fails for one app"):
        with before.each:
            self.npm.run = lambda folder, *arguments: NpmRun(1, stderr="npm error code ENOENT")

        with it("should say why that app was not installed"):
            expect(self.apps.install_into(self.checkout, self.build)).to(equal([f"Kanban not installed in {self.build / 'Kanban'}: npm error code ENOENT"]))

    # Each pin makes a new build, so a build installing its own packages put the same 1.6 GB on disk again for every
    # pin, and removing the old builds deleted it file by file. The builds of a lane share one copy of each app's
    # packages for each fingerprint of its package files, and a build links to it.
    with context("that share the packages of every build of the lane"):
        with before.each:
            self.shared = SharedPackages(Path(SPEC_FOLDERS.made(prefix="packages-")))
            self.apps.install_into(self.checkout, self.build, self.shared)
            self.npm.calls.clear()
            self.next_build = Path(SPEC_FOLDERS.made(prefix="runtime-"))
            (self.next_build / "Kanban").mkdir()
            package_in(self.next_build / "Kanban", {})

        with after.each:
            for folder in (self.next_build, self.shared.folder):
                shutil.rmtree(folder, ignore_errors=True)

        with it("should keep the build's packages in the shared folder, linked from the build"):
            expect((self.build / "Kanban" / "node_modules").resolve().is_relative_to(self.shared.folder.resolve())).to(equal(True))

        with it("should run no npm for the next build whose package files are the same"):
            self.apps.install_into(self.checkout, self.next_build, self.shared)
            expect(self.npm.calls).to(equal([]))

        with it("should link the next build whose package files are the same to the same packages"):
            self.apps.install_into(self.checkout, self.next_build, self.shared)
            expect((self.next_build / "Kanban" / "node_modules").resolve()).to(equal((self.build / "Kanban" / "node_modules").resolve()))

        with context("and a next build whose package files changed"):
            with before.each:
                package_in(self.next_build / "Kanban", {"build": "vite build"})

            with it("should install its packages again"):
                self.apps.install_into(self.checkout, self.next_build, self.shared)
                expect(self.npm.calls).to(contain("install"))

            with it("should leave the first build's packages as they were"):
                self.apps.install_into(self.checkout, self.next_build, self.shared)
                expect((self.next_build / "Kanban" / "node_modules").resolve()).not_to(equal((self.build / "Kanban" / "node_modules").resolve()))

        with context("once the first build is removed"):
            with before.each:
                kept = (self.build / "Kanban" / "node_modules").resolve()
                (kept / "left-by-npm.js").write_text("", encoding="utf-8")
                FolderDeletion(self.build).delete()
                self.kept = kept

            with it("should keep the shared packages for the next build"):
                expect((self.kept / "left-by-npm.js").exists()).to(equal(True))

        with context("and a next build of an app that builds a page"):
            with before.each:
                package_in(self.build / "Kanban", {"build": "vite build"})
                (self.build / "Kanban" / "main.tsx").write_text("export {}", encoding="utf-8")
                self.apps.install_into(self.checkout, self.build, self.shared)
                package_in(self.next_build / "Kanban", {"build": "vite build"})
                (self.next_build / "Kanban" / "main.tsx").write_text("export {}", encoding="utf-8")
                self.npm.calls.clear()

            with it("should build no page for the next build whose page sources are the same"):
                self.apps.install_into(self.checkout, self.next_build, self.shared)
                expect(self.npm.calls).to(equal([]))

            with it("should link the next build's page to the same built page"):
                self.apps.install_into(self.checkout, self.next_build, self.shared)
                expect((self.next_build / "Kanban" / "dist").resolve()).to(equal((self.build / "Kanban" / "dist").resolve()))

            with it("should build the page again for a next build whose page sources changed"):
                (self.next_build / "Kanban" / "main.tsx").write_text("export const changed = 1", encoding="utf-8")
                self.apps.install_into(self.checkout, self.next_build, self.shared)
                expect(self.npm.calls).to(equal(["run", "build"]))
