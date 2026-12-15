"""The cdd servers a lane runs behind its front door: started on a private port each, swapped in, and retired."""
from __future__ import annotations

import contextlib
import threading
import time
import uuid
from typing import TYPE_CHECKING, Iterator

from harness.mcp.front_door import BackServer, Heartbeat
from harness.mcp.lane_front_door import FrontDoorRefused
from harness.mcp.mcp_address import RESTART_WAIT_SECONDS, McpAddress
from harness.mcp.named_code import NamedCode
from harness.mcp.starting_server import StartingServer
from harness.process.lock_file import LockFile
from harness.process.launcher import LaunchedProcess, OutsideJobStartFailed
from harness.process.process import ProcessNotStopped
from harness.process.process_ending import PROCESS_ENDING
from harness.process.server_daemon import ServerDidNotStart, ServerFolderMissing, ServerPortHeldByAnother

if TYPE_CHECKING:
    from harness.mcp.mcp_daemon import McpDaemon

# How long a new server has to write its heartbeat and answer a ping, and how often it is asked meanwhile.
_START_SECONDS = 60.0
_POLL_SECONDS = 0.2
# How long at most a new server whose heartbeat stays fresh is waited for: it is alive and loading, as a server starting
# while the machine runs several chats, robots and heavy specs is, and took over a minute to on 2026-12-11.
_START_MOST_SECONDS = 180.0
_LOG_LINES_SHOWN = 20
# How long a retired server's process has to end once it is stopped.
_STOP_SECONDS = 10.0
# How long the server answering cdd.restart gives the front door to pass its answer on to the chat before that door is
# stopped, when the door runs older code and is started again: the answer is a few kilobytes on the loopback.
_ANSWER_PASSED_ON_SECONDS = 1.0
# How long the front door waits to be started again for cdd.restart to be answered, which publishes the mods first; past
# it the door is started again anyway, so a restart that failed after the new server started still moves the lane on.
_ANSWER_WAIT_SECONDS = 60.0
# How a front door started again on its new code fails: its process does not stop, the new one does not start or answer,
# or another program holds the lane's port.
_DOOR_NOT_RENEWED = (ProcessNotStopped, OutsideJobStartFailed, ServerDidNotStart, ServerPortHeldByAnother, ServerFolderMissing, OSError)
# How a restart onto the code the lane's home names fails with the front door answering: the new server does not start,
# the door does not swap to it, or another start holds the lane for longer than a start takes.
_NOT_RESTARTED = (OutsideJobStartFailed, ServerDidNotStart, ServerFolderMissing, FrontDoorRefused, OSError)


class ServerNotRestarted(ServerDidNotStart):
    """A lane's server was not restarted on the code the lane's home names. The server that ran before, if it lives, goes
    on answering on the code it ran, which the message says, so whoever asked for the restart knows the new code is not
    served."""

    def __init__(self, daemon: McpDaemon, named: str, runs: str, cause: Exception) -> None:
        # A checkout served from disk is restarted to read what was edited there, so its folder is the same before and after.
        still = "the code it started with" if runs == named else f"the code in {runs}"
        kept = f"its server still runs {still}" if runs else "no server runs behind its front door"
        Exception.__init__(self, f"{daemon} was not restarted on the code in {named}: {kept}. {cause}")
        self.daemon = daemon


class ServersBehind:
    """The cdd servers behind one lane's front door, started from the lane's home. ``ensure`` starts one when the door
    has none, or only a dead one, and restarts a live one that runs other code than the home names, once for each time
    the home names it (*NamedCode*); ``restart`` is the restart a pin or an install asks for; ``swap_in`` starts a new
    one, has the door swap to it once it answers, then lets the one it replaced finish its calls, up to
    ``restart_wait_seconds``, and stops it; ``stop`` stops the one behind the door. A server whose heartbeat is fresh is busy at worst and is never stopped for missing a ping."""

    def __init__(self, daemon: McpDaemon) -> None:
        self._daemon = daemon
        self._heartbeats = daemon.home.heartbeats.folder
        self._named_code = NamedCode(daemon.home)
        # How long a server swapped away from is given to finish its calls; a spec gives it less.
        self.restart_wait_seconds = RESTART_WAIT_SECONDS
        # How long a new server is given to beat and answer, and at most while its heartbeat is fresh; a spec gives less.
        self.start_seconds = _START_SECONDS
        self.start_most_seconds = _START_MOST_SECONDS
        # How long the front door is given to pass cdd.restart's answer on before it is started again; a spec gives none.
        self.answer_passed_on_seconds = _ANSWER_PASSED_ON_SECONDS
        # The thread that retires the server asking for cdd.restart, once its calls end; none before it is asked.
        self.retiring: threading.Thread | None = None
        self._restart_answered = threading.Event()

    def ensure(self) -> None:
        """Start a server behind the door when it has none, or only a dead one, one start at a time across processes;
        restart a live one that runs other code than the home names (``_restart_on_named_code``)."""
        if self._has_live_server():
            self._restart_on_named_code()
            return
        with self._start_lock().held():
            if not self._has_live_server():
                self.swap_in()

    def restart(self) -> None:
        """Restart the server on the code the home names, as a pin or an install asks, while no other start runs. A
        restart that fails is logged, kept for later starts to tell, and raised as *ServerNotRestarted*; the server
        that ran before goes on answering."""
        with self._telling_failure():
            with self._start_lock().held():
                self._named_code.restart_asked()
                self.swap_in()

    @property
    def shortfall(self) -> str:
        """Which code the lane's server runs in place of the code the home names, and why; empty when it runs that code."""
        return self._named_code.shortfall(self._daemon.front_door.status())

    def _restart_on_named_code(self) -> None:
        """Restart a live server that runs other code than the home names, as one whose restart never came or never
        finished does, letting its calls end first. It is tried once for each time the home names the code, and not while
        another start runs, so no busy server is restarted over and over; a failure is logged and told by ``shortfall``,
        and the old server goes on answering. Code a call runs inside that server leaves it alone, since the restart
        would end the call."""
        if not self._is_to_restart() or self._daemon.this_process.is_this_process():
            return
        lock = self._start_lock()
        if not lock.try_claim():
            return
        try:
            # Asked again with the lane held: the start that held it before may have restarted the server.
            if self._is_to_restart():
                difference = self._named_code.difference(self._daemon.front_door.status())
                self._daemon.log.write_line(f"restarting the cdd server behind the front door on port {self._daemon.port}: {difference}")
                self._named_code.begin_restart()
                with self._telling_failure():
                    self.swap_in()
                self._named_code.restart_asked()
        except ServerNotRestarted:
            # Logged and kept by _telling_failure; the start goes on with the server that still answers.
            return
        except ProcessNotStopped as still_running:
            self._daemon.log.write_line(f"the server replaced behind the front door on port {self._daemon.port} did not stop: {still_running}")
        finally:
            lock.release()

    def _is_to_restart(self) -> bool:
        return not self._named_code.is_run_by(self._daemon.front_door.status()) and self._named_code.awaits_restart

    def _start_lock(self) -> LockFile:
        """The lock one start of a server behind this lane's door holds at a time, across processes."""
        return LockFile(self._daemon.home.folder / "server-start.lock", self.start_most_seconds)

    @contextlib.contextmanager
    def _telling_failure(self) -> Iterator[None]:
        """Have a restart that fails say so in the lane's log and to whoever asked for it, and keep why."""
        try:
            yield
        except _NOT_RESTARTED as failed:
            status = self._daemon.front_door.status()
            runs = status.source if status is not None and status.has_live_server else ""
            not_restarted = ServerNotRestarted(self._daemon, str(self._daemon.home.source), runs, failed)
            self._daemon.log.write_line(_without_log_lines(not_restarted))
            self._named_code.restart_failed(_without_log_lines(failed))
            raise not_restarted from failed

    def swap_in(self) -> BackServer:
        """Start a new server and have the front door forward to it once it answers, then retire the one it replaced.
        A new server that does not answer raises *ServerDidNotStart*, and the door keeps the one it had."""
        started = self._started()
        previous = self._swapped_to(started)
        if previous is not None:
            self._retire(previous)
        return started

    def swap_in_for_this_server(self) -> BackServer:
        """``swap_in``, asked by the server the door forwards to, as ``cdd.restart`` asks it: that server is retired on
        a thread of its own, once its calls end, the restart among them, so it answers the restart first; then its
        process ends, since no process stops itself through its pid file. A front door running an older copy of its
        own code than the lane's folder holds, as after an install that copied a new one, is started again on the new
        copy first, on that thread, once the restart is answered, and the new door swaps to the new server; the old
        door never swaps, so its code, whatever it does at a swap, runs no more (card fe762bc7ebbd). A restart that
        fails is logged and raised as *ServerNotRestarted*, and this server goes on answering."""
        with self._telling_failure():
            started = self._started()
            if self._daemon.front_door_runs_older_code:
                self._retire_on_own_thread(self._behind_new_front_door_then_ended, started)
                return started
            previous = self._swapped_to(started)
        if previous is not None:
            self._retire_on_own_thread(self._retire_this_process, previous)
        return started

    def restart_answered(self) -> None:
        """Say that the server asking for cdd.restart has its answer, so a front door to start again is stopped only
        once it has passed that answer on to the chat."""
        self._restart_answered.set()

    def swap_behind_new_front_door(self, started: BackServer) -> BackServer | None:
        """Start the lane's front door again on the copy of its code the lane's folder holds, once cdd.restart is
        answered and the door has passed the answer on, then have the new door forward to started; answers the server
        it forwarded to before. The new door reads the sessions and the server the old one kept from the lane's folder, so every chat
        keeps its session; a call under way through the old door when it stops is cut off. A door that does not start
        again is logged, and started is swapped in on whichever door answers then."""
        self._restart_answered.wait(_ANSWER_WAIT_SECONDS)
        time.sleep(self.answer_passed_on_seconds)
        try:
            self._daemon.renew_front_door()
        # started is still swapped in, so the lane serves the new code either way.
        except _DOOR_NOT_RENEWED as failed:
            self._daemon.log.write_line(f"the front door on port {self._daemon.port} was not started again on its new code: {failed}")
        return self._swapped_to(started)

    def _swapped_to(self, started: BackServer) -> BackServer | None:
        """Have the front door forward to started; answers the server it forwarded to before. A server the door does not
        swap to is stopped, since nothing would ever call it, or stop it; one the door forwards to all the same, its
        answer lost, is left serving."""
        try:
            return self._daemon.front_door.swap(started)
        except (FrontDoorRefused, OSError) as refused:
            status = self._daemon.front_door.status()
            if status is not None and (status.back is None or status.back.port != started.port):
                self._stopped(started, f"the front door did not swap to it: {refused}")
            raise

    def _behind_new_front_door_then_ended(self, started: BackServer) -> None:
        try:
            previous = self.swap_behind_new_front_door(started)
        # Nothing waits on this thread to hear it, so the failure goes to the lane's log, and this server keeps serving.
        except (FrontDoorRefused, OSError) as failed:
            self._daemon.log.write_line(f"{started} was not swapped in behind the front door on port {self._daemon.port}: {failed}")
            return
        if previous is not None:
            self._retire_this_process(previous)

    def _retire_on_own_thread(self, retiring, server: BackServer) -> None:
        self.retiring = threading.Thread(target=retiring, args=(server,), name="cdd-server-retiring", daemon=True)
        self.retiring.start()

    def stop(self, reason: str) -> None:
        """Stop the server behind the door at once, as a stop of the whole lane does."""
        status = self._daemon.front_door.status()
        if status is not None and status.back is not None:
            self._stopped(status.back, reason)

    def _has_live_server(self) -> bool:
        status = self._daemon.front_door.status()
        return status is not None and status.has_live_server

    def _started(self) -> BackServer:
        """A new server on a private port, answering; raises *ServerDidNotStart*, naming the server, its private port
        and what it did, with the log's last lines, when it is no longer waited for (*StartingServer*), and
        *ServerFolderMissing* when the checkout it serves is gone."""
        home = self._daemon.home
        source = home.source
        if not source.is_dir():
            self._daemon.log.write_line(f"not starting a cdd server behind the front door: the folder it runs in, {source}, no longer exists")
            raise ServerFolderMissing(self._daemon, source)
        self._heartbeats.mkdir(parents=True, exist_ok=True)
        heartbeat = Heartbeat(self._heartbeats / f"{uuid.uuid4().hex}.json")
        command = [home.interpreter.windowless, "-m", "harness.mcp", "--port", str(self._daemon.port), "--heartbeat", str(heartbeat.path)]
        launched = self._launched(heartbeat)
        process = launched.start(command, source, self._daemon.server_environment, home.log_path)
        self._daemon.log.write_line(f"started a cdd server behind the front door as pid {process.pid}, serving {source}")
        starting = StartingServer(process, heartbeat, self._daemon.port, self.start_seconds, self.start_most_seconds)
        answering = self._answering(starting)
        if answering is not None:
            return answering
        # Read before the heartbeat is removed, which names the server's own process and its private port.
        server, why = str(starting), starting.not_answering
        self._daemon.log.write_line(f"stopping {server}: it {why}")
        failure = ServerDidNotStart(self._daemon, f"{server} {why}", self._daemon.log.last_lines(_LOG_LINES_SHOWN))
        self._forget(launched, heartbeat)
        raise failure

    def _answering(self, starting: StartingServer) -> BackServer | None:
        """The new server once it answers its ping; none when it is no longer waited for."""
        while starting.is_waited_for:
            answering = starting.answering()
            if answering is not None:
                return answering
            time.sleep(_POLL_SECONDS)
        return None

    def _retire(self, previous: BackServer) -> None:
        """Let the server the door swapped away from finish its calls, then stop it. It answers a read it cuts off once
        more from the server the door now forwards to."""
        left = McpAddress(previous.port).calls_left_after_waiting(self.restart_wait_seconds)
        self._stopped(previous, f"the front door swapped to a new server; calls still running when it stopped: {left or 0}")

    def _retire_this_process(self, previous: BackServer) -> None:
        """Retire this process as ``_retire`` retires another, then end it: a virtual environment's Python that started
        it ends with it, and the server's own stop already stopped every worker process it started. The steps the process
        runs before it ends run first (``PROCESS_ENDING``), so a graph's changes not yet in its file are written, and the
        next server loads them instead of reading the same files again (#157)."""
        left = McpAddress(previous.port).calls_left_after_waiting(self.restart_wait_seconds)
        self._daemon.log.write_line(f"ending {previous}: the front door swapped to a new server; calls still running when it ended: {left or 0}")
        previous.heartbeat.path.with_suffix(".pid").unlink(missing_ok=True)
        previous.heartbeat.path.unlink(missing_ok=True)
        PROCESS_ENDING.end()

    def _stopped(self, server: BackServer, reason: str) -> None:
        heartbeat = server.heartbeat
        launched = self._launched(heartbeat)
        if launched.running is not None:
            self._daemon.log.write_line(f"stopping {server}: {reason}")
        self._forget(launched, heartbeat)

    def _launched(self, heartbeat: Heartbeat) -> LaunchedProcess:
        """The server process started with heartbeat, named in a pid file beside it, so a stop ends that process and
        every process it started (a virtual environment's Python starts the base Python, which serves), and nothing
        CDD did not start."""
        return LaunchedProcess(f"cdd server behind the front door on port {self._daemon.port}", heartbeat.path.with_suffix(".pid"))

    def _forget(self, launched: LaunchedProcess, heartbeat: Heartbeat) -> None:
        launched.stop(_STOP_SECONDS)
        heartbeat.path.unlink(missing_ok=True)


def _without_log_lines(failed: Exception) -> str:
    """What failed says, without the lines of the lane's log a start that failed ends with, since it is written there."""
    return str(failed).split(". Last log lines:", 1)[0]
