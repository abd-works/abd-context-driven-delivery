"""Processes on this computer: how the hook server, the MCP server, and the scripts start one, in the background with
no console window on Windows or with a Python whose console output a caller reads, and how they ask whether one named by
its process id still runs, or stop it."""
from __future__ import annotations

import ctypes
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import IO
from xml.sax.saxutils import escape as xml_escape

# Windows' CREATE_BREAKAWAY_FROM_JOB: the child leaves the starter's job, so it outlives the chat that started it.
_CREATE_BREAKAWAY_FROM_JOB = 0x01000000
# What the CDD launcher runs: the script the per-user scheduled task starts, copied into the launcher's folder.
OUTSIDE_JOB_LAUNCHER = Path(__file__).resolve().parent / "outside_job_launcher.py"
# The per-user scheduled task that runs the launcher, outside every Windows job.
LAUNCHER_TASK_NAME = "CDD Launcher"
# How long a start waits for the launcher's answer; it answers in well under a second once Task Scheduler runs it.
LAUNCHER_ANSWER_SECONDS = 10
# How long ``schtasks`` may take to create, run, or delete the task; it answers in a fraction of a second.
_SCHTASKS_SECONDS = 15
# How often a start looks for the launcher's answer.
_ANSWER_POLL_SECONDS = 0.05
# The task: started only on demand, as many at once as asked, with no time limit and on battery too, run as the user
# with no elevation and no window.
_LAUNCHER_TASK_XML = """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>Starts the CDD servers and background runs outside every chat's Windows job.</Description></RegistrationInfo>
  <Settings>
    <MultipleInstancesPolicy>Parallel</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Hidden>true</Hidden>
  </Settings>
  <Principals><Principal id="Author"><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Actions Context="Author"><Exec><Command>{python}</Command><Arguments>{arguments}</Arguments></Exec></Actions>
</Task>
"""
# The access right that lets Windows open a process only to ask about it.
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
# The exit code Windows reports for a process that has not exited.
_STILL_ACTIVE = 259
# Windows counts a process's start in 100-nanosecond steps from the first day of 1601.
_WINDOWS_EPOCH = datetime(1601, 1, 1, tzinfo=timezone.utc)
_FILETIME_STEPS_PER_MICROSECOND = 10
# How long ``ps`` may take to answer when one process started.
_START_QUERY_SECONDS = 10
# How ``ps -o lstart=`` writes a start in the C locale: Thu Nov 19 10:00:00 2026.
_PS_START_FORMAT = "%a %b %d %H:%M:%S %Y"
# How long a stop waits between looks at whether the process has ended.
_POLL_SECONDS = 0.05
# How long a connect to a port of this computer waits. A listening server accepts at once; where nothing listens,
# Windows retries the connect for about two seconds (four for ``localhost``, tried as ::1 and then 127.0.0.1) before it
# reports it refused, so a caller waiting longer only waits out those retries.
LOOPBACK_CONNECT_SECONDS = 0.5

# GetExtendedTcpTable's TCP_TABLE_OWNER_PID_LISTENER: only listening sockets, each with its process id.
_TCP_TABLE_OWNER_PID_LISTENER = 3
# The table's leading socket count, a DWORD, before its rows.
_TCP_TABLE_COUNT_BYTES = 4
# A row's local port sits in the low 16 bits of its DWORD, in network byte order.
_PORT_BITS = 0xFFFF
# How long ``ss`` may take to list this computer's listening sockets before the answer is taken as empty.
_LISTENER_QUERY_SECONDS = 30


class _TcpRowOwnerPid(ctypes.Structure):
    """One socket of Windows' TCP table: MIB_TCPROW_OWNER_PID."""

    _fields_ = [
        ("state", ctypes.c_uint32),
        ("local_address", ctypes.c_uint32),
        ("local_port", ctypes.c_uint32),
        ("remote_address", ctypes.c_uint32),
        ("remote_port", ctypes.c_uint32),
        ("owning_pid", ctypes.c_uint32),
    ]


class _ListeningPorts:
    """Which process on this computer listens on which TCP port, as Windows' TCP table or ``ss -ltnp`` (elsewhere)
    reports it now. An *ExclusivePort* asks it for the process holding the port, and a *RunningProcess* for the ports
    it listens on."""

    def by_process(self) -> dict[int, list[int]]:
        """Each listening process's id, with the ports it listens on."""
        heard: dict[int, set[int]] = {}
        for pid, port in self._listeners():
            heard.setdefault(pid, set()).add(port)
        return {pid: sorted(ports) for pid, ports in heard.items()}

    def holder(self, port: int) -> RunningProcess | None:
        """The process listening on port; none when no process does, or none this computer reports."""
        return next((RunningProcess(pid) for pid, heard in self._listeners() if heard == port), None)

    def _listeners(self) -> list[tuple[int, int]]:
        if sys.platform == "win32":
            return self._windows_listeners()
        return self._ss_listeners()

    def _windows_listeners(self) -> list[tuple[int, int]]:
        """Windows' own table of listening IPv4 sockets. It asks for listeners by kind rather than by each socket's
        state, because some Windows builds report a listener's state as 0, and ``netstat`` then leaves it out."""
        table = self._windows_listener_table()
        count = ctypes.cast(table, ctypes.POINTER(ctypes.c_uint32))[0]
        rows = ctypes.cast(ctypes.addressof(table) + _TCP_TABLE_COUNT_BYTES, ctypes.POINTER(_TcpRowOwnerPid * count))[0]
        return [(row.owning_pid, socket.ntohs(row.local_port & _PORT_BITS)) for row in rows]

    def _windows_listener_table(self) -> ctypes.Array:
        get_table = ctypes.windll.iphlpapi.GetExtendedTcpTable
        size = ctypes.c_uint32(0)
        get_table(None, ctypes.byref(size), False, socket.AF_INET, _TCP_TABLE_OWNER_PID_LISTENER, 0)
        table = ctypes.create_string_buffer(size.value)
        if get_table(table, ctypes.byref(size), False, socket.AF_INET, _TCP_TABLE_OWNER_PID_LISTENER, 0) != 0:
            return ctypes.create_string_buffer(_TCP_TABLE_COUNT_BYTES)
        return table

    def _ss_listeners(self) -> list[tuple[int, int]]:
        found: list[tuple[int, int]] = []
        for line in self._output(["ss", "-ltnp"]).splitlines():
            pid_match = re.search(r"pid=(\d+)", line)
            port_match = re.search(r":(\d+)\s", line)
            if pid_match is not None and port_match is not None:
                found.append((int(pid_match.group(1)), int(port_match.group(1))))
        return found

    def _output(self, command: list[str]) -> str:
        try:
            completed = subprocess.run(command, capture_output=True, text=True, timeout=_LISTENER_QUERY_SECONDS, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return ""
        return completed.stdout or ""


class ExclusivePort:  # id:cl-g8t5em
    """The one port a long-running server of this computer may listen on, claimed by binding it exclusively: two
    servers cannot both hold one port, and no lock file can promise that once its holder is killed without cleanup."""

    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port

    def holder(self) -> RunningProcess | None:
        """The process listening on this port now; none when none is."""
        return _ListeningPorts().holder(self.port)

    def connect(self, reply_seconds: float) -> socket.socket:
        """A connection to the server listening on this port, which then waits up to reply_seconds for each reply.
        Raises ``OSError`` within ``LOOPBACK_CONNECT_SECONDS`` when no server listens here."""
        connection = socket.create_connection((self.host, self.port), timeout=LOOPBACK_CONNECT_SECONDS)
        connection.settimeout(reply_seconds)
        return connection

    def claim(self) -> socket.socket | None:
        """A listening socket on the port; none when another server already holds it, so the loser exits."""
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if sys.platform == "win32":
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            listener.bind((self.host, self.port))
        except OSError:
            listener.close()
            return None
        listener.listen(socket.SOMAXCONN)
        return listener


class PythonInterpreter:  # id:cl-48r4ox
    """One Python on this computer. A background server runs it without a console window; a hook command, whose JSON
    the IDE reads from stdout, runs it on a console, because ``pythonw.exe`` drops stdout."""

    def __init__(self, executable: str | Path | None = None) -> None:
        self.executable = Path(executable or sys.executable)

    @property
    def windowless(self) -> str:
        """``pythonw.exe`` beside this Python on Windows, so a background server opens no console; this Python
        elsewhere, or when there is no ``pythonw.exe``."""
        if sys.platform == "win32":
            pythonw = self.executable.with_name("pythonw.exe")
            if pythonw.is_file():
                return str(pythonw)
        return str(self.executable)

    @property
    def console(self) -> str:
        """``python.exe`` beside this Python when it is ``pythonw.exe``, so what it prints reaches its caller."""
        if sys.platform == "win32" and self.executable.name.lower() == "pythonw.exe":
            console = self.executable.with_name("python.exe")
            if console.is_file():
                return str(console)
        return str(self.executable)


class OutsideJobStartFailed(Exception):
    """The CDD launcher did not start the process a background start asked it for; the message says what failed and
    how to fix it."""

    def __init__(self, command: list[str], reason: str) -> None:
        super().__init__(f"could not start {subprocess.list2cmdline(command)} outside the caller's Windows job: {reason}")
        self.command = command


class PidFileUnreadable(Exception):
    """A pid file holds something other than the process it names, so which process it meant cannot be told."""

    def __init__(self, path: Path, cause: Exception) -> None:
        super().__init__(f"the pid file {path} cannot be read ({cause}); delete it once its process is stopped")
        self.path = path


class PidFile:  # id:cl-p1df1e
    """The file naming the one process CDD started under a name, such as a lane's cdd server: its id and when it
    started, since the system gives an ended process's id to a later one. A stop ends only the process named here, so
    nothing CDD did not start is ever stopped, whatever holds the port it would use."""

    def __init__(self, path: Path, name: str) -> None:
        self.path = Path(path)
        self.name = name

    def record(self, process: RunningProcess) -> None:
        """Name process as the one started under this name."""
        started = process.started_at
        fields = {"name": self.name, "pid": process.pid, "started_at": started.isoformat() if started else None}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        writing = self.path.with_name(f"{self.path.name}.writing")
        writing.write_text(json.dumps(fields), encoding="utf-8")
        writing.replace(self.path)

    def process(self) -> RunningProcess | None:
        """The process named here while it still runs; none when no file names one, or the one it names has ended."""
        try:
            fields = json.loads(self.path.read_text(encoding="utf-8"))
            named, started = RunningProcess(int(fields["pid"])), fields["started_at"]
        except FileNotFoundError:
            return None
        except (ValueError, KeyError, TypeError) as unreadable:
            raise PidFileUnreadable(self.path, unreadable) from unreadable
        running_since = named.started_at
        if running_since is None or (started is not None and running_since.isoformat() != started):
            return None
        return named

    def stop(self, wait_seconds: float) -> None:
        """Stop the process named here, waiting up to wait_seconds for it to end, and forget it; raises
        *ProcessNotStopped* when it keeps running."""
        named = self.process()
        if named is not None:
            named.stop(wait_seconds)
        self.path.unlink(missing_ok=True)


class OutsideJobLauncher:  # id:cl-l4unch
    """The CDD launcher: a per-user scheduled task, which Task Scheduler runs outside every Windows job, so the
    processes it starts outlive the chat that asked for them. A chat's job refuses to let its children break away, so
    a chat cannot start such a process itself. A start writes a request into the launcher's folder, runs the task, and
    waits up to ``LAUNCHER_ANSWER_SECONDS`` for the launcher's answer (``outside_job_launcher.py``). The task and the
    launcher's copy of that script are made on the first start, or by the installer, and made again when either
    differs from what this code would make."""

    def __init__(self, folder: Path, task_name: str, python: str | None = None) -> None:
        self.folder = Path(folder)
        self.task_name = task_name
        self._python = python or PythonInterpreter(getattr(sys, "_base_executable", sys.executable)).windowless

    @classmethod
    def for_this_user(cls) -> OutsideJobLauncher:
        """The one launcher of the user running this process, kept under their local application data."""
        return cls(Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "cdd" / "launcher", LAUNCHER_TASK_NAME)

    @property
    def _script(self) -> Path:
        return self.folder / "launcher.py"

    @property
    def _definition(self) -> str:
        arguments = subprocess.list2cmdline([str(self._script), str(self.folder)])
        return _LAUNCHER_TASK_XML.format(python=xml_escape(self._python), arguments=xml_escape(arguments))

    def ensure(self) -> None:
        """Make the launcher's script and task, or make them again where they differ from this code's."""
        (self.folder / "requests").mkdir(parents=True, exist_ok=True)
        script = OUTSIDE_JOB_LAUNCHER.read_text(encoding="utf-8")
        if not self._script.is_file() or self._script.read_text(encoding="utf-8") != script:
            self._script.write_text(script, encoding="utf-8")
        made = self.folder / "task.xml"
        if not made.is_file() or made.read_text(encoding="utf-16") != self._definition:
            self._make_task(made)

    def _make_task(self, made: Path) -> None:
        made.write_text(self._definition, encoding="utf-16")
        self._schtasks("/create", "/tn", self.task_name, "/xml", str(made), "/f")

    def start(self, command: list[str], cwd: str | Path, env: dict[str, str], log_path: str) -> RunningProcess:
        """Have the launcher start command in cwd with env, its output appended to log_path; answer the process it
        started, or raise *OutsideJobStartFailed* saying what failed and how to fix it."""
        self.ensure()
        request = self._request(command, cwd, env, log_path)
        self._run_task(command)
        answer = self._answer_to(request, command)
        if "pid" not in answer:
            raise OutsideJobStartFailed(command, f"the launcher could not start it in {cwd}: {answer.get('error')}")
        return RunningProcess(int(answer["pid"]))

    def remove(self) -> None:
        """Delete the task; the next start makes it again."""
        self._schtasks("/delete", "/tn", self.task_name, "/f", must_succeed=False)
        (self.folder / "task.xml").unlink(missing_ok=True)

    def _request(self, command: list[str], cwd: str | Path, env: dict[str, str], log_path: str) -> Path:
        request = self.folder / "requests" / f"{uuid.uuid4().hex}.json"
        writing = request.with_suffix(".writing")
        writing.write_text(json.dumps({"command": command, "cwd": str(cwd), "env": env, "log": log_path}), encoding="utf-8")
        writing.replace(request)
        return request

    def _run_task(self, command: list[str]) -> None:
        """Run the task, making it again first when Task Scheduler no longer has it, as after someone deleted it."""
        if self._schtasks("/run", "/tn", self.task_name, must_succeed=False):
            return
        self._make_task(self.folder / "task.xml")
        if not self._schtasks("/run", "/tn", self.task_name, must_succeed=False):
            raise OutsideJobStartFailed(command, f"Task Scheduler would not run the task {self.task_name!r}; {self._repair}")

    def _answer_to(self, request: Path, command: list[str]) -> dict:
        answer = self.folder / "answers" / request.name
        deadline = time.monotonic() + LAUNCHER_ANSWER_SECONDS
        while not answer.is_file():
            if time.monotonic() > deadline:
                raise OutsideJobStartFailed(command, self._unanswered(request))
            time.sleep(_ANSWER_POLL_SECONDS)
        fields = json.loads(answer.read_text(encoding="utf-8"))
        answer.unlink(missing_ok=True)
        return fields

    def _unanswered(self, request: Path) -> str:
        """Why no answer came, the request withdrawn so no launcher starts it after the caller gave up."""
        try:
            request.unlink()
        except FileNotFoundError:
            return f"the launcher took the request but did not answer in {LAUNCHER_ANSWER_SECONDS} seconds; {self._repair}"
        return f"Task Scheduler did not run the launcher in {LAUNCHER_ANSWER_SECONDS} seconds; {self._repair}"

    @property
    def _repair(self) -> str:
        return (f"see the task with `schtasks /query /tn \"{self.task_name}\" /v`, check that {self._python} runs, and "
                f"delete the task with `schtasks /delete /tn \"{self.task_name}\" /f` so the next start makes it again")

    def _schtasks(self, *arguments: str, must_succeed: bool = True) -> bool:
        try:
            completed = subprocess.run(["schtasks.exe", *arguments], capture_output=True, text=True, timeout=_SCHTASKS_SECONDS,
                                       check=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.TimeoutExpired) as failed:
            raise OutsideJobStartFailed(["schtasks.exe", *arguments], f"{failed}; {self._repair}") from failed
        if completed.returncode != 0 and must_succeed:
            raise OutsideJobStartFailed(["schtasks.exe", *arguments], f"{(completed.stderr or completed.stdout).strip()}; {self._repair}")
        return completed.returncode == 0


class CallerJob:  # id:cl-c4llrj
    """The Windows job, if any, holding this process. A chat runs inside one that refuses to let its children break
    away and ends them all when the chat ends; a nested job can even accept a breakaway and still hold the child in the
    job above it. So a process started from inside any job is started by the CDD launcher instead."""

    @property
    def holds_this_process(self) -> bool:
        if sys.platform != "win32":
            return False
        inside = ctypes.c_int(0)
        kernel = ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.IsProcessInJob(ctypes.c_void_p(kernel.GetCurrentProcess()), None, ctypes.byref(inside))
        return bool(inside.value)


class BackgroundStart:  # id:cl-nbfxsj
    """How a background server is started so it keeps running without a console window, past the chat that started it.
    On Windows it gets a process group of its own and no window. A starter inside a Windows job (*CallerJob*), as every
    chat is, has the CDD launcher start it (*OutsideJobLauncher*), outside every job; any other starter starts it
    itself, breaking away from any job. ``DETACHED_PROCESS`` is never used: Windows then ignores ``CREATE_NO_WINDOW``
    and opens a console. The process writes its output and errors to the start's log, or nowhere when it has none, and
    its id goes into the start's pid file, when it has one, so a stop ends that process and no other."""

    def __init__(self, log: IO[str] | None = None, pid_file: PidFile | None = None,
                 launcher: OutsideJobLauncher | None = None, job: CallerJob | None = None) -> None:
        self.log = log
        self.pid_file = pid_file
        self._launcher = launcher or OutsideJobLauncher.for_this_user()
        self._job = job or CallerJob()

    @property
    def creationflags(self) -> int:
        if sys.platform != "win32":
            return 0
        return getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0) | _CREATE_BREAKAWAY_FROM_JOB

    @property
    def startupinfo(self) -> subprocess.STARTUPINFO | None:
        """Windows' instruction to hide the window; none elsewhere."""
        if sys.platform != "win32":
            return None
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = subprocess.SW_HIDE
        return startup

    def run(self, command: list[str], cwd: str | Path, env: dict[str, str]) -> RunningProcess:
        """Start command in the background in cwd, with env as its environment, and answer the process started,
        named in the pid file when the start has one."""
        if self._job.holds_this_process:
            self._note("inside a Windows job; the CDD launcher starts it outside every job")
            started = self._launcher.start(command, cwd, env, os.devnull if self.log is None else str(Path(self.log.name).resolve()))
        else:
            started = RunningProcess(self._start_breaking_away(command, cwd, env).pid)
        if self.pid_file is not None:
            self.pid_file.record(started)
        return started

    def _note(self, line: str) -> None:
        if self.log is not None:
            self.log.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {line}\n")
            self.log.flush()

    def _start_breaking_away(self, command: list[str], cwd: str | Path, env: dict[str, str]) -> subprocess.Popen:
        return subprocess.Popen(
            command,
            cwd=str(cwd),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=self.log if self.log is not None else subprocess.DEVNULL,
            stderr=subprocess.STDOUT,
            creationflags=self.creationflags,
            startupinfo=self.startupinfo,
            close_fds=True,
        )


class RunningProcess:  # id:cl-faz5pq
    """A process by its id, to ask whether it is still running and which ports it listens on, and to stop it. A hook
    server's lock file, a daemon's address file, and the instances script all name a process this way. An id of 0 and
    this process's own id are never signalled: a blank or stale file must not end the process that reads it."""

    def __init__(self, pid: int) -> None:
        self.pid = int(pid or 0)

    @property
    def alive(self) -> bool:
        """True while the process runs. Windows is asked through ``OpenProcess``, because ``os.kill(pid, 0)`` on
        Windows ends the process rather than asking about it; elsewhere a process this user may not signal still
        counts as running."""
        if self.pid <= 0:
            return False
        if sys.platform == "win32":
            return self._alive_on_windows()
        try:
            os.kill(self.pid, 0)
        except PermissionError:
            return True
        except OSError:
            return False
        return True

    def _alive_on_windows(self) -> bool:
        kernel = ctypes.windll.kernel32
        handle = kernel.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, self.pid)
        if not handle:
            return False
        # A process that has exited can still be opened while another process holds a handle to it.
        code = ctypes.c_ulong()
        try:
            answered = kernel.GetExitCodeProcess(handle, ctypes.byref(code))
        finally:
            kernel.CloseHandle(handle)
        return not answered or code.value == _STILL_ACTIVE

    @property
    def started_at(self) -> datetime | None:
        """When the process started, as the operating system keeps it; none when no process has the id. The system
        gives an ended process's id to a later one, so the id alone does not say which process a file meant: the id
        together with this time does."""
        if self.pid <= 0:
            return None
        if sys.platform == "win32":
            return self._started_on_windows()
        return self._started_by_ps()

    def _started_on_windows(self) -> datetime | None:
        kernel = ctypes.windll.kernel32
        handle = kernel.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, self.pid)
        if not handle:
            return None
        created, exited, kernel_time, user_time = (ctypes.c_ulonglong() for _ in range(4))
        try:
            answered = kernel.GetProcessTimes(handle, *(ctypes.byref(time_kept) for time_kept in (created, exited, kernel_time, user_time)))
        finally:
            kernel.CloseHandle(handle)
        if not answered:
            return None
        return _WINDOWS_EPOCH + timedelta(microseconds=created.value // _FILETIME_STEPS_PER_MICROSECOND)

    def _started_by_ps(self) -> datetime | None:
        try:
            answer = subprocess.run(["ps", "-o", "lstart=", "-p", str(self.pid)], capture_output=True, text=True, check=False,
                                    timeout=_START_QUERY_SECONDS, env={**os.environ, "LC_ALL": "C"}).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            return None
        if not answer:
            return None
        return datetime.strptime(" ".join(answer.split()), _PS_START_FORMAT).astimezone(timezone.utc)

    @property
    def listening_ports(self) -> list[int]:
        """The TCP ports the process listens on now, in order."""
        return _ListeningPorts().by_process().get(self.pid, [])

    def stop(self, wait_seconds: float) -> None:
        """End the process and wait up to ``wait_seconds`` for it to exit. A process already gone needs nothing."""
        if self.pid <= 0 or self.pid == os.getpid():
            return
        try:
            os.kill(self.pid, signal.SIGTERM)
        except OSError as refused:
            if self.alive:
                raise ProcessNotStopped(self.pid, refused) from refused
            return
        self._wait_until_ended(wait_seconds)

    def _wait_until_ended(self, wait_seconds: float) -> None:
        deadline = time.monotonic() + wait_seconds
        while self.alive:
            if time.monotonic() >= deadline:
                raise ProcessNotStopped(self.pid)
            time.sleep(_POLL_SECONDS)


class ProcessNotStopped(Exception):  # id:cl-t5zyaq
    """A process was asked to stop and is still running."""

    def __init__(self, pid: int, cause: BaseException | None = None) -> None:
        reason = f": {cause}" if cause is not None else ""
        super().__init__(f"process {pid} is still running after it was asked to stop{reason}")
        self.pid = pid
        self.cause = cause

