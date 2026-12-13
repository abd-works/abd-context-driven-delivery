"""A long-running server started on demand: a start when one already answers starts nothing, a start that never answers
reports the log's last lines, and a stop ends the process that answers, else the one its pid file names, never another
program holding its port. The server is a double that starts no process and opens no socket; each daemon's heavy spec
runs the real one."""
import os
import shutil
from pathlib import Path

from expects import be_none, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.process.capped_log_file import CappedLogFile
from harness.process.launcher import LaunchedProcess
from harness.process.process import RunningProcess
from harness.process.server_daemon import RunningServer, ServerDaemon, ServerDidNotStart, ServerFolderMissing, ServerPortHeldByAnother
from space.session.spec_support.spec_folders import SPEC_FOLDERS


# The process ids the doubles name: the server already running, and the one a start spawns.
_RUNNING_PID = 4242
_SPAWNED_PID = 5151


class _RecordingProcess(RunningProcess):
    """A process that records that it was asked to stop."""

    def __init__(self) -> None:
        super().__init__(_RUNNING_PID)
        self.stopped = False

    def stop(self, wait_seconds: float) -> None:
        self.stopped = True


class _Port:
    """The server's port, naming one holder."""

    def __init__(self, holder: RunningProcess | None) -> None:
        self.port = 47998
        self._holder = holder

    def holder(self) -> RunningProcess | None:
        return self._holder


class _Started(LaunchedProcess):
    """The process the server's own start started, or none."""

    def __init__(self, named: RunningProcess | None) -> None:
        super().__init__("the double server", Path("server.pid"))
        self.named = named

    @property
    def running(self) -> RunningProcess | None:
        return self.named

    def stop(self, wait_seconds: float) -> None:
        if self.named is not None:
            self.named.stop(wait_seconds)


class _Daemon(ServerDaemon):
    """A server that answers once it was started, when it starts at all; one that never does is waited for not at all."""

    def __init__(self, log: CappedLogFile, port: _Port, comes_up: bool) -> None:
        super().__init__(port, log)
        self.process = _Started(None)
        self.answering: RunningServer | None = None
        self.spawned = 0
        self._comes_up = comes_up
        self.START_SECONDS = 1 if comes_up else 0

    def __str__(self) -> str:
        return "the double server"

    def running(self) -> RunningServer | None:
        return self.answering

    def spawn(self) -> RunningProcess:
        self.spawned += 1
        if self._comes_up:
            self.answering = RunningServer(_RecordingProcess(), Path("served"))
        return RunningProcess(_SPAWNED_PID)

    def _command(self) -> list[str]:
        return []

    def _folder(self) -> Path:
        return Path(".")

    def _environment(self) -> dict[str, str]:
        return dict(os.environ)


def _lines_logged(log: CappedLogFile) -> list[str]:
    """The lines written to the log, each without the time it starts with."""
    return [line.split(" ", 1)[1] for line in log.path.read_text(encoding="utf-8").splitlines()]


with description("a long-running server") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="server-daemon-"))
        self.log = CappedLogFile(self.folder / "server.log")
        self.holder = _RecordingProcess()

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that is not running"):
        with before.each:
            self.daemon = _Daemon(self.log, _Port(None), comes_up=True)

        with it("should start it once when ensured"):
            self.daemon.ensure()
            expect(self.daemon.spawned).to(equal(1))

        with it("should answer the server that came up"):
            expect(self.daemon.ensure().serves).to(equal(Path("served")))

        # A server that stopped answering and was started again left no trace in its log (issue 112).
        with it("should log that it started the server, with its pid, its port and why"):
            self.daemon.ensure()
            expect(_lines_logged(self.log)).to(equal(["started the double server as pid 5151 on port 47998: nothing answered on its port"]))

        with it("should stop nothing"):
            self.daemon.stop()
            expect(self.holder.stopped).to(equal(False))

    with context("that is already running"):
        with before.each:
            self.daemon = _Daemon(self.log, _Port(None), comes_up=True)
            self.daemon.answering = RunningServer(self.holder, Path("served"))

        with it("should start nothing when ensured"):
            self.daemon.ensure()
            expect(self.daemon.spawned).to(equal(0))

        with it("should stop the process that answers"):
            self.daemon.stop()
            expect(self.holder.stopped).to(equal(True))

        with it("should log that it stopped the server, with its pid, its port and why"):
            self.daemon.stop()
            expect(_lines_logged(self.log)).to(equal(["stopping the double server, pid 4242 on port 47998: asked to stop"]))

        with it("should log a restart as the reason it stopped the server"):
            self.daemon.restart()
            expect(_lines_logged(self.log)).to(equal(["stopping the double server, pid 4242 on port 47998: restarting it"]))

    with context("that holds its port without answering"):
        with before.each:
            self.daemon = _Daemon(self.log, _Port(self.holder), comes_up=True)
            self.daemon.process = _Started(self.holder)

        with it("should stop the process it started"):
            self.daemon.stop()
            expect(self.holder.stopped).to(equal(True))

        # A hung server keeps every new one from claiming the port, so a start waited its whole minute and failed.
        with it("should stop the process holding the port when ensured"):
            self.daemon.ensure()
            expect(self.holder.stopped).to(equal(True))

        with it("should start the server once the holder is stopped"):
            self.daemon.ensure()
            expect(self.daemon.spawned).to(equal(1))

        with it("should log that it stopped the holder and started the server, with their pids, the port and why"):
            self.daemon.ensure()
            expect(_lines_logged(self.log)).to(equal([
                "stopping the double server, pid 4242 on port 47998: it held the port without answering",
                "started the double server as pid 5151 on port 47998: the process holding its port did not answer",
            ]))

    # connect.py --start stopped whatever held the lane's port, even another program's server (failure 15).
    with context("whose port another program holds"):
        with before.each:
            self.daemon = _Daemon(self.log, _Port(self.holder), comes_up=True)

        with it("should stop nothing when stopped"):
            self.daemon.stop()
            expect(self.holder.stopped).to(equal(False))

        with it("should refuse to start, naming the process that holds the port"):
            expect(lambda: self.daemon.ensure()).to(raise_error(ServerPortHeldByAnother, contain("pid 4242")))

        with it("should leave the other program running when it refuses to start"):
            try:
                self.daemon.ensure()
            except ServerPortHeldByAnother:
                pass
            expect(self.holder.stopped).to(equal(False))

    with context("that never answers once started"):
        with before.each:
            self.log.path.write_text("first line\nlast line\n", encoding="utf-8")
            self.daemon = _Daemon(self.log, _Port(None), comes_up=False)

        with it("should say it did not start, with its log's last lines"):
            expect(self.daemon.ensure).to(raise_error(ServerDidNotStart, contain("the double server", "last line")))


with description("a running server") as self:
    with it("should say it serves the folder it names"):
        expect(RunningServer(RunningProcess(0), Path("C:/dev/repo")).is_serving(Path("C:/dev/repo"))).to(equal(True))

    with it("should say nothing of a folder when it names none, as a server of an older layout does"):
        expect(RunningServer(RunningProcess(0)).serves).to(be_none)


class _DaemonOfAGoneFolder(ServerDaemon):
    """A server whose folder to run in is gone, such as a checkout a cdd home still serves after it was deleted; its
    start is the real one, so a start that got as far as running the command would run a real process."""

    def __init__(self, log: CappedLogFile, folder: Path) -> None:
        super().__init__(_Port(None), log)
        self._gone = folder

    def __str__(self) -> str:
        return "the double server"

    def running(self) -> RunningServer | None:
        return None

    def _command(self) -> list[str]:
        raise AssertionError("a server whose folder is gone must not be run")

    def _folder(self) -> Path:
        return self._gone

    def _environment(self) -> dict[str, str]:
        return dict(os.environ)


# Windows refused the start with "NotADirectoryError: [WinError 267]", which names no folder (Crate-04).
with description("a long-running server whose folder to run in no longer exists") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="server-daemon-"))
        self.gone = self.folder / "deleted-checkout"
        self.daemon = _DaemonOfAGoneFolder(CappedLogFile(self.folder / "server.log"), self.gone)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should refuse to start it, naming the folder that is gone"):
        expect(lambda: self.daemon.ensure()).to(raise_error(ServerFolderMissing, contain(str(self.gone))))
