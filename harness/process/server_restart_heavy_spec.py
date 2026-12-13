"""Heavy: a real server restarted onto code that does not start leaves its lane with the server it replaced running
again, never with no server, and the restart fails saying so. A stable pin stopped the lane's server, the new one did
not start, and every chat lost the lane (install-failures.md, 2026-12-07).

The server is a small Python that holds its port, started for real through the launcher with no console window; only
which code it runs changes between the two starts."""
import os
import shutil
import socket
import sys
from pathlib import Path

from expects import be_none, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.process.capped_log_file import CappedLogFile
from harness.process.process import ExclusivePort, RunningProcess
from harness.process.server_daemon import RunningServer, ServerDaemon, ServerRestartFailed
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_HOST = "127.0.0.1"
# The server: it holds its port until it is stopped.
_HOLDS_PORT = "import socket, sys, time; s = socket.socket(); s.bind(('127.0.0.1', int(sys.argv[1]))); s.listen(); time.sleep(120)"
# Code that starts but never holds its port, as a server that fails on import does.
_NEVER_ANSWERS = "import time; time.sleep(120)"


def _restarted_despite_failing(server: ServerDaemon) -> None:
    """Restart server, letting the failure it raises go, to look at the lane after it."""
    try:
        server.restart()
    except ServerRestartFailed:
        pass


def _free_port() -> int:
    probe = socket.socket()
    probe.bind((_HOST, 0))
    port = probe.getsockname()[1]
    probe.close()
    return port


class _PortServer(ServerDaemon):
    """A server that answers by holding its port, running the code it is given."""

    START_SECONDS = 5

    def __init__(self, folder: Path, port: int) -> None:
        super().__init__(ExclusivePort(_HOST, port), CappedLogFile(folder / "server.log"))
        self.folder = folder
        self.code = [sys.executable, "-c", _HOLDS_PORT, str(port)]

    def __str__(self) -> str:
        return "the port server"

    def running(self) -> RunningServer | None:
        holder = self._port.holder()
        # Windows' table of listening sockets can name a process for a moment after it ended.
        return RunningServer(holder, self.folder) if holder is not None and holder.alive else None

    def _command(self) -> list[str]:
        return self.code

    def _folder(self) -> Path:
        return self.folder

    def _environment(self) -> dict[str, str]:
        return dict(os.environ)


with description("a lane's server restarted onto code that does not start") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="server-restart-"))
        self.server = _PortServer(self.folder, _free_port())
        self.server.ensure()
        self.replaced_start = self.server.process.running

    with after.each:
        self.server.stop("the spec ended")
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that the launcher cannot start"):
        with before.each:
            self.server.code = [str(self.folder / "no-python" / "python.exe"), "-c", "pass"]

        with it("should fail with ServerRestartFailed, saying the server it replaced runs again"):
            expect(lambda: self.server.restart()).to(raise_error(ServerRestartFailed, contain("started again")))

        with it("should leave the lane with a server answering on its port"):
            _restarted_despite_failing(self.server)
            expect(self.server.running()).not_to(be_none)

        # A stop that ended only the server left the small Python of the virtual environment that started it running.
        with it("should leave no process of the server it replaced running"):
            _restarted_despite_failing(self.server)
            expect(self.replaced_start.alive).to(equal(False))

    with context("that starts but never answers"):
        with before.each:
            self.server.code = [sys.executable, "-c", _NEVER_ANSWERS]

        with it("should fail with ServerRestartFailed, saying the server it replaced runs again"):
            expect(lambda: self.server.restart()).to(raise_error(ServerRestartFailed, contain("started again")))

        with it("should leave the lane with a server answering on its port"):
            _restarted_despite_failing(self.server)
            expect(self.server.running()).not_to(be_none)

        with it("should stop the code that never answered"):
            _restarted_despite_failing(self.server)
            stopped = [line for line in self.server.log.path.read_text(encoding="utf-8").splitlines() if "it did not answer once started" in line]
            expect(RunningProcess(int(stopped[0].split("pid ")[1].split(" ")[0])).alive).to(equal(False))
