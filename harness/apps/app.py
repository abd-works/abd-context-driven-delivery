"""*App*, one CDD web app a person opens beside the chat, the one registry of them, and how far each has got."""
from __future__ import annotations

import hashlib
import logging
import os
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Callable, Iterator
from urllib.parse import urlencode

from harness.agent_tools import agent_toolset
from harness.agent_tools.agent_tools import agent_tool, tool_subject
from harness.agent_tools.progress import report_progress
from harness.agent_tools.tool_call import ToolCall
from harness.installation.data_class import data_field, identity, language_adapter
from harness.installation.json_file import JsonFile, JsonFileUnreadable
from harness.mcp.mcp_annotations import long_call, mcp
from harness.mcp.runtime_build import BUILD_PREFIX
from harness.mcp.server_lanes import ServerLane
from harness.process.lock_file import LockFile, LockFileHeld
from harness.process.orphan_start import OrphanStart
from harness.process.process import ExclusivePort, ProcessNotStopped, RunningProcess
from harness.agent_tools.served_code import MissingFromServedCode

_HOST = "127.0.0.1"
_LOG = logging.getLogger(__name__)
# What a page's link names the project it shows and the chat it sends its failures to by, as every page reads them
# (PROJECT_QUERY and CHAT_QUERY in harness/installation/templates/typescript/cdd-shared.ts).
PROJECT_QUERY = "project"
CHAT_QUERY = "chat"
# A server listening on this machine takes a connection at once: the system completes it, not the server.
PROBE_SECONDS = 0.05
# npm install fetches packages, so it gets most of the ten minutes a call may take; a build takes the same.
NPM_SECONDS = 270
# How many lines of a failed install's output the status row shows.
REASON_LINES = 3
# The loader node runs a TypeScript server with, from the server's own packages.
TYPESCRIPT_LOADER = ("--import", "tsx")
# What an app server's script reads, before its env variable and its ports file, as the port it listens on.
PORT_ARGUMENT = "--port"
# The cdd home a dev-lane app server talks to (panel/apps/guidance_panel/serve-port.ts reads both).
CDD_HOME_ARGUMENT = "--cdd-home"
# What an app server knows of its ports before it first probes them.
NOT_PROBED = object()
# How long an app server answers what it last found on its ports before it probes them again, so a server started or
# stopped by someone else shows on the board within that time.
PROBE_KEPT_SECONDS = 5
# The file in a lane's home that says which folder each app server CDD started runs from (*AppServerStarts*).
APP_SERVER_STARTS = "app-servers.json"
# How long a restarted server has to answer on one of its ports, and how often it is asked.
RESTART_SECONDS = 30
# How long an opener waits for another holding the same app server's port: long enough for a stop and a start.
HOLD_SECONDS = 2 * RESTART_SECONDS + 10
# The lock file's ending beside the record of the app servers a lane started.
LOCK_SUFFIX = ".lock"
RESTART_CHECK_SECONDS = 0.25
# The checkout this module is in, whose app folders an app server finds again in the code its lane's cdd server serves.
CHECKOUT = Path(__file__).resolve().parents[2]


class AppStatus(str, Enum):
    """How far an app has got on this machine."""

    NOT_INSTALLED = "not installed"
    DOWN = "not running"
    RUNNING = "running"


class AppNotRegistered(MissingFromServedCode, KeyError):
    """A call named an app no module registered."""

    def __init__(self, label: str) -> None:
        super().__init__(f"no app is registered as {label}; the apps are {', '.join(app.label for app in APPS.registered)}")
        self.label = label


class AppNotStarted(Exception):
    """An app could not be installed: which app, the output that says why, and the fix."""

    def __init__(self, app: App, reason: str) -> None:
        super().__init__(f"The {app.label} install failed: {reason}. Run npm install in {app.folder}.")
        self.app = app
        self.reason = reason


class AppSourcesUnreadable(JsonFileUnreadable):
    """An app's ``tsconfig.json`` holds something other than a JSON object, so the folders outside it that its build
    imports are not known, and whether it changed since its last install cannot be told."""

    def message(self, path: Path, cause: Exception) -> str:
        return (f"{path}, which names the folders outside the app its build imports, cannot be read ({cause}); write it "
                "as plain JSON, with no comments or trailing commas, and open the app again")


class AppSources:
    """What an app's install reads: the package files npm installs from, and every file its build and its server read,
    which is its folder but for what npm, the build, and its tests write, plus what they import from outside it: each
    folder its ``tsconfig.json`` names in its paths, such as the language adapters (``@cdd``, the generated routes its
    server serves) and the practices' web packages (``@practices``), and each file or folder its registration names
    besides, such as one a server imports by a relative path. Outside its folder only the script, style and JSON files a
    build reads are read, never one in a folder whose name starts with a dot or an underscore (a practice's
    ``_examples``): a practice's guidance and Python sit beside its web package, and a change to them rebuilds no page.
    Each fingerprint is taken over the files' contents, so an install that writes the same adapters again leaves it as
    it was, and an app whose fingerprints match the ones its last install kept needs no npm."""

    PACKAGE_FILES = ("package.json", "package-lock.json")
    # Folders in an app's folder its build does not read: what npm, the build, and its tests write.
    WRITTEN_FOLDERS = frozenset({"node_modules", "dist", "test-results", "playwright-report"})
    # The files outside an app's folder its build and its server can import.
    IMPORTED_SUFFIXES = frozenset({".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".json", ".css"})
    TSCONFIG = "tsconfig.json"

    def __init__(self, folder: Path, imports: tuple[Path, ...] = ()) -> None:
        self._folder = Path(folder)
        self._imports = tuple(Path(path) for path in imports)

    @property
    def packages(self) -> str:
        """The fingerprint of the package files npm installs from."""
        return self._fingerprint_of([self._folder / name for name in self.PACKAGE_FILES])

    @property
    def build(self) -> str:
        """The fingerprint of every file the build and the server read, the package files among them."""
        imported = [path for place in self.imported for path in self._imported_files_in(place)]
        return self._fingerprint_of([*self._files_in(self._folder), *imported])

    @property
    def imported(self) -> tuple[Path, ...]:
        """Each file and folder outside the app its build and its server import: the folders its tsconfig's paths name,
        then those its registration names, each once."""
        return tuple(dict.fromkeys((*self._aliased_folders(), *self._imports)))

    def _aliased_folders(self) -> list[Path]:
        """The folders outside the app, and outside any node_modules, that its tsconfig's paths name, each read from its
        base folder (``baseUrl``), with its trailing wildcard left off."""
        options = JsonFile(self._folder / self.TSCONFIG, AppSourcesUnreadable).read().get("compilerOptions", {})
        base = self._folder / options.get("baseUrl", ".")
        targets = [target for targets in options.get("paths", {}).values() for target in targets]
        named = [(base / target.removesuffix("*").rstrip("/")).resolve() for target in targets]
        inside = self._folder.resolve()
        return [folder for folder in named if not folder.is_relative_to(inside) and "node_modules" not in folder.parts]

    def _files_in(self, folder: Path) -> list[Path]:
        found = []
        for parent, folders, files in os.walk(folder):
            folders[:] = [name for name in folders if name not in self.WRITTEN_FOLDERS and not name.startswith(".")]
            found.extend(Path(parent) / name for name in files)
        return found

    def _imported_files_in(self, place: Path) -> list[Path]:
        """The files a build can import in place, a file or a folder outside the app."""
        if place.is_file():
            return [place]
        found = []
        for parent, folders, files in os.walk(place):
            folders[:] = [name for name in folders if name not in self.WRITTEN_FOLDERS and not name.startswith((".", "_"))]
            found.extend(Path(parent) / name for name in files if Path(name).suffix in self.IMPORTED_SUFFIXES)
        return found

    def _fingerprint_of(self, paths: list[Path]) -> str:
        """A hash over each file's place and contents, in a fixed order; a file not there counts as absent."""
        digest = hashlib.sha256()
        for path in sorted(path for path in paths if path.is_file()):
            digest.update(os.path.relpath(path, self._folder).replace(os.sep, "/").encode())
            digest.update(hashlib.sha256(path.read_bytes()).digest())
        return digest.hexdigest()


class PortProbe:
    """This machine's ports, the one system an app server's status reads: whether something answers on a port."""

    def answers(self, port: int) -> bool:
        with socket.socket() as probe:
            probe.settimeout(PROBE_SECONDS)
            return probe.connect_ex((_HOST, port)) == 0

    def holder(self, port: int) -> RunningProcess | None:
        """The process listening on port here; none when nothing is, or when this machine cannot list who listens."""
        return ExclusivePort(_HOST, port).holder()


class AppServerStartsUnreadable(JsonFileUnreadable):
    """The lane's record of the app servers it started (``app-servers.json``) holds something other than a JSON object,
    so which folder a running server serves is not known; nothing is written over it."""

    def message(self, path: Path, cause: Exception) -> str:
        return (f"{path}, the record of the app servers this lane started, cannot be read ({cause}); remove it, and the "
                "next app.open starts each app server again and writes it anew")




def _command_parts(command_line: str) -> list[str]:
    """The parts of command_line, written with forward slashes, a quoted part kept whole, such as a folder with a space
    in it; split at each space when its quotes do not pair."""
    written = command_line.replace("\\", "/")
    try:
        return shlex.split(written)
    except ValueError:
        return written.replace('"', " ").split()

class AppServerBusy(LockFileHeld):
    """Another opener of the app server on a port held it past the wait (HOLD_SECONDS), so this one neither probed nor
    started it; says which server, by its command and folder, and which port."""

    def __init__(self, server: str, port: int, path: Path, holder: int, waited_seconds: float) -> None:
        self.server = server
        self.port = port
        super().__init__(path, holder, waited_seconds)

    def message(self) -> str:
        return (f"the app server {self.server} on port {self.port} is being opened by process {self.holder}, which did "
                f"not finish in {self.waited_seconds:g} seconds; open it again once that opener ends (it holds {self.path})")


class _AppServerLock(LockFile):
    """The lock file beside the lane's record that one opener of the app server on a port holds, from its probe to the
    record of what it started."""

    def __init__(self, path: Path, server: str, port: int) -> None:
        super().__init__(path, HOLD_SECONDS)
        self._server = server
        self._port = port

    def _refused(self) -> Exception:
        return AppServerBusy(self._server, self._port, self.path, self.holder, self.wait_seconds)


class AppServerStarts:
    """Which folder each app server CDD started runs from, and the process it started, by the server's first port, kept
    in its lane's home (``app-servers.json``), so whoever opens an app next, a cdd server or an install, can tell a
    server running in the folder it would start it in from one left in a build its lane has since left, or one nobody
    recorded starting. A pin deletes the builds no lane serves, and a server left in one serves from a folder that is
    half gone, as the board's server did from runtime-b3f3a0c777c2 (card 11caa2a0a4c0)."""

    def __init__(self, home: Path) -> None:
        self._home = Path(home)
        self._file = JsonFile(self._home / APP_SERVER_STARTS, AppServerStartsUnreadable)

    @contextmanager
    def held(self, port: int, server: str) -> Iterator[None]:
        """Hold the server whose first port is port for one opener, from its probe to the record of what it started,
        so two chats opening one app at once never each start a server and stop the other's: the second finds the
        first's, written down. Each hold is a *LockFile* of its own, beside the record, so two threads exclude each
        other as two processes do; a wait longer than a stop and a start together is refused, naming server, its
        command and folder, and port (*AppServerBusy*)."""
        self._home.mkdir(parents=True, exist_ok=True)
        with _AppServerLock(self._home / f"app-server-{port}{LOCK_SUFFIX}", server, port).held():
            yield

    def started(self, port: int, process: RunningProcess, folder: str) -> None:
        """Write down that the server whose first port is port was started in folder, as process."""
        with self._file.held():
            starts = self._file.read()
            starts[str(port)] = {"folder": folder, "process": process.pid}
            self._file.write(starts)

    def folder_of(self, port: int, process: RunningProcess) -> str | None:
        """The folder the server whose first port is port was started in, when process is the one started there; none
        when nothing was written down for it, or another process was."""
        start = self._file.read().get(str(port))
        if not isinstance(start, dict) or start.get("process") != process.pid:
            return None
        return start.get("folder")


class ServerFinding(Enum):
    """What a server answering on an app server's port is to it: one to replace with its own, one to keep, another
    program's, or one whose folder cannot be read, so whose it is is not known."""

    REPLACE = "replace"
    KEEP = "keep"
    OTHERS = "others"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ServerFound:
    """What a server answering on an app server's port is to it, and the process listening there; none when this
    machine lists none."""

    finding: ServerFinding
    process: RunningProcess | None


class NodeScript:
    """A script node runs in a folder, as an app's server is started: through tsx for a TypeScript one."""

    def __init__(self, folder: Path, script: str) -> None:
        self.folder = Path(folder)
        self.script = script

    @property
    def command(self) -> list[str]:
        """What starts it, run in its folder: node on its script, through tsx for a TypeScript one."""
        loader = list(TYPESCRIPT_LOADER) if self.script.endswith(".ts") else []
        return ["node", *loader, self.script]


class AppServer:
    """The server an app answers from: the script node runs in its folder, and the ports it tries in turn, which are its
    ports file's in the stable lane and lie one offset above them in the dev lane, the lane the cdd server running here
    serves. The chat that opens an app starts it, as long as that chat lasts, so this says how; two apps the same server
    serves, as the board's server serves the Story UI editor, share one."""

    def __init__(self, script: NodeScript, ports: tuple[int, ...], probe: PortProbe | None = None, lane: ServerLane | None = None, clock: Callable[[], float] = time.monotonic,
                 starter: OrphanStart | None = None) -> None:
        self._file_ports = tuple(ports)
        self._starter = starter or OrphanStart()
        self._probe = probe or PortProbe()
        self._clock = clock
        # The port the last probe found answering, none when nothing did; NOT_PROBED until the first probe.
        self._answering: int | None | object = NOT_PROBED
        self._probed_at = 0.0
        self._lane = lane or ServerLane.from_home()
        self._checkout_script = script
        # What the last start left on its port without knowing whose it is, said to whoever opens the app while that
        # process still holds the port: the port, the process and what is said; none when it left nothing so.
        self._left_running: tuple[int, int, str] | None = None
        # The process last found listening on a port for the warning, by port, with when it was asked (``_holder_on``).
        self._holder_seen: tuple[int, float, RunningProcess | None] | None = None

    @property
    def _script(self) -> NodeScript:
        """The script in the code its lane's cdd server serves now, so it runs that code whoever starts it: an install
        run from a checkout starts the board from the pinned runtime, as the cdd server does. It is read from the lane's
        runtime record each time, since an install stops the servers, pins a new build and then starts them again: a
        script kept from before the pin started the board in the build the pin was deleting. A script outside this
        checkout, such as a spec's, or one the served code does not hold, runs where it is."""
        script, home = self._checkout_script, self._lane.home
        if not home.is_installed or not script.folder.resolve().is_relative_to(CHECKOUT):
            return script
        served = home.source / script.folder.resolve().relative_to(CHECKOUT)
        return NodeScript(served, script.script) if (served / script.script).is_file() else script

    @property
    def _starts(self) -> AppServerStarts:
        return AppServerStarts(Path(self._lane.home.folder))

    @property
    def ports(self) -> tuple[int, ...]:
        """The ports it tries in turn in the lane the cdd server running here serves."""
        return self._lane.app_ports(self._file_ports)

    @property
    @data_field
    def folder(self) -> str:
        """The folder it runs in, written with forward slashes, as a chat starts it there."""
        return self._script.folder.as_posix()

    @property
    @data_field
    def command(self) -> list[str]:
        """What starts it, run in its folder: node on its script, through tsx for a TypeScript one, naming the first of
        its ports and its lane's home when they are not its ports file's, so it listens on its lane's port and talks to
        its lane's server whatever environment starts it."""
        if self.ports == self._file_ports:
            return self._script.command
        return [*self._script.command, PORT_ARGUMENT, str(self.ports[0]), CDD_HOME_ARGUMENT, self._lane.home.folder.as_posix()]

    @property
    def port(self) -> int | None:
        """The first of its ports that answered when last probed; none while it is not running. Its ports are probed
        the first time this is asked, again once that answer is PROBE_KEPT_SECONDS old, and each time it is started or
        stopped, so a board drawn many times asks the machine seldom: on Windows each probe of a closed port waits out
        its whole timeout."""
        if self._answering is NOT_PROBED or self._clock() - self._probed_at > PROBE_KEPT_SECONDS:
            return self._probed()
        return self._answering

    def _probed(self) -> int | None:
        """Probe its ports now and keep the first that answers, none when none does."""
        self._answering = next((port for port in self.ports if self._probe.answers(port)), None)
        self._probed_at = self._clock()
        return self._answering

    def restart(self) -> bool:
        """Stop the server while it runs and start it again in its folder, so it serves the code an install just
        wrote: a server keeps the routes and the built page it started with, and answers a path it does not know with
        another app's page. The server started again runs on its own, past the install. A server that is not running
        is left for the chat that opens its app to start; answers whether it restarted. Its port is held throughout
        (``AppServerStarts.held``)."""
        with self._starts.held(self.ports[0], self._named):
            if not self._stopped():
                return False
            self._started()
            return True

    def start(self) -> int:
        """Start it in its folder on its own, so it outlives whoever started it and opens no console window, and wait
        until it answers; answers the port it answers on. Its ports are probed afresh: a server found answering is kept
        unless it is to be replaced (``_found_on``). Its port is held from the probe to the record of what it
        started, so a second opener at the same moment finds this one's server."""
        with self._starts.held(self.ports[0], self._named):
            return self._started()

    def _started(self) -> int:
        self._left_running = None
        running = self._probed()
        if running is not None:
            found = self._found_on(running)
            if found.finding is not ServerFinding.REPLACE:
                self._leave_running(running, found)
                return running
            self._stopped()
        try:
            started = self._start_detached()
        except OSError as failed:
            raise AppServerNotRestarted(self, f"{' '.join(self.command)} did not start: {failed}") from failed
        self._starts.started(self.ports[0], started, self.folder)
        self._wait_until(lambda: self._probed() is not None, f"nothing answered on {', '.join(map(str, self.ports))} within {RESTART_SECONDS} s")
        return self._answering

    def _found_on(self, port: int) -> ServerFound:
        """What the server answering on port is to this one, asked without changing anything: to replace, one written
        down as started in another folder, such as a build its lane has left, or one nobody wrote down that runs this
        app's own script from one of its own folders; unknown, one nobody wrote down whose script is named only
        relatively by a process whose working folder the system does not say; else to keep: another program, one this
        machine lists no process for, which cannot be stopped, or the process asking, as a spec standing in for a server
        is, since stopping it would stop whoever asked."""
        listening = self._probe.holder(port)
        if listening is None or listening.pid == os.getpid():
            return ServerFound(ServerFinding.KEEP, None)
        recorded = self._starts.folder_of(self.ports[0], listening)
        if recorded is not None:
            return ServerFound(ServerFinding.REPLACE if recorded != self.folder else ServerFinding.KEEP, listening)
        own = self._runs_own_script(listening)
        if own is None:
            return ServerFound(ServerFinding.UNKNOWN, listening)
        return ServerFound(ServerFinding.REPLACE if own else ServerFinding.OTHERS, listening)

    def _leave_running(self, port: int, found: ServerFound) -> None:
        """Leave the server found on port running: a server whose folder cannot be read is told to whoever opens the
        app (``left_running``), since it may serve code from before the last install, and another program is logged."""
        listening = found.process
        if found.finding is ServerFinding.UNKNOWN and listening is not None:
            _LOG.warning("left running on port %s, process %s, as the folder it works in cannot be read, so whether it is the "
                         "server of %s is not known: %s", port, listening.pid, self.folder, listening.command_line)
            self._left_running = (port, listening.pid,
                                  f"port {port} is held by process {listening.pid}, which was left running because the folder "
                                  f"it works in cannot be read, so it may serve code from before the last install: stop "
                                  f"process {listening.pid} and open the app again to start the current code")
        elif found.finding is ServerFinding.OTHERS and listening is not None:
            _LOG.warning("left running on port %s, process %s, as it is not the server of %s: %s", port, listening.pid, self.folder,
                         listening.command_line or "its command line cannot be read")

    def _runs_own_script(self, listening: RunningProcess) -> bool | None:
        """Whether listening runs this server's script from one of its own folders (``_is_own_script``): the script its
        command line names by a whole path, or else as named from the folder the process works in. Another project
        holds a script of the same name, such as the Graph app's start.ts, and its server is not this one's. None when
        the script is named only relatively and the system does not say which folder the process works in: whose
        server it is is then not known, and it is left running, since stopping another project's would end its page."""
        script = self._script.script.replace("\\", "/")
        named = [part for part in _command_parts(listening.command_line) if part == script or part.endswith(f"/{script}")]
        working = listening.working_folder
        unknown = False
        for part in named:
            if Path(part).is_absolute():
                ran = Path(part)
            elif working:
                ran = Path(working) / part
            else:
                unknown = True
                continue
            if self._is_own_script(ran):
                return True
        return None if unknown else False

    def _is_own_script(self, ran: Path) -> bool:
        """Whether ran is this server's script in one of its own folders: the one it starts it in, the checkout's, or
        the same folder in a build of its lane (``runtime-<commit>`` in its lane's home), such as one a pin has left. A
        script below its folder, as the board's packages/session-board/serve.ts is, is compared whole. Both sides are
        read through every link to their real path, so a folder reached through a link or a short name such as JEFFA~1
        is the same folder."""
        def said(path: Path) -> str:
            return os.path.normcase(os.path.realpath(path))

        seen = said(ran)
        if seen in {said(self._script.folder / self._script.script), said(self._checkout_script.folder / self._checkout_script.script)}:
            return True
        checkout_folder = self._checkout_script.folder.resolve()
        if not checkout_folder.is_relative_to(CHECKOUT):
            return False
        inside = checkout_folder.relative_to(CHECKOUT) / self._checkout_script.script
        if len(Path(seen).parents) < len(inside.parts):
            return False
        build = Path(seen).parents[len(inside.parts) - 1]
        return (said(build / inside) == seen and build.name.startswith(BUILD_PREFIX)
                and said(build.parent) == said(Path(self._lane.home.folder)))

    @property
    def _named(self) -> str:
        """This server as a refusal names it: its command, in its folder."""
        return f"{' '.join(self.command)} in {self.folder}"

    def _start_detached(self) -> RunningProcess:
        """Start it as an orphan process, apart from the process tree of whoever asked: the cdd server that opens an
        app is ended with its whole tree when its lane replaces it, and a server it started as its own child went with
        it, leaving the page with nothing to call."""
        return self._starter.start(self.command, self._script.folder)

    def stop(self) -> bool:
        """Stop the server while it runs, so an install can replace the code it serves; the chat that next opens its app
        starts it again. A server that is not running needs nothing; answers whether one was stopped. Its port is held
        while it stops, so no opener starts one meanwhile."""
        with self._starts.held(self.ports[0], self._named):
            return self._stopped()

    def _stopped(self) -> bool:
        # Whatever the last start left running is gone once nothing answers or the stop has worked, and its process
        # number may be given to another; a stop that fails leaves it answering, and the warning with it.
        port = self._probed()
        if port is None:
            self._left_running = None
            return False
        listening = self._probe.holder(port)
        if listening is None:
            raise AppServerNotRestarted(self, f"nothing this machine lists is listening on port {port}")
        try:
            listening.stop(RESTART_SECONDS)
        except ProcessNotStopped as held:
            raise AppServerNotRestarted(self, str(held)) from held
        self._wait_until(lambda: self._probed() is None, f"it still answers on port {port} after it was stopped")
        self._left_running = None
        return True

    def _wait_until(self, done: Callable[[], bool], reason: str) -> None:
        deadline = time.monotonic() + RESTART_SECONDS
        while not done():
            if time.monotonic() > deadline:
                raise AppServerNotRestarted(self, reason)
            time.sleep(RESTART_CHECK_SECONDS)

    @property
    def left_running(self) -> str | None:
        """What the last start left answering on its port without knowing whether it is this app's server, since the
        folder its process works in cannot be read: its port and process, that it may serve code from before the last
        install, and to stop it so the current code starts; none when the last start left nothing so, or once nothing
        answers on the port or another process is listed there, as after the person stops it by hand, so the next health
        report says nothing of it. A machine that does not say who listens keeps it while the port answers, since the
        old server may still be there."""
        if self._left_running is None:
            return None
        port, process, said = self._left_running
        if self.port != port:
            return None
        holder = self._holder_on(port)
        return None if holder is not None and holder.pid != process else said

    def _holder_on(self, port: int) -> RunningProcess | None:
        """The process listening on port, asked of the machine again once the last answer is PROBE_KEPT_SECONDS old, so
        the reads of one health report, which reads a server two apps share twice, ask it once; none when the machine
        does not say."""
        if self._holder_seen is None or self._holder_seen[0] != port or self._clock() - self._holder_seen[1] > PROBE_KEPT_SECONDS:
            self._holder_seen = (port, self._clock(), self._probe.holder(port))
        return self._holder_seen[2]


class AppServerNotRestarted(Exception):
    """A running app server could not be restarted: which server, why, and how to start it by hand."""

    def __init__(self, server: AppServer, reason: str) -> None:
        super().__init__(f"{' '.join(server.command)} was not restarted: {reason}. Stop it and run that command in {server.folder}.")
        self.server = server


class NpmRun:
    """What one npm command did: its exit code and what it printed."""

    def __init__(self, code: int, stdout: str = "", stderr: str = "") -> None:
        self.code = code
        self.stdout = stdout
        self.stderr = stderr


class NpmNotFound(Exception):
    """npm is not on the PATH."""


class NpmTooSlow(Exception):
    """An npm command outlasted its time limit and was stopped."""

    def __init__(self, seconds: float) -> None:
        super().__init__(f"took longer than {seconds:g} s")


class Npm:
    """npm, the one system an app's install calls: one command run in an app's folder, within a time limit. On Windows
    npm is a launcher that starts node, so a command over its limit is stopped with every process it started; stopping
    only the launcher would leave node holding its output open, and the wait for that output would not end."""

    def __init__(self, seconds: float = NPM_SECONDS) -> None:
        self.seconds = seconds

    def run(self, folder: Path, *arguments: str) -> NpmRun:
        """Run npm with arguments in folder and answer what it did."""
        npm = shutil.which("npm")
        if npm is None:
            raise NpmNotFound()
        process = subprocess.Popen(
            [npm, *arguments], cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace"
        )
        try:
            stdout, stderr = process.communicate(timeout=self.seconds)
        except subprocess.TimeoutExpired as slow:
            self._stop_process(process.pid)
            process.communicate()
            raise NpmTooSlow(self.seconds) from slow
        return NpmRun(process.returncode, stdout, stderr)

    def _stop_process(self, process: int) -> None:
        """Stop the process, and on Windows the ones it started. Elsewhere only the process itself: a server a chat
        started shares the chat's process group, so stopping the group would stop the chat too."""
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/PID", str(process), "/T", "/F"], capture_output=True)
            return
        os.kill(process, signal.SIGTERM)


class PackageNotInstalled(Exception):
    """An app's package could not be installed, and the output that says why."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


# The folder beside a lane's builds that holds what they share (*SharedPackages*).
SHARED_PACKAGES = "packages"


class SharedPackages:
    """What every runtime build of a lane shares, in one folder beside the builds (``~/.cdd/packages``): each app's
    ``node_modules`` kept once for each fingerprint of its package files, and each built page's ``dist`` once for each
    fingerprint of what its build reads, and a build's own folder a directory junction to the one kept. A pin whose
    package files or page sources did not change then runs no npm and writes nothing again, and removing an old build
    removes only its junctions: a build installing its own put the same 1.6 GB on disk for every pin, and removing it
    deleted that file by file. Each is kept under the stamp its install writes (``AppPackage.PACKAGES_STAMP``,
    ``AppPackage.BUILD_STAMP``): the stamp's folder is what is kept, and its text the fingerprint."""

    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder)

    def holds(self, stamp: Path, fingerprint: str) -> bool:
        """Whether what stamp's folder holds, made from fingerprint, is kept here whole: its stamp is written last."""
        kept = self._kept(stamp, fingerprint) / stamp.name
        return kept.is_file() and kept.read_text(encoding="utf-8") == fingerprint

    def link(self, folder: Path, stamp: Path, fingerprint: str) -> None:
        """Make stamp's folder in folder a junction to the one kept for fingerprint."""
        made = folder / stamp.parent
        _remove_link(made)
        shutil.rmtree(made, ignore_errors=True)
        _link_folder(self._kept(stamp, fingerprint), made)

    def keep(self, folder: Path, stamp: Path, fingerprint: str) -> None:
        """Move stamp's folder, which npm just made in folder from fingerprint, here, and link folder to it; when another
        install kept one first, link to that and remove the one just made."""
        made = folder / stamp.parent
        kept = self._kept(stamp, fingerprint)
        if not self.holds(stamp, fingerprint):
            kept.parent.mkdir(parents=True, exist_ok=True)
            shutil.rmtree(kept, ignore_errors=True)
            os.replace(made, kept)
        self.link(folder, stamp, fingerprint)

    def _kept(self, stamp: Path, fingerprint: str) -> Path:
        return self.folder / fingerprint / stamp.parent


def _link_folder(target: Path, link: Path) -> None:
    """Make link a directory junction to target on Windows, which needs no administrator, else a symbolic link."""
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
        return
    link.symlink_to(target, target_is_directory=True)


def _remove_link(path: Path) -> None:
    """Remove the junction or symbolic link at path, never what it points to; a real folder or nothing is left as is."""
    if path.is_junction() or path.is_symlink():
        os.unlink(path)


class AppPackage:
    """The npm package an app installs from: its folder, its ``package.json``, what its install reads (*AppSources*:
    its own folder and the folders outside it its build imports, such as the language adapters), and npm, which
    installs it and builds its page. It installs itself, and keeps the fingerprint of what each install read beside what
    that install wrote, so an install with nothing changed takes no npm."""

    # The fingerprints the last install kept, each beside what it describes, so removing either folder forgets it.
    PACKAGES_STAMP = Path("node_modules") / ".cdd-packages"
    BUILD_STAMP = Path("dist") / ".cdd-build"
    # A package that builds no page, such as the Graph's, which its server serves through vite, keeps its sources'
    # fingerprint beside its packages, so a change to its server's code still counts as a change.
    SOURCES_STAMP = Path("node_modules") / ".cdd-sources"

    def __init__(self, folder: Path, imports: tuple[Path, ...] = (), npm: Npm | None = None, shared: SharedPackages | None = None) -> None:
        self.folder = Path(folder)
        self.imports = tuple(Path(path) for path in imports)
        self.file = JsonFile(self.folder / "package.json")
        self.sources = AppSources(self.folder, self.imports)
        self.npm = npm or Npm()
        # The packages a runtime build links to instead of installing its own; none for a checkout's own install.
        self.shared = shared

    def in_build_of(self, checkout: Path, build: Path, shared: SharedPackages | None = None) -> AppPackage:
        """This package as a build of checkout holds it, such as a pinned runtime ``runtime-<commit>``: its folder and the
        folders its build imports, each moved from checkout to the same place in build, so an install made from a
        checkout installs the packages the server running the build starts its apps from, linked from shared when
        given. A folder outside checkout stays where it is."""
        moved = [_moved(path, Path(checkout).resolve(), Path(build)) for path in (self.folder, *self.imports)]
        return AppPackage(moved[0], tuple(moved[1:]), self.npm, shared)

    @property
    def is_installed(self) -> bool:
        """Its packages are in its folder, and so is its built page when it builds one."""
        if not self.file.exists() or not (self.folder / "node_modules").is_dir():
            return False
        return not self._builds_a_page or (self.folder / "dist").is_dir()

    @property
    def is_current(self) -> bool:
        """Installed, and nothing its install reads has changed since: its packages match the package files, and its
        built page, when it builds one, matches its sources."""
        if not self.is_installed or not self._is_stamped(self.PACKAGES_STAMP, self.sources.packages):
            return False
        return self._is_stamped(self._sources_stamp, self.sources.build)

    def install(self, label: str) -> None:
        """Install the packages, then build the page when the package builds one, each only when what it reads changed
        since the last install; label names the app in the progress it reports. Raises *PackageNotInstalled* with the
        reason when npm fails or leaves it not installed."""
        if not self.file.exists():
            raise PackageNotInstalled(f"{self.folder} holds no package.json, so the {label} app is not there yet")
        self._install_packages(label)
        if self._builds_a_page:
            self._build_page(label)
        else:
            self._stamp(self.SOURCES_STAMP, self.sources.build)
        # a chat starts only an installed app, so an install that leaves it not installed is a failed one.
        if not self.is_installed:
            raise PackageNotInstalled(f"npm left {self.folder} without its packages or its built page")

    def _install_packages(self, label: str) -> None:
        if self._is_stamped(self.PACKAGES_STAMP, self.sources.packages):
            report_progress(f"{label}: packages unchanged in {self.folder}")
            return
        if self._linked(label, self.PACKAGES_STAMP, self.sources.packages):
            return
        report_progress(f"{label}: npm install in {self.folder}")
        self._npm("install")
        # npm install may rewrite the lock file, so the fingerprint is taken after it.
        self._kept_after(self.PACKAGES_STAMP, self.sources.packages)

    def _build_page(self, label: str) -> None:
        sources = self.sources.build
        if self._is_stamped(self.BUILD_STAMP, sources):
            report_progress(f"{label}: page unchanged in {self.folder}")
            return
        if self._linked(label, self.BUILD_STAMP, sources):
            return
        report_progress(f"{label}: npm run build in {self.folder}")
        self._npm("run", "build")
        self._kept_after(self.BUILD_STAMP, sources)

    def _linked(self, label: str, stamp: Path, fingerprint: str) -> bool:
        """Link stamp's folder from the shared one kept for fingerprint, when there is one; whether it was linked. When it
        was not, the junction a build had there is removed, so npm writes a folder of this package's own, never into one
        another build links to."""
        if self.shared is not None and self.shared.holds(stamp, fingerprint):
            report_progress(f"{label}: {stamp.parent} linked from {self.shared.folder}")
            self.shared.link(self.folder, stamp, fingerprint)
            return True
        _remove_link(self.folder / stamp.parent)
        return False

    def _kept_after(self, stamp: Path, fingerprint: str) -> None:
        """Stamp what npm just made with fingerprint, and keep it in the shared folder for the next build, when shared."""
        self._stamp(stamp, fingerprint)
        if self.shared is not None:
            self.shared.keep(self.folder, stamp, fingerprint)

    def _is_stamped(self, stamp: Path, fingerprint: str) -> bool:
        kept = self.folder / stamp
        return kept.is_file() and kept.read_text(encoding="utf-8") == fingerprint

    def _stamp(self, stamp: Path, fingerprint: str) -> None:
        kept = self.folder / stamp
        if kept.parent.is_dir():
            kept.write_text(fingerprint, encoding="utf-8")

    @property
    def _sources_stamp(self) -> Path:
        return self.BUILD_STAMP if self._builds_a_page else self.SOURCES_STAMP

    @property
    def _builds_a_page(self) -> bool:
        return "build" in self.file.read().get("scripts", {})

    def _npm(self, *arguments: str) -> None:
        try:
            ran = self.npm.run(self.folder, *arguments)
        except NpmNotFound as missing:
            raise PackageNotInstalled("npm is not on the PATH: install Node.js") from missing
        except NpmTooSlow as slow:
            raise PackageNotInstalled(f"npm {' '.join(arguments)} {slow}") from slow
        if ran.code != 0:
            raise PackageNotInstalled(self._reason_of(ran.stderr or ran.stdout) or f"npm {' '.join(arguments)} exited with {ran.code}")

    def _reason_of(self, output: str) -> str:
        """The lines of a failed step's output that say why: the first error lines npm and node print, such as
        ``npm error code ENOENT``, else its last lines."""
        lines = output.strip().splitlines()
        errors = [line for line in lines if "err" in line.lower()]
        return "\n".join(errors[:REASON_LINES] if errors else lines[-REASON_LINES:])


def _moved(path: Path, checkout: Path, build: Path) -> Path:
    """path moved from checkout to the same place in build; a path outside checkout stays as it is."""
    resolved = path.resolve()
    return build / resolved.relative_to(checkout) if resolved.is_relative_to(checkout) else path


class AppPage:
    """Where an app's page answers: the server that serves it and its path there. Two apps one server serves each have
    a page of their own on it, as the CDD Kanban and the Story UI editor do on the board's server."""

    def __init__(self, server: AppServer, path: str = "/") -> None:
        self.server = server
        self.path = path

    def linked_for(self, call: ToolCall) -> AppPage:
        """This page as a link for the chat that made call: naming the project it works on (``project``) and the chat
        itself (``chat``), so the page shows that project and sends its failures to that chat; this page itself for a
        call that names neither. The chat bar sets both again in the link it builds from it, replacing, not adding."""
        query = {name: value for name, value in ((PROJECT_QUERY, str(call.project or "")), (CHAT_QUERY, call.chat_id)) if value}
        return AppPage(self.server, f"{self.path}?{urlencode(query)}") if query else self


class StoppedAppServers:
    """The app servers an install stopped so it could replace the code they serve, each with the labels of the apps it
    serves, to start again on that code once the install is done: nobody else starts a server a person started by hand,
    so a board left stopped stays down until someone starts it by hand."""

    def __init__(self, stopped: dict[AppServer, list[str]]) -> None:
        self._stopped = stopped

    @property
    def labels(self) -> list[str]:
        """The apps whose server was stopped, in the order registered."""
        return [label for labels in self._stopped.values() for label in labels]

    def start_again(self) -> list[str]:
        """Start each stopped server again and say how each went: its apps and the port it answers on, or why it did
        not start and how to start it by hand. One that does not start leaves the others to start."""
        return [self._started(server, labels) for server, labels in self._stopped.items()]

    def _started(self, server: AppServer, labels: list[str]) -> str:
        try:
            return f"{', '.join(labels)} on {server.start()}"
        except AppServerNotRestarted as failed:
            return f"{', '.join(labels)} did not start: {failed}"


class Apps:
    """The one registry of apps: each module that owns an app makes it once and registers it here."""

    def __init__(self) -> None:
        self._apps: list[App] = []

    def register(self, app: App) -> None:
        """Register app; registering a label again replaces the earlier app rather than listing it twice."""
        place = next((index for index, held in enumerate(self._apps) if held.label == app.label), len(self._apps))
        self._apps[place : place + 1] = [app]

    @property
    def registered(self) -> list[App]:
        """Every app registered, in the order registered."""
        return list(self._apps)

    def stop_servers(self) -> StoppedAppServers:
        """Stop every app's server that runs, so an install can replace the code it serves; two apps one server serves,
        as the Kanban and the Story UI share the board's, stop it once. Answers the servers stopped, to start again."""
        stopped: dict[AppServer, list[str]] = {}
        for app in self._apps:
            if app.server in stopped:
                stopped[app.server].append(app.label)
            elif app.server.stop():
                stopped[app.server] = [app.label]
        return StoppedAppServers(stopped)

    def sharing_server_with(self, app: App) -> list[App]:
        """app, then every other registered app its server serves, as the board's server serves the Kanban and the Story
        UI: the server runs from one of their packages, so opening any of them needs all of them installed."""
        return [app, *(held for held in self._apps if held.server is app.server and held is not app)]

    def install_into(self, checkout: Path, build: Path, shared: SharedPackages | None = None) -> list[str]:
        """Install each registered app's package in build, a build of checkout such as the runtime a pin just made, when
        the build holds the package, so the first chat to open an app there finds it ready, linking the packages from
        shared when given; says how each went. One that fails leaves the others to install, and is installed again by
        the chat that opens it."""
        packages = [(app, app.package.in_build_of(checkout, build, shared)) for app in self._apps]
        return [self._installed(app, package) for app, package in packages if package.file.exists()]

    def _installed(self, app: App, package: AppPackage) -> str:
        try:
            package.install(app.label)
        except PackageNotInstalled as failed:
            return f"{app.label} not installed in {package.folder}: {failed.reason}"
        return f"{app.label} installed in {package.folder}"

    def named(self, label: str) -> App:
        """The registered app whose label is label, whatever its case and the spaces around it; one no module
        registered is refused."""
        wanted = label.strip().casefold()
        found = next((app for app in self._apps if app.label.casefold() == wanted), None)
        if found is None:
            raise AppNotRegistered(label)
        return found


APPS = Apps()


@identity("label")
@language_adapter(language="typescript")
@agent_toolset
class App:
    """*App* is one CDD web app a person opens beside the chat: the Story UI editor, the Graph app, or the CDD Kanban.
    The module that owns each app makes it once, keeps it, and registers it; *App* keeps the one registry of them."""

    # open answers an app installed and its server running, or refuses.
    # status is read from the folder each time it is asked, and from what its server last found on its ports, which it
    # probes again once that is a few seconds old and each time it starts or stops.

    def __init__(self, label: str, package: AppPackage, page: AppPage) -> None:
        self._label = label
        self.package = package
        self.folder = package.folder
        self._server = page.server
        self._page = page
        self.page = page.path

    def register(self) -> App:
        """Register this app in the one registry of apps; registering a label again replaces the earlier app."""
        APPS.register(self)
        return self

    @classmethod
    @tool_subject
    def load(cls, app: str) -> App:
        """The registered app whose label is app, such as Kanban; one no module registered is refused."""
        return APPS.named(app)

    @property
    @data_field
    def label(self) -> str:
        return self._label

    @property
    @data_field
    def status(self) -> AppStatus:
        if not self.package.is_installed:
            return AppStatus.NOT_INSTALLED
        return AppStatus.DOWN if self.port is None else AppStatus.RUNNING

    @property
    @data_field
    def port(self) -> int | None:
        """The port its server answers on; none while it is not running."""
        return self._server.port

    @property
    @data_field
    def url(self) -> str:
        """Where its page answers: on the port that answers, else on the first port its server starts on."""
        return f"http://{_HOST}:{self.port or self._server.ports[0]}{self.page}"

    @property
    @data_field
    def server(self) -> AppServer:
        return self._server

    @mcp
    @agent_tool
    def open(self, *, call: ToolCall) -> App:
        """Ready the app to open beside the chat: install it again when anything its install reads has changed, and
        restart its server when one runs, so it serves the new code; start its server when none runs, so an app an
        install or a restart left stopped answers whoever opens it, a chat bar or an agent; then answer it with its
        server and a url naming the chat that called and the project it works on, so the page sends its failures to that
        chat. The registered app keeps its own url: the answer is this app on the call's page. An unchanged app opens
        with no npm. Its server may run from another app's package, as the board's server runs from the Kanban's when the
        Story UI is opened, so every app that server serves is installed again when it changed."""
        changed = [app for app in APPS.sharing_server_with(self) if not app.package.is_current]
        for app in changed:
            app.install()
        if changed:
            self._server.restart()
        self._server.start()
        return App(self.label, self.package, self._page.linked_for(call))

    @long_call
    @mcp
    @agent_tool
    def install(self) -> App:
        """Install the app's packages, then build its page when its package builds one; a page open on it loads the new
        build. Each step runs only when what it reads changed since the last install, so an unchanged app takes no npm."""
        try:
            self.package.install(self.label)
        except PackageNotInstalled as failed:
            raise AppNotStarted(self, failed.reason) from failed
        return self

    @property
    @data_field
    def left_running(self) -> str | None:
        """What app.open left answering on the app's port without knowing whether it is the app's server, said to the
        chat that opened it, since the person would otherwise go on using code from before the last install with no
        sign (*AppServer.left_running*); none when it left nothing so."""
        return self._server.left_running
