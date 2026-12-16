"""Processes on this computer: how the hook server, the MCP server, and the scripts start one, in the background with
no console window on Windows or with a Python whose console output a caller reads, and how they ask whether one named by
its process id still runs, or stop it."""
from __future__ import annotations

import ctypes
import os
import re
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

# Windows' CREATE_BREAKAWAY_FROM_JOB: the child leaves the starter's job, so it outlives the chat that started it.
_CREATE_BREAKAWAY_FROM_JOB = 0x01000000
# The access right that lets Windows open a process only to ask about it.
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
# PROCESS_BASIC_INFORMATION, as NtQueryInformationProcess answers it: six pointer-sized words, the last but one the
# id of the process that started it.
_BASIC_INFORMATION_WORDS = 6
_PARENT_WORD = 5
# What NtQueryInformationProcess is asked for to answer a process's command line (ProcessCommandLineInformation).
_COMMAND_LINE_INFORMATION = 60


# What reading another process's memory needs it opened with (PROCESS_QUERY_INFORMATION, PROCESS_VM_READ).
_PROCESS_QUERY_INFORMATION = 0x0400
_PROCESS_VM_READ = 0x0010
# The pointer-sized word of PROCESS_BASIC_INFORMATION that says where the process's environment block (PEB) is.
_PEB_WORD = 1


class _WorkingFolderPlaces:
    """Where a process's current directory is in its memory, for a process of this one's width (64 or 32 bit): the
    parameters' pointer in its environment block, and the current directory's UNICODE_STRING in the parameters."""

    def __init__(self) -> None:
        wide = ctypes.sizeof(ctypes.c_void_p) == 8
        self.parameters = 0x20 if wide else 0x10
        self.current_directory = 0x38 if wide else 0x24

    def read(self, handle: ctypes.c_void_p) -> str:
        """The current directory of the process handle opens, without the separator Windows ends it with; empty when
        any read is refused."""
        basic = (ctypes.c_void_p * _BASIC_INFORMATION_WORDS)()
        if ctypes.windll.ntdll.NtQueryInformationProcess(handle, 0, ctypes.byref(basic), ctypes.sizeof(basic), None) != 0 or not basic[_PEB_WORD]:
            return ""
        parameters = ctypes.c_void_p()
        if not _read_memory(handle, basic[_PEB_WORD] + self.parameters, parameters) or not parameters.value:
            return ""
        folder = _UnicodeString()
        if not _read_memory(handle, parameters.value + self.current_directory, folder) or not folder.buffer or not folder.length:
            return ""
        text = ctypes.create_unicode_buffer(folder.length // ctypes.sizeof(ctypes.c_wchar) + 1)
        if not _read_memory(handle, folder.buffer, text, folder.length):
            return ""
        named = text.value
        return named[:-1] if named.endswith("\\") and not named.endswith(":\\") else named


def _read_memory(handle: ctypes.c_void_p, address: int, into: ctypes.Array | ctypes.Structure | ctypes.c_void_p, size: int | None = None) -> bool:
    """Copy size bytes, all of into by default, from address in the memory of the process handle opens; False when
    the system refuses."""
    wanted = ctypes.sizeof(into) if size is None else size
    copied = ctypes.c_size_t(0)
    done = ctypes.windll.kernel32.ReadProcessMemory(handle, ctypes.c_void_p(address), ctypes.byref(into), wanted, ctypes.byref(copied))
    return bool(done) and copied.value == wanted


class _UnicodeString(ctypes.Structure):
    """A UNICODE_STRING as Windows answers one: its length in bytes, its room in bytes, and where its text is."""

    _fields_ = [("length", ctypes.c_ushort), ("room", ctypes.c_ushort), ("buffer", ctypes.c_void_p)]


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
        """The process listening on port; none when no process does, or none this computer reports. Windows' table can
        name a process for a moment after it ended, so a process no longer running holds nothing."""
        holder = next((RunningProcess(pid) for pid, heard in self._listeners() if heard == port), None)
        return holder if holder is not None and holder.alive else None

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


class ExclusivePort:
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


class PythonInterpreter:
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


_BACKGROUND_NICENESS = 10


class LowPriority:
    """The priority of work nobody waits on, such as a background test run: it gets the processor only when people's
    work leaves it free, so a chat, the board and the queue answer at once while a tier runs. On Windows it is the
    below-normal priority class, which every process the started one starts inherits; elsewhere the process lowers its
    niceness before it runs, which its children inherit too."""

    @property
    def creationflags(self) -> int:
        return getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0) if sys.platform == "win32" else 0

    @property
    def preexec_fn(self) -> Callable[[], None] | None:
        if sys.platform == "win32":
            return None
        return lambda: os.nice(_BACKGROUND_NICENESS)


class BackgroundStart:
    """How a background process is started so it opens no console window and keeps running past the process that
    started it: on Windows a process group of its own, no window, and breakaway from the starter's job. The launcher
    (harness/process/launcher.py) starts every process CDD keeps with these; a script that starts a service itself
    asks for them too. ``DETACHED_PROCESS`` is never used: Windows then ignores ``CREATE_NO_WINDOW`` and opens a
    console."""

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


class RunningProcess:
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
    def parent_pid(self) -> int:
        """The id of the process that started this one, as the system keeps it; 0 when it is not known. A Python of a
        virtual environment is a small program that starts the base Python as its child, which is the process that
        does the work, such as holding a server's port."""
        if self.pid <= 0:
            return 0
        if sys.platform == "win32":
            return self._parent_on_windows()
        try:
            answer = subprocess.run(["ps", "-o", "ppid=", "-p", str(self.pid)], capture_output=True, text=True, check=False,
                                    timeout=_START_QUERY_SECONDS).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            return 0
        return int(answer) if answer.isdigit() else 0

    def _parent_on_windows(self) -> int:
        kernel = ctypes.windll.kernel32
        kernel.OpenProcess.restype = ctypes.c_void_p
        handle = kernel.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, self.pid)
        if not handle:
            return 0
        basic = (ctypes.c_void_p * _BASIC_INFORMATION_WORDS)()
        try:
            asked = ctypes.windll.ntdll.NtQueryInformationProcess(ctypes.c_void_p(handle), 0, ctypes.byref(basic), ctypes.sizeof(basic), None)
        finally:
            kernel.CloseHandle(ctypes.c_void_p(handle))
        return int(basic[_PARENT_WORD] or 0) if asked == 0 else 0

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

    @property
    def command_line(self) -> str:
        """The command line the process was started by, as the system keeps it, such as ``node --import tsx
        packages/session-board/serve.ts --port 9778``; empty when no process has the id or the system does not say. A
        server on a port is told apart from another program there by it."""
        if self.pid <= 0:
            return ""
        if sys.platform == "win32":
            return self._command_line_on_windows()
        try:
            return Path(f"/proc/{self.pid}/cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace").strip()
        except OSError:
            return ""

    def _command_line_on_windows(self) -> str:
        """Asked through NtQueryInformationProcess, which answers the command line as a UNICODE_STRING followed by its
        text, once it is given room for both."""
        kernel, ntdll = ctypes.windll.kernel32, ctypes.windll.ntdll
        kernel.OpenProcess.restype = ctypes.c_void_p
        handle = kernel.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, self.pid)
        if not handle:
            return ""
        needed = ctypes.c_ulong(0)
        try:
            ntdll.NtQueryInformationProcess(ctypes.c_void_p(handle), _COMMAND_LINE_INFORMATION, None, 0, ctypes.byref(needed))
            answer = ctypes.create_string_buffer(max(needed.value, ctypes.sizeof(_UnicodeString)))
            asked = ntdll.NtQueryInformationProcess(ctypes.c_void_p(handle), _COMMAND_LINE_INFORMATION, answer, ctypes.sizeof(answer), ctypes.byref(needed))
        finally:
            kernel.CloseHandle(ctypes.c_void_p(handle))
        if asked != 0:
            return ""
        text = _UnicodeString.from_buffer(answer)
        return ctypes.wstring_at(text.buffer, text.length // ctypes.sizeof(ctypes.c_wchar)) if text.buffer else ""

    @property
    def working_folder(self) -> str:
        """The folder the process works in now, such as the folder a server's script was started in; empty when no
        process has the id or the system does not say. A server of one project is told apart from another project's
        server of a script of the same name by it."""
        if self.pid <= 0:
            return ""
        if sys.platform == "win32":
            return self._working_folder_on_windows()
        try:
            return os.readlink(f"/proc/{self.pid}/cwd")
        except OSError:
            return ""

    def _working_folder_on_windows(self) -> str:
        """Read from the process's own memory, which only it and processes allowed to read it see: its environment block
        (PEB) names its parameters, whose current directory is a UNICODE_STRING (*_WorkingFolderPlaces*)."""
        kernel = ctypes.windll.kernel32
        kernel.OpenProcess.restype = ctypes.c_void_p
        handle = kernel.OpenProcess(_PROCESS_QUERY_INFORMATION | _PROCESS_VM_READ, False, self.pid)
        if not handle:
            return ""
        try:
            return _WorkingFolderPlaces().read(ctypes.c_void_p(handle))
        finally:
            kernel.CloseHandle(ctypes.c_void_p(handle))


class ProcessNotStopped(Exception):
    """A process was asked to stop and is still running."""

    def __init__(self, pid: int, cause: BaseException | None = None) -> None:
        reason = f": {cause}" if cause is not None else ""
        super().__init__(f"process {pid} is still running after it was asked to stop{reason}")
        self.pid = pid
        self.cause = cause

