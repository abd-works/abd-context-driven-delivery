"""The one cdd server process: started on demand, found through ``~/.cdd/server.json``, answering every chat over HTTP."""
from __future__ import annotations

import os
import shutil
import socket
import threading
import time
from pathlib import Path

from harness.git.checkout import Checkout
from harness.installation.repository_toolsets import RepositoryToolsets
from harness.installation.toolset_import_check import ToolsetImportCheck
from harness.installation.web_packages import GeneratedWebPackages
from harness.mcp.cdd_home import CddHome
from harness.mcp.front_door import FAULT_FILE, FaultFile, FrontDoorScript, Heartbeat
from harness.mcp.lane_front_door import FrontDoorStatus, LaneFrontDoor
from harness.mcp.mcp_address import RESTART_WAIT_SECONDS, McpAddress, PingReplyUnreadable
from harness.process.capped_log_file import CappedLogFile
from harness.process.left_behind_clearing import LEFT_BEHIND_CLEARING, ClearedSpace
from harness.process.process import ExclusivePort, RunningProcess
from harness.process.process_ending import PROCESS_ENDING
from harness.process.process_priority import ProcessPriority
from harness.process.server_daemon import RunningServer, ServerDaemon
from harness.mcp.servers_behind import ServersBehind

# The process a throwaway server belongs to, such as the spec run that started it on a port of its own. The server ends
# when that process does, so a run that is killed or hangs leaves no server behind; the person's own server names none.
SERVER_OWNER_ENV = "CDD_SERVER_OWNER"
# How often a throwaway server checks that the process it belongs to still runs.
OWNER_CHECK_SECONDS = 2
_PING_SECONDS = 2
# How long a starting server waits before it removes what ended processes left behind: the server it replaced finishes
# its calls for up to RESTART_WAIT_SECONDS and is then stopped, which can take a few seconds more, and until then it
# still holds its graph folders and the build it runs.
_CLEARING_DELAY_SECONDS = RESTART_WAIT_SECONDS + 30
# The command an IDE runs before it connects; an install copies it into ``~/.cdd``.
CONNECT_SCRIPT = Path(__file__).resolve().parent / "scripts" / "connect.py"


class McpDaemon(ServerDaemon):
    """A lane's cdd server as one *ServerDaemon*: its front door (harness/mcp/front_door.py), the process that owns the
    lane's port and never restarts, and the servers behind it (*ServersBehind*), which a restart swaps. Every IDE
    connects to the lane's URL, which the front door answers, so no chat starts a copy of its own and none sees a
    restart.

    Holding the port exclusively is the front door's claim: two cannot both hold it, so a second start exits quietly."""

    def __init__(self, home: CddHome, address: McpAddress | None = None, port: ExclusivePort | None = None,
                 front_door: LaneFrontDoor | None = None) -> None:
        self.home = home
        self.address = address or McpAddress()
        # The lane's port, asked which process holds it when the front door there does not answer.
        super().__init__(port or ExclusivePort(self.address.HOST, self.address.port), CappedLogFile(home.log_path))
        self.front_door = front_door or LaneFrontDoor(self.address)
        self.servers = ServersBehind(self)
        # This process, when it is a server behind the front door: the port it claims and the heartbeat it writes.
        self.this_process = ServingProcess(home, self.address)

    def __str__(self) -> str:
        return f"the cdd server at {self.url}"

    @property
    def url(self) -> str:
        return self.address.url

    @property
    def server_environment(self) -> dict[str, str]:
        """The environment a server behind the front door runs with."""
        return self.home.server_environment

    def running(self) -> RunningServer | None:
        """The front door answering on the lane's port, with the checkout its server serves; else a cdd server from
        before there was a front door, answering on the port itself; none when nothing answers."""
        return self._answering_within(_PING_SECONDS)

    def ensure(self) -> RunningServer:
        """The front door, started first when none answers, with a live server behind it, restarted once when it runs
        other code than the home names (*ServersBehind.ensure*). A cdd server from before there was a front door is left
        serving until the next restart."""
        running = super().ensure()
        if self.front_door.status() is not None:
            self.servers.ensure()
        return running

    def restart(self) -> RunningServer:
        """Serve the code the home names now, as a repin or an install does, with no moment when the lane's port does
        not answer: a new server starts behind the front door, the door swaps to it once it answers, and the old one
        finishes its calls and stops (*ServersBehind.swap_in*). A front door to renew (``front_door_renewal_reason``) is
        started again first, which loses nothing, since it keeps its sessions in the lane's folder; a cdd server from
        before there was a front door is stopped the way it always was, once its calls end, and the front door takes
        the port. A restart that fails raises *ServerNotRestarted*, and the server that ran before goes on answering."""
        status = self.front_door.status()
        if status is None and self.running() is not None:
            self._let_running_calls_end()
            super().stop("restarting it behind a front door")
        elif self.front_door_renewal_reason:
            super().stop(self.front_door_renewal_reason)
        running = super().ensure()
        if self.front_door.status() is None:
            return running
        self.servers.restart()
        return self.ensure()

    @property
    def front_door_renewal_reason(self) -> str:
        """Why a restart starts the lane's front door again too: it runs an older copy of its own code than the lane's
        folder holds, as after an install copied a new one, or it runs below the priority of other programs, as one an
        earlier CDD started, so a busy machine can keep it from answering. Empty when it needs none, or none answers."""
        status = self.front_door.status()
        if status is None:
            return ""
        if status.version != FrontDoorScript(self.home.front_door_script).version:
            return "its front door runs older code"
        priority = ProcessPriority.of(status.pid)
        return "its front door runs below normal priority" if priority is not None and priority.below_normal else ""

    def renew_front_door(self) -> None:
        """Stop the lane's front door and start it again on the copy of its code the lane's folder holds, leaving the
        server behind it running; the new door forwards to that server, with the sessions the old one kept."""
        super().stop(self.front_door_renewal_reason)
        super().ensure()

    def stop(self, reason: str = "asked to stop") -> None:
        """Stop the lane: the server behind the front door, then the front door."""
        self.servers.stop(reason)
        super().stop(reason)

    def _projects_behind(self, status: FrontDoorStatus, reply_seconds: float) -> tuple[str, ...]:
        """The projects the server behind the front door serves, as its ping, which the door forwards, names; none
        while the door has no live server, or the server is too busy to answer, or the door is between servers."""
        if not status.has_live_server:
            return ()
        try:
            answer = self.address.ping_answer(reply_seconds)
        except PingReplyUnreadable:
            return ()
        return tuple(str(project) for project in (answer or {}).get("projects") or [])

    def _answering_when_waited_for(self) -> RunningServer | None:
        return self._answering_within(self.BUSY_SECONDS)

    def _answering_within(self, reply_seconds: float) -> RunningServer | None:
        status = self.front_door.status()
        if status is not None:
            return RunningServer(RunningProcess(status.pid), Path(status.source) if status.source else None, projects=self._projects_behind(status, reply_seconds))
        answer = self.address.ping_answer(reply_seconds)
        projects = tuple(str(project) for project in (answer or {}).get("projects") or [])
        if answer is None:
            return None
        source = str(answer.get("source") or "")
        return RunningServer(RunningProcess(int(answer.get("pid") or 0)), Path(source) if source else None, projects=projects)

    def _let_running_calls_end(self) -> None:
        """Let a cdd server from before there was a front door finish its calls before it is stopped."""
        running = self.running()
        left = self.address.calls_left_after_waiting(RESTART_WAIT_SECONDS)
        if left and running is not None:
            self.log.write_line(f"restarting {self}, pid {running.pid}, with {left} calls still running after {RESTART_WAIT_SECONDS:g} seconds")

    def status(self, running: RunningServer) -> str:
        """How the server runs, as an install reports it: its front door's process, and the code it serves, pinned or
        on disk; and when that is not the code the home names, so, why, and how to restart it."""
        shortfall = self.servers.shortfall
        return f"running (pid {running.pid}, {self.home.mode} {running.serves or ''})" + (f", but {shortfall}" if shortfall else "")

    def _command(self) -> list[str]:
        return [self.home.interpreter.windowless, str(self.home.front_door_script), "--port", str(self.port), "--home", str(self.home.folder)]

    def _folder(self) -> Path:
        return self.home.folder

    def _environment(self) -> dict[str, str]:
        return self.home.front_door_environment


def copy_language_adapters(written: Path, runtime: Path, ide_folder: str, checkout: Path) -> Path:
    """Copy the language adapters an install wrote, the folder written, into the code at runtime under its IDE folder
    ide_folder, in place of any copied there before, with the generated folder of each practice's web package the
    install wrote in checkout; answers where the adapters went. The apps a runtime serves import the CDD domain through
    them, and git never copies them there."""
    GeneratedWebPackages(checkout).copy_into(Path(runtime))
    target = Path(runtime) / ide_folder / "language-adapters"
    # An install run from the runtime itself wrote them there already; removing the target would remove the source.
    if target.resolve() == written.resolve():
        return target
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(written, target, dirs_exist_ok=True)
    return target


class ServedCheckout:
    """The checkout the one cdd server is installed from and serves, and the ways an install switches the server onto
    its code: ``~/.cdd/`` is installed from it on first use, and the server serves either its current commit, pinned
    in its build ``~/.cdd/runtime-<commit>``, or the checkout as it is on disk."""

    def __init__(self, daemon: McpDaemon, checkout: Path) -> None:
        self.daemon = daemon
        self._home = daemon.home
        self.checkout = checkout

    @property
    def home(self) -> CddHome:
        """The home this checkout is installed into: the stable lane's for a main checkout, the dev lane's otherwise."""
        return self._home

    def ensure(self) -> str:
        """Install ``~/.cdd/`` from the checkout on first use and start the server when none answers. A server already
        running the code the home names is left alone. A first install pins this checkout, so a server still running is
        restarted on it: the dev lane's goes on running when the feature it served is gone and its record withdrawn, and
        the next feature's install left it on the old code (issue 250)."""
        runs_code_withdrawn = not self._home.is_installed and self.daemon.is_running()
        self._installed_home()
        return self._restarted_status() if runs_code_withdrawn else self.daemon.status(self.daemon.ensure())

    def pin(self, keeps_edits: bool = True) -> str:
        """Serve the checkout's current commit from its build, ``~/.cdd/runtime-<commit>``, restarting the server onto it,
        keeping the markdown the person edited in the build served before unless keeps_edits is false; a commit with a
        toolset that does not import is refused before the server is touched."""
        pinned = self._installed_home().pin(self.checkout, keeps_edits)
        return f"pinned {pinned}; {self._restarted_status()}"

    def update(self, keeps_edits: bool = True) -> str:
        """Serve the checkout's current code the way the server already serves it, pinned or as it is on disk,
        restarting the server onto it; either way the code is refused before the server is touched when a toolset there
        does not import. A pin is named in the answer with what it reports, such as an edit that clashed with the commit,
        so the install prints it."""
        home = self._installed_home()
        if home.mode == home.CHECKOUT:
            self._check_on_disk()
        pinned = home.serve_current(self.checkout, keeps_edits)
        status = self._restarted_status()
        return f"pinned {pinned}; {status}" if pinned else status

    def serve_on_disk(self) -> str:
        """Serve the checkout as it is on disk, for working on CDD itself, restarting the server onto it, once every toolset
        there imports in a separate Python; one that does not is refused before the lane or the server is touched."""
        self._check_on_disk()
        self._installed_home().serve_from(self.checkout)
        return self._restarted_status()

    def _check_on_disk(self) -> None:
        """Refuse the checkout as it is on disk with *ToolsetsDoNotImport* unless every toolset there imports, in a
        separate Python on the one the server runs on."""
        ToolsetImportCheck(self._home.interpreter, self.checkout).require()

    def _installed_home(self) -> CddHome:
        """The home, once ``~/.cdd/`` is installed from the checkout, which every way of serving it starts with."""
        self._home.install(self.checkout, CONNECT_SCRIPT)
        return self._home

    def _restarted_status(self) -> str:
        """The server's status after it restarts onto the code the home now names."""
        return self.daemon.status(self.daemon.restart())

    def take_language_adapters(self, written: Path, ide_folder: str) -> Path:
        """Copy the language adapters an install wrote, the folder written, into the pinned runtime under its IDE folder
        ide_folder, in place of any an earlier pin left. The apps the home's server launches run from the runtime and
        import the CDD domain through those adapters, which git never copies there. A server started from the runtime
        keeps its folders open on Windows, so they outlive the removal empty and the copy writes into them. Answers
        where they went. The generated folders of the practices' web packages come from this checkout, which wrote them."""
        return copy_language_adapters(written, self._home.source, ide_folder, self.checkout)

    def keep_pinned_current(self) -> str | None:
        """After a plain install, serve the checkout's current commit when the server is pinned to an older one, so
        every chat runs the code just installed. Left alone: a server serving a checkout on disk, an install run from
        a linked worktree (its commit is not what every chat should run), and an install run inside the server itself.
        Returns the server's status when it was restarted, else None."""
        if self.daemon.this_process.is_this_process() or Checkout(self.checkout).is_linked_worktree:
            return None
        if self._home.is_installed and self._home.mode != self._home.PINNED:
            return None
        if self._home.is_installed and self._home.is_pinned_to(self.checkout) and self.daemon.is_running():
            return None
        return self.pin()


class ServingProcess:
    """The cdd server as the process that runs it, behind its lane's front door: it claims a private port of its own,
    writes the heartbeat the front door and its daemon read that port and its health from, publishes its address for
    tools that look for the server without calling it, withdraws that address when it ends, and ends with the process
    it belongs to when one is named."""

    def __init__(self, home: CddHome, address: McpAddress) -> None:
        self.home = home
        self.address = address
        # How the system ranks this process beside other programs; a spec gives its own.
        self.priority = ProcessPriority.of(os.getpid())
        # The server's log, where it says when it answers and when it ends, beside what it writes to its output.
        self.log = CappedLogFile(home.log_path)
        # The steps that remove what ended processes left behind, which higher layers register; a spec gives its own.
        self.clearing = LEFT_BEHIND_CLEARING
        # How long a starting server waits before it clears; a spec gives none.
        self.clearing_delay_seconds = _CLEARING_DELAY_SECONDS

    def clear_left_behind(self) -> ClearedSpace:
        """Remove what ended processes and older code left behind: each registered step's folders, such as the graph's
        temp folders, the runtime builds no lane uses, and the heartbeat files of servers that ended; log one line saying
        how much that freed and each step that could not clear (card eb3ecfb2cd64)."""
        cleared = self.clearing.clear(self.home.remove_unused_builds)
        ended = self.home.remove_ended_heartbeats()
        servers = "server" if ended == 1 else "servers"
        self.log.write_line(f"the cdd server, pid {os.getpid()}, as it started, {cleared}; removed the heartbeat files of {ended} ended {servers}")
        return cleared

    def clear_left_behind_later(self) -> threading.Thread:
        """Clear what was left behind (``clear_left_behind``) on a thread of its own, once ``clearing_delay_seconds`` have
        passed, so the server it replaced has finished its calls and ended and holds none of its folders."""
        clearing = threading.Thread(target=self._clear_after_delay, name="cdd-left-behind-clearing", daemon=True)
        clearing.start()
        return clearing

    def _clear_after_delay(self) -> None:
        time.sleep(self.clearing_delay_seconds)
        self.clear_left_behind()

    def claim_port(self) -> socket.socket:
        """A listening socket on a free private port, which the system chooses."""
        return ExclusivePort(self.address.HOST, 0).claim()

    def record_faults(self) -> None:
        """Have this server write its Python fault to the lane's fault file as it dies (*FaultFile*), so the front door
        that finds it dead says why, beside its exit code."""
        self.faults = FaultFile(self.home.folder / FAULT_FILE)
        self.faults.record_faults_of_this_process()

    def import_guidance(self, toolsets: RepositoryToolsets) -> None:
        """Import every guidance module of the checkout served, so this server runs one version of each practice's
        code until it is restarted (``RepositoryToolsets.import_guidance_modules``), logging each module it could not
        import."""
        for failure in toolsets.import_guidance_modules():
            self.log.write_line(f"the cdd server, pid {os.getpid()}, could not import the guidance module {failure}")

    def beat(self, heartbeat: Heartbeat, listener: socket.socket, source: Path) -> None:
        """Write the heartbeat that names listener's port, from now on, every few seconds, from a thread of its own."""
        heartbeat.beat_in_background(listener.getsockname()[1], source, self.home.served_commit)

    def publish(self, source: Path, listener: socket.socket) -> None:
        """Write the address and pid for tools that look for the server without calling it, and log that it answers on
        listener's private port, behind the lane's front door, and what it waits behind other programs for, if anything:
        a server below normal priority stood still for 81 seconds on a busy machine on 2026-12-15, and nothing said why."""
        self.home.state_file.write({"url": self.address.url, "port": self.address.port, "pid": os.getpid(), "source": str(source)})
        self.log.write_line(f"the cdd server, pid {os.getpid()}, answers on its private port {listener.getsockname()[1]} behind the front door "
                            f"on port {self.address.port}, serving {source}")
        if self.priority is not None and self.priority.below_normal:
            self.log.write_line(f"the cdd server, pid {os.getpid()}, runs below normal priority: it waits behind every other program for "
                                f"{', '.join(self.priority.below_normal)}, so a busy machine can keep it from answering for minutes; "
                                "restart it, or run the CDD install, to have it started at normal priority")

    @property
    def belongs_to_a_run(self) -> bool:
        """Whether ``CDD_SERVER_OWNER`` names a process this server belongs to, such as a spec run, which starts it on a
        throwaway cdd home for throwaway projects; a lane's own server names none."""
        return RunningProcess(int(os.environ.get(SERVER_OWNER_ENV) or 0)).pid > 0

    def end_with_owner(self) -> None:
        """When ``CDD_SERVER_OWNER`` names the process this server belongs to, end this server once that process has
        ended, withdrawing its address first; a server that names no owner runs until it is stopped."""
        owner = RunningProcess(int(os.environ.get(SERVER_OWNER_ENV) or 0))
        if owner.pid <= 0:
            return
        threading.Thread(target=self._end_after, args=(owner,), name="cdd-server-owner", daemon=True).start()

    def withdraw(self, reason: str) -> None:
        """Log that this server ended and why, and withdraw its address when it is still the one published. A server
        the operating system ends at once, as a stop does on Windows, logs nothing here; the stop logs it instead."""
        self.log.write_line(f"the cdd server, pid {os.getpid()}, on port {self.address.port} ended: {reason}")
        if self.is_this_process():
            self.home.state_path.unlink(missing_ok=True)

    def is_this_process(self) -> bool:
        """True when the server this home publishes is this process, as it is for code a tool call runs inside it."""
        return self.home.state_file.read().get("pid") == os.getpid()

    def _end_after(self, owner: RunningProcess) -> None:
        while owner.alive:
            time.sleep(OWNER_CHECK_SECONDS)
        # The server's threads would keep the process alive past its owner, so it ends itself once its steps ran, even
        # when it cannot say so: a spec that stopped it deletes its home, whose log is then pending deletion and refuses
        # the line, and a server that let that error end this thread ran on past its run, holding the run's folder
        # (card f894abe55676).
        try:
            self.withdraw(f"the process it belongs to, pid {owner.pid}, ended")
        finally:
            PROCESS_ENDING.end()
