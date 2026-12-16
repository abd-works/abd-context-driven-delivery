"""An app a person opens beside the chat: the one registry of apps, the status each reads from its folder and ports,
and the server a chat starts it with.

Installing again is proved with npm and the machine's ports stubbed at the boundaries *App* calls, so this spec starts
no process; the e2e spec kanban_app_install_e2e_spec.py runs real npm."""
import json
import shutil
import socket
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlencode

from expects import be_a, be_none, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.apps.app import APPS, CHECKOUT, App, AppNotRegistered, AppNotStarted, AppPackage, AppPage, AppServer, AppServerNotRestarted, Apps, AppStatus, NodeScript, Npm, NpmRun, PortProbe, SharedPackages
from harness.git.folder_deletion import FolderDeletion
from harness.agent_tools.chat_pointer import ChatPointer
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.installation.data_class import data_of
from harness.process.orphan_start import OrphanStart
from harness.process.process import RunningProcess
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class MachinePorts(PortProbe):
    """This machine's ports, stubbed at the boundary an app server's status reads: a port answers once something listens
    on it here, and no real port is asked, so no check waits out a closed port's timeout. Counts each probe."""

    def __init__(self) -> None:
        self._listening: set[int] = set()
        self.probes = 0

    def answers(self, port: int) -> bool:
        self.probes += 1
        return port in self._listening

    def listen(self, port: int) -> None:
        self._listening.add(port)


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
                expect(data_of(self.app)).to(equal({"label": "Throwaway", "status": "running", "port": self.port, "url": f"http://127.0.0.1:{self.port}/story-map", "server": server}))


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
    """A lane whose cdd server serves the code in a folder, on the ports files name."""

    def __init__(self, source: Path) -> None:
        self.home = type("ServedHome", (), {"is_installed": True, "source": source})()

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

    def __init__(self, ports: MachinePorts, clock: StoppedClock) -> None:
        super().__init__(NodeScript(Path("app"), "serve.js"), (8778,), ports, ServingLane(Path("served")), clock)
        self._machine = ports
        self.starts = 0

    def _start_detached(self) -> None:
        self.starts += 1
        self._machine.listen(self.ports[0])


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

    def stop(self) -> bool:
        was_running, self.is_running = self.is_running, False
        return was_running

    def start(self) -> int:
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

        with context("and that a chat then started by hand"):
            with before.each:
                self.ports.listen(8778)

            with it("should find it running when started, starting no other"):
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
