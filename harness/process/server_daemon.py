"""ServerDaemon - a long-running server of this computer, started on demand, found by asking it, and stopped."""
from __future__ import annotations

import os
import time
from abc import ABC, abstractmethod
from pathlib import Path

from harness.process.capped_log_file import CappedLogFile
from harness.process.lock_file import LockFile
from harness.process.launcher import LaunchedProcess, OutsideJobStartFailed, ProcessStart
from harness.process.process import ExclusivePort, RunningProcess

# How often a start asks the server again while it waits for it to answer.
_POLL_SECONDS = 0.2
# How many of the log's last lines a server that did not start reports.
_LOG_LINES_SHOWN = 20


class RunningServer:  # id:cl-0g74oz
    """A long-running server that answered when asked: its process, the folder it serves code from (none for a server
    of an older layout, which does not say), the stamp of the code it loaded (empty when it keeps none), and the
    projects its chats have worked on (the cdd server's only)."""

    def __init__(self, process: RunningProcess, serves: Path | None = None, code: str = "", projects: tuple[str, ...] = ()) -> None:
        self.process = process
        self.serves = serves
        self.code = code
        self.projects = projects

    @property
    def pid(self) -> int:
        return self.process.pid

    def is_serving(self, folder: Path) -> bool:
        """Whether the server says it serves folder; a server of an older layout says nothing."""
        return self.serves is not None and os.path.normcase(str(self.serves)) == os.path.normcase(str(folder))


class ServerDidNotStart(Exception):  # id:cl-c3o2ga
    """A server was started but did not answer within its wait."""

    def __init__(self, daemon: ServerDaemon, seconds: float, log_tail: str) -> None:
        super().__init__(f"{daemon} did not answer within {seconds:g} seconds. Last log lines:\n{log_tail}")
        self.daemon = daemon


class ServerRestartFailed(Exception):
    """A server was stopped to restart it and the new one did not start. The server it replaced is started again on the
    code it ran, when it can be, so the lane is not left with no server."""

    def __init__(self, daemon: ServerDaemon, cause: Exception, restored: RunningServer | None) -> None:
        kept = (f"the server it replaced was started again, as pid {restored.pid}, on the code it ran before" if restored is not None
                else "no server runs now: fix the cause, then start it with `python scripts/install.py --ide Claude`")
        super().__init__(f"{daemon} did not restart: {cause}; {kept}")
        self.daemon = daemon
        self.restored = restored


class ServerPortHeldByAnother(Exception):
    """A server's port is held by a process other than the one it started, such as another program's server, so it cannot
    be started; that process is not CDD's to stop."""

    def __init__(self, daemon: ServerDaemon, holder: RunningProcess) -> None:
        super().__init__(
            f"{daemon} was not started: port {daemon.port} is held by pid {holder.pid}, which CDD did not start and will "
            "not stop; end that program, or give this lane another port"
        )
        self.daemon = daemon
        self.holder = holder


class ServerFolderMissing(Exception):
    """A server's folder to run in is gone, such as a checkout a cdd home still serves after it was deleted, so it
    cannot be started; Windows would refuse the start with a WinError 267 naming no folder."""

    def __init__(self, daemon: ServerDaemon, folder: Path) -> None:
        super().__init__(
            f"{daemon} was not started: the folder it runs in, {folder}, no longer exists; serve a checkout that exists "
            "by running `python scripts/install.py --pin-runtime` or `--serve-from-checkout` from it"
        )
        self.daemon = daemon
        self.folder = folder


class ServerDaemon(ABC):  # id:cl-2qtemo
    """A server that keeps running past the command that started it, on the one port it may hold, with its output in a
    capped log file, such as the hook daemon of a checkout and the one cdd server. `running()` asks it who it is;
    `ensure()` starts it when none answers, one start at a time (a start lock beside its log lets one caller start it
    while the others wait for that start), stopping first a process that holds the port without answering, and waits
    until it answers or raises *ServerDidNotStart* with the log's last
    lines; `stop()` stops the process that answers, or, when none does, the one it started (*LaunchedProcess*, its pid
    file beside its log), since a server that holds its port without answering keeps every new one from claiming it. A process
    holding the port that it did not start is another program's, and is never stopped: a start then raises
    *ServerPortHeldByAnother*. Each kind says how it is asked, run, and named."""

    # How long a start waits for the server to answer, and a stop for its process to end.
    START_SECONDS: float = 60
    STOP_SECONDS: float = 10
    # How long a process holding the port, which did not answer the first ask, is given to answer before it is taken
    # for hung and stopped: a server busy on a long call answers late, and stopping it loses all it holds.
    BUSY_SECONDS: float = 15

    def __init__(self, port: ExclusivePort, log: CappedLogFile) -> None:
        self._port = port
        self.log = log
        self.process = LaunchedProcess(type(self).__name__, log.path.with_suffix(".pid"))

    @property
    def port(self) -> int:
        return self._port.port

    @abstractmethod
    def running(self) -> RunningServer | None:
        """The server answering on the port as this daemon's; none when none does."""

    def is_running(self) -> bool:
        return self.running() is not None

    def ensure(self) -> RunningServer:
        """The running server, starting it first when none answers."""
        running = self.running()
        if running is not None:
            return running
        with LockFile(self.log.path.with_name("start.lock"), self.START_SECONDS).held():
            return self.running() or self._started()

    def stop(self, reason: str = "asked to stop") -> None:
        """Stop the server's process, logging why; raises *ProcessNotStopped* when it keeps running."""
        process = self._process_to_stop()
        if process is not None:
            self._stopped(process, reason)

    def restart(self) -> RunningServer:
        """Stop the running server and start it again; when the new one does not start, start the one it replaced
        again, on the code it ran, and raise *ServerRestartFailed* saying so, so the lane is never left with no server.
        The port holds one server at a time, so the new one cannot be started before the old one stops."""
        previous = self.process.started_with
        self.stop("restarting it")
        try:
            return self.ensure()
        except (OutsideJobStartFailed, ServerDidNotStart) as failed:
            raise ServerRestartFailed(self, failed, self._started_again(previous)) from failed

    def _started_again(self, previous: ProcessStart | None) -> RunningServer | None:
        """The server started again as it was started before; none when it was not started here, or does not start."""
        if previous is None:
            self.log.write_line(f"not starting {self} again: it was not started by this code, so how it ran is not known")
            return None
        self.log.write_line(f"starting {self} again on the code it ran before: the restarted server did not start")
        with LockFile(self.log.path.with_name("start.lock"), self.START_SECONDS).held():
            try:
                self.process.start(*previous)
                return self._wait_until_answering()
            except (OutsideJobStartFailed, ServerDidNotStart) as failed:
                self.log.write_line(f"{self} did not start again either: {failed}")
                return None

    def spawn(self) -> RunningProcess:
        """Start the server in the background, past the caller, with its output in its log; a log that reached its size
        starts again, its earlier output kept in its previous file. A server whose folder to run in is gone is not
        started (*ServerFolderMissing*)."""
        folder = self._folder()
        if not Path(folder).is_dir():
            self.log.write_line(f"not starting {self}: the folder it runs in, {folder}, no longer exists")
            raise ServerFolderMissing(self, Path(folder))
        self.log.path.parent.mkdir(parents=True, exist_ok=True)
        self.log.roll_when_full()
        return self.process.start(self._command(), folder, self._environment(), self.log.path)

    @abstractmethod
    def _command(self) -> list[str]:
        """The command that runs the server."""

    @abstractmethod
    def _folder(self) -> Path:
        """The folder the server runs in."""

    @abstractmethod
    def _environment(self) -> dict[str, str]:
        """The environment the server runs with."""

    def _process_to_stop(self) -> RunningProcess | None:
        """The process answering as the server, else the one it started; none when neither is there."""
        running = self.running()
        return running.process if running is not None else self.process.running

    def _answering_when_waited_for(self) -> RunningServer | None:
        """The server answering on the port when given ``BUSY_SECONDS`` to answer; none when it does not, or when this
        kind of server is not asked again."""
        return None

    def _started(self) -> RunningServer:
        """Start the server, holding the start lock, once nothing answers: a process still holding the port is given
        ``BUSY_SECONDS`` to answer, since a server busy on a long call answers late, and left running when it does; one
        that still does not answer, such as a hung server, is stopped first, since the new server could never claim
        the port past it."""
        holder = self._port.holder()
        busy = self._answering_when_waited_for() if holder is not None else None
        if busy is not None:
            self.log.write_line(f"left {self}, pid {busy.pid} on port {self.port}, running: it answered once given {self.BUSY_SECONDS:g} seconds")
            return busy
        if holder is not None:
            self._stopped(self._own(holder), "it held the port without answering")
        why = "nothing answered on its port" if holder is None else "the process holding its port did not answer"
        started = self.spawn()
        self.log.write_line(f"started {self} as pid {started.pid} on port {self.port}: {why}")
        try:
            return self._wait_until_answering()
        except ServerDidNotStart:
            self._stopped(started, "it did not answer once started")
            raise

    def _own(self, holder: RunningProcess) -> RunningProcess:
        """holder, when it is the process this server started or that one's child; another program's process raises
        *ServerPortHeldByAnother*."""
        if not self.process.owns(holder):
            self.log.write_line(f"not starting {self}: port {self.port} is held by pid {holder.pid}, which it did not start")
            raise ServerPortHeldByAnother(self, holder)
        return holder

    def _stopped(self, process: RunningProcess, reason: str) -> None:
        """Stop process, first writing to the log which process, on which port, and why, so a server that stopped
        answering and was started again can be traced in its log; then the process this server started, with every
        process it started, so the small Python of a virtual environment that started the server does not stay."""
        self.log.write_line(f"stopping {self}, pid {process.pid} on port {self.port}: {reason}")
        process.stop(self.STOP_SECONDS)
        self.process.stop(self.STOP_SECONDS)

    def _wait_until_answering(self) -> RunningServer:
        deadline = time.monotonic() + self.START_SECONDS
        while time.monotonic() < deadline:
            running = self.running()
            if running is not None:
                return running
            time.sleep(_POLL_SECONDS)
        raise ServerDidNotStart(self, self.START_SECONDS, self.log.last_lines(_LOG_LINES_SHOWN))
