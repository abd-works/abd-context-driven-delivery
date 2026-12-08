"""The cdd servers a lane runs behind its front door: started on a private port each, swapped in, and retired."""
from __future__ import annotations

import threading
import time
import uuid
from typing import TYPE_CHECKING

from harness.mcp.front_door import BackServer, Heartbeat
from harness.mcp.mcp_address import RESTART_WAIT_SECONDS, McpAddress
from harness.process.lock_file import LockFile
from harness.process.launcher import LaunchedProcess
from harness.process.process import RunningProcess
from harness.process.process_ending import PROCESS_ENDING
from harness.process.server_daemon import ServerDidNotStart, ServerFolderMissing

if TYPE_CHECKING:
    from harness.mcp.mcp_daemon import McpDaemon

# How long a new server has to write its heartbeat and answer a ping, and how often it is asked meanwhile.
_START_SECONDS = 60.0
_POLL_SECONDS = 0.2
_LOG_LINES_SHOWN = 20
# How long a retired server's process has to end once it is stopped.
_STOP_SECONDS = 10.0


class ServersBehind:
    """The cdd servers behind one lane's front door, started from the lane's home. ``ensure`` starts one when the door
    has none, or only a dead one; ``swap_in`` starts a new one, has the door swap to it once it answers, then lets the
    one it replaced finish its calls, up to ``restart_wait_seconds``, and stops it; ``stop`` stops the one behind the
    door. A server whose heartbeat is fresh is busy at worst and is never stopped for missing a ping."""

    def __init__(self, daemon: McpDaemon) -> None:
        self._daemon = daemon
        self._heartbeats = daemon.home.folder / "heartbeats"
        # How long a server swapped away from is given to finish its calls; a spec gives it less.
        self.restart_wait_seconds = RESTART_WAIT_SECONDS

    def ensure(self) -> None:
        """Start a server behind the door when it has none, or only a dead one; one start at a time across processes."""
        if self._has_live_server():
            return
        with LockFile(self._daemon.home.folder / "server-start.lock", _START_SECONDS).held():
            if not self._has_live_server():
                self.swap_in()

    def swap_in(self) -> BackServer:
        """Start a new server and have the front door forward to it once it answers, then retire the one it replaced.
        A new server that does not answer raises *ServerDidNotStart*, and the door keeps the one it had."""
        started = self._started()
        previous = self._daemon.front_door.swap(started)
        if previous is not None:
            self._retire(previous)
        return started

    def swap_in_for_this_server(self) -> BackServer:
        """``swap_in``, asked by the server the door forwards to, as ``cdd.restart`` asks it: that server is retired on
        a thread of its own, once its calls end, the restart among them, so it answers the restart first; then its
        process ends, since no process stops itself through its pid file."""
        started = self._started()
        previous = self._daemon.front_door.swap(started)
        if previous is not None:
            threading.Thread(target=self._retire_this_process, args=(previous,), name="cdd-server-retiring", daemon=True).start()
        return started

    def stop(self, reason: str) -> None:
        """Stop the server behind the door at once, as a stop of the whole lane does."""
        status = self._daemon.front_door.status()
        if status is not None and status.back is not None:
            self._stopped(status.back, reason)

    def _has_live_server(self) -> bool:
        status = self._daemon.front_door.status()
        return status is not None and status.has_live_server

    def _started(self) -> BackServer:
        """A new server on a private port, answering; raises *ServerDidNotStart* with the log's last lines when it does
        not within ``_START_SECONDS``, and *ServerFolderMissing* when the checkout it serves is gone."""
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
        try:
            return self._answering(process, heartbeat)
        except ServerDidNotStart:
            self._daemon.log.write_line(f"stopping the cdd server started as pid {process.pid}: it did not answer once started")
            self._forget(launched, heartbeat)
            raise

    def _answering(self, process: RunningProcess, heartbeat: Heartbeat) -> BackServer:
        deadline = time.monotonic() + _START_SECONDS
        while time.monotonic() < deadline and process.alive:
            beat = heartbeat.read()
            port = int(beat.get("port") or 0)
            # The server's own process, as its heartbeat names it: the process started may only be a launcher of it,
            # such as a virtual environment's pythonw.exe.
            if port and McpAddress(port).ping_answer(_POLL_SECONDS * 10) is not None:
                return BackServer(port, int(beat["pid"]), heartbeat.path)
            time.sleep(_POLL_SECONDS)
        raise ServerDidNotStart(self._daemon, _START_SECONDS, self._daemon.log.last_lines(_LOG_LINES_SHOWN))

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
