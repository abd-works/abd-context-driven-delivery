"""The CDD launcher and the processes it owns. A *LaunchedProcess* is one process CDD keeps under a name, such as a lane's
cdd server, its front door, or a test run: `start()` starts it outside every chat's Windows job, past the chat that
asked for it, `running` is the process it started while that still runs, and `stop()` ends that process and no other.
Its pid file, which names the process by its id and the time it started, is its own private record.

*OutsideJobLauncher* is the per-user launcher every start goes through: a starter that no Windows job holds starts the
process itself, with no console window; a starter inside a job, as every chat is, has a scheduled task that Task
Scheduler runs outside every job start it, from a request file, and waits seconds, not minutes, for its answer."""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import time
import uuid
from collections.abc import Mapping
from pathlib import Path
from typing import NamedTuple
from xml.sax.saxutils import escape as xml_escape

from harness.process.log_timestamp import LogTimestamp
from harness.process.outside_job_launcher import AppendOnlyLog
from harness.process.process import BackgroundStart, PythonInterpreter, RunningProcess

# What the launcher's task runs: this script, copied into the launcher's folder.
_LAUNCHER_SCRIPT = Path(__file__).resolve().parent / "outside_job_launcher.py"
# The per-user scheduled task that runs the launcher, outside every Windows job.
LAUNCHER_TASK_NAME = "CDD Launcher"
# How long a start waits for the launcher's answer: it answers in well under a second once Task Scheduler runs it, but a
# busy Task Scheduler can take many seconds to run it. A start waits half of it, then makes the task again and runs it
# once more, in case the task was changed or broken.
LAUNCHER_ANSWER_SECONDS = 30
# Windows' answer to a start breaking away from a job that refuses it: ERROR_ACCESS_DENIED.
_ACCESS_DENIED = 5
# The Windows known folder of the user's profile: the user's home folder whatever HOME or USERPROFILE says.
_PROFILE_FOLDER_ID = "{5E6C858F-0E22-4760-9AFE-EA3317B67173}"
# How long ``schtasks`` may take to create, run, or delete the task; it answers in a fraction of a second.
_SCHTASKS_SECONDS = 15
# How often a start looks for the launcher's answer.
_ANSWER_POLL_SECONDS = 0.05
# The task: started only on demand, as many at once as asked, with no time limit and on battery too, run as the user
# with no elevation and no window. Priority 4 is the priority of a program a person starts, for the processor, memory and
# the disk alike, and what the task starts inherits it. Left out, Windows takes 7, which puts a server behind every other
# program for all three: on a busy machine on 2026-12-15 the cdd server stood still for 81 seconds, its heartbeat with it.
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
    <Priority>4</Priority>
  </Settings>
  <Principals><Principal id="Author"><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Actions Context="Author"><Exec><Command>{python}</Command><Arguments>{arguments}</Arguments></Exec></Actions>
</Task>
"""


class OutsideJobStartFailed(Exception):
    """The launcher did not start the process it was asked for; the message says what failed and how to fix it."""

    def __init__(self, command: list[str], reason: str) -> None:
        super().__init__(f"could not start {subprocess.list2cmdline(command)} outside the caller's Windows job: {reason}")
        self.command = command


class PidFileUnreadable(Exception):
    """A process's pid file holds something other than the process it names, so which process it meant cannot be told."""

    def __init__(self, path: Path, cause: Exception) -> None:
        super().__init__(f"the pid file {path} cannot be read ({cause}); delete it once its process is stopped")
        self.path = path


class OutsideJobLauncher:
    """The per-user CDD launcher. A start is first made here, with no console window, breaking away from the Windows job
    the starter is in. Where the job refuses, as a chat's can, which ends its children with the chat, the start writes
    a request into the launcher's folder, runs the launcher's scheduled task, and waits up to
    ``LAUNCHER_ANSWER_SECONDS`` for the answer (``outside_job_launcher.py``). The task and the launcher's copy of that
    script are made by the installer or the first start, and made again when they differ from what this code makes."""

    def __init__(self, folder: Path, task_name: str, python: str | None = None) -> None:
        self.folder = Path(folder)
        self.task_name = task_name
        self._python = python or PythonInterpreter(getattr(sys, "_base_executable", sys.executable)).windowless

    @classmethod
    def for_this_user(cls) -> OutsideJobLauncher:
        """The launcher of the user running this process, kept in their profile folder. The profile is read from Windows,
        not from HOME or USERPROFILE, which a test sets to a folder of its own, so every process of the user shares the
        one task. Not under their local application data: Windows gives a packaged app, such as the Claude desktop app
        every chat runs in, a private copy of that folder, so Task Scheduler would not find there the launcher a chat
        wrote."""
        return cls(_profile_folder() / ".cdd-launcher", LAUNCHER_TASK_NAME)

    def ensure(self) -> None:
        """Make the launcher's script and task, or make them again where they differ from this code's."""
        (self.folder / "requests").mkdir(parents=True, exist_ok=True)
        script = _LAUNCHER_SCRIPT.read_text(encoding="utf-8")
        if not self._script.is_file() or self._script.read_text(encoding="utf-8") != script:
            self._script.write_text(script, encoding="utf-8")
        if not self._made.is_file() or self._made.read_text(encoding="utf-16") != self._definition:
            self._make_task()

    def remove(self) -> None:
        """Delete the task; the next start makes it again."""
        self._schtasks("/delete", "/tn", self.task_name, "/f", must_succeed=False)
        self._made.unlink(missing_ok=True)

    def start(self, command: list[str], folder: Path, environment: dict[str, str], log_path: Path) -> RunningProcess:
        """Start command in folder with environment, outside every Windows job, its output appended to log_path, and
        answer the process started; raises *OutsideJobStartFailed* saying what failed and how to fix it."""
        started = self._start_here(command, folder, environment, log_path)
        if started is not None:
            return started
        _note(log_path, "the Windows job refused breakaway; the CDD launcher starts it outside every job")
        return self._start_through_task(command, folder, environment, log_path)

    def _start_through_task(self, command: list[str], folder: Path, environment: dict[str, str], log_path: Path) -> RunningProcess:
        self.ensure()
        request = self._request(command, folder, environment, log_path)
        self._run_task(command)
        answer = self._answer_to(request, LAUNCHER_ANSWER_SECONDS / 2)
        if answer is None and request.is_file():
            self._make_task()
            self._run_task(command)
            answer = self._answer_to(request, LAUNCHER_ANSWER_SECONDS / 2)
        if answer is None:
            raise OutsideJobStartFailed(command, self._unanswered(request))
        if "pid" not in answer:
            raise OutsideJobStartFailed(command, f"the launcher could not start it in {folder}: {answer.get('error')}")
        return RunningProcess(int(answer["pid"]))

    def _start_here(self, command: list[str], folder: Path, environment: dict[str, str], log_path: Path) -> RunningProcess | None:
        """The process started here, breaking away from the starter's job; none when the job refuses breakaway."""
        background = BackgroundStart()
        try:
            with AppendOnlyLog(log_path).opened() as log:
                started = subprocess.Popen(command, cwd=str(folder), env=environment, stdin=subprocess.DEVNULL, stdout=log,
                                           stderr=subprocess.STDOUT, creationflags=background.creationflags,
                                           startupinfo=background.startupinfo, close_fds=True)
        except PermissionError as refused:
            if getattr(refused, "winerror", None) == _ACCESS_DENIED:
                return None
            raise OutsideJobStartFailed(command, f"it could not be started in {folder}: {refused}") from refused
        except OSError as refused:
            raise OutsideJobStartFailed(command, f"it could not be started in {folder}: {refused}") from refused
        return RunningProcess(started.pid)

    @property
    def _script(self) -> Path:
        return self.folder / "launcher.py"

    @property
    def _made(self) -> Path:
        """The definition the task was last made from."""
        return self.folder / "task.xml"

    @property
    def _definition(self) -> str:
        arguments = subprocess.list2cmdline([str(self._script), str(self.folder)])
        return _LAUNCHER_TASK_XML.format(python=xml_escape(self._python), arguments=xml_escape(arguments))

    def _make_task(self) -> None:
        self._made.write_text(self._definition, encoding="utf-16")
        self._schtasks("/create", "/tn", self.task_name, "/xml", str(self._made), "/f")

    def _request(self, command: list[str], folder: Path, environment: dict[str, str], log_path: Path) -> Path:
        request = self.folder / "requests" / f"{uuid.uuid4().hex}.json"
        writing = request.with_suffix(".writing")
        fields = {"command": command, "cwd": str(folder), "env": environment, "log": str(Path(log_path).resolve())}
        writing.write_text(json.dumps(fields), encoding="utf-8")
        writing.replace(request)
        return request

    def _run_task(self, command: list[str]) -> None:
        """Run the task, making it again first when Task Scheduler no longer has it, as after someone deleted it."""
        if self._schtasks("/run", "/tn", self.task_name, must_succeed=False):
            return
        self._make_task()
        if not self._schtasks("/run", "/tn", self.task_name, must_succeed=False):
            raise OutsideJobStartFailed(command, f"Task Scheduler would not run the task {self.task_name!r}; {self._repair}")

    def _answer_to(self, request: Path, wait_seconds: float) -> dict | None:
        """The launcher's answer to request, waited for up to wait_seconds; none when it has not come."""
        answer = self.folder / "answers" / request.name
        deadline = time.monotonic() + wait_seconds
        while not answer.is_file():
            if time.monotonic() > deadline:
                return None
            time.sleep(_ANSWER_POLL_SECONDS)
        fields = json.loads(answer.read_text(encoding="utf-8"))
        answer.unlink(missing_ok=True)
        return fields

    def _unanswered(self, request: Path) -> str:
        """Why no answer came, the request withdrawn so no launcher starts it after the caller gave up. The task was made
        again once already, so the repair is the person's."""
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


class EnvironmentChanges(NamedTuple):
    """What a start's environment set or changed on top of the environment of the process that started it, and the
    names it left out of it: all of a start's environment a pid file keeps. The starter's own variables, such as a
    chat's messaging token and its account and organisation ids, stay out of the file, since it is plain text and
    outlives the process; a start again takes them from its own environment."""

    variables: dict[str, str]
    left_out: tuple[str, ...]

    @classmethod
    def from_environment(cls, environment: Mapping[str, str], inherited: Mapping[str, str]) -> EnvironmentChanges:
        """The changes environment makes to inherited, the environment of the process that starts it."""
        variables = {name: value for name, value in environment.items() if inherited.get(name) != value}
        return cls(variables, tuple(sorted(name for name in inherited if name not in environment)))

    @classmethod
    def from_fields(cls, fields: dict) -> EnvironmentChanges:
        return cls(dict(fields["variables"]), tuple(fields["left_out"]))

    def fields(self) -> dict:
        return {"variables": self.variables, "left_out": list(self.left_out)}

    def applied_to(self, inherited: Mapping[str, str]) -> dict[str, str]:
        """inherited, without the names left out and with the variables set."""
        kept = {name: value for name, value in inherited.items() if name not in self.left_out}
        return {**kept, **self.variables}


class ProcessStart(NamedTuple):
    """What a launched process was started with, so it can be started again the same way: its environment as the
    changes the start made to its starter's own, never the whole environment."""

    command: list[str]
    folder: Path
    environment_changes: EnvironmentChanges
    log_path: Path

    @classmethod
    def from_fields(cls, fields: dict) -> ProcessStart:
        return cls(fields["command"], Path(fields["folder"]), EnvironmentChanges.from_fields(fields["environment_changes"]), Path(fields["log_path"]))

    def fields(self) -> dict:
        return {"command": self.command, "folder": str(self.folder), "environment_changes": self.environment_changes.fields(),
                "log_path": str(self.log_path)}


class LaunchedProcess:
    """One process CDD keeps under a name, such as a lane's cdd server, started through the launcher and named in its
    own pid file by its id and the time it started, since the system gives an ended process's id to a later one. A
    stop ends only the process named there, so nothing CDD did not start is ever stopped, whatever holds the port it
    would use."""

    def __init__(self, name: str, pid_file: Path, launcher: OutsideJobLauncher | None = None) -> None:
        self.name = name
        self._pid_file = Path(pid_file)
        self._launcher = launcher or OutsideJobLauncher.for_this_user()

    def __str__(self) -> str:
        return self.name

    def start(self, command: list[str], folder: Path, environment: dict[str, str], log_path: Path) -> RunningProcess:
        """Start command in folder with environment, its output appended to log_path, and keep the process started as
        this one's; raises *OutsideJobStartFailed* saying what failed and how to fix it."""
        started = self._launcher.start(command, folder, environment, log_path)
        changes = EnvironmentChanges.from_environment(environment, os.environ)
        self._record(started, ProcessStart(command, Path(folder), changes, Path(log_path)))
        return started

    def start_again(self, previous: ProcessStart) -> RunningProcess:
        """Start the process as previous started it, with this process's own environment and the changes previous made
        to its starter's; raises *OutsideJobStartFailed* saying what failed and how to fix it."""
        environment = previous.environment_changes.applied_to(os.environ)
        return self.start(previous.command, previous.folder, environment, previous.log_path)

    @property
    def started_with(self) -> ProcessStart | None:
        """What this one last started its process with, so a restart whose new code does not start can start the
        process it replaced again; none when it started none."""
        try:
            fields = json.loads(self._pid_file.read_text(encoding="utf-8")).get("start")
            return ProcessStart.from_fields(fields) if fields else None
        except FileNotFoundError:
            return None
        except (ValueError, KeyError, TypeError) as unreadable:
            raise PidFileUnreadable(self._pid_file, unreadable) from unreadable

    @property
    def running(self) -> RunningProcess | None:
        """The process this one started, while it still runs; none when it started none, or that one has ended."""
        try:
            fields = json.loads(self._pid_file.read_text(encoding="utf-8"))
            named, started = RunningProcess(int(fields["pid"])), fields["started_at"]
        except FileNotFoundError:
            return None
        except (ValueError, KeyError, TypeError) as unreadable:
            raise PidFileUnreadable(self._pid_file, unreadable) from unreadable
        running_since = named.started_at
        if running_since is None or (started is not None and running_since.isoformat() != started):
            return None
        return named

    def owns(self, process: RunningProcess) -> bool:
        """Whether process is the one this one started, or that one's child: a Python of a virtual environment starts
        the base Python, which does the work, as its child."""
        named = self.running
        return named is not None and (process.pid == named.pid or process.parent_pid == named.pid)

    def stop(self, wait_seconds: float) -> None:
        """End the process this one started and every process it started, waiting up to wait_seconds for it, and forget
        it; raises *ProcessNotStopped* when it keeps running. Ending only the process named would leave the base Python
        a virtual environment's Python started running on its own."""
        named = self.running
        if named is not None:
            _end_tree(named, wait_seconds)
            named.stop(wait_seconds)
        self._pid_file.unlink(missing_ok=True)

    def _record(self, process: RunningProcess, start: ProcessStart) -> None:
        started = process.started_at
        fields = {"name": self.name, "pid": process.pid, "started_at": started.isoformat() if started else None, "start": start.fields()}
        self._pid_file.parent.mkdir(parents=True, exist_ok=True)
        writing = self._pid_file.with_name(f"{self._pid_file.name}.writing")
        writing.write_text(json.dumps(fields), encoding="utf-8")
        writing.replace(self._pid_file)


def _end_tree(process: RunningProcess, wait_seconds: float) -> None:
    """End process and the processes it started, on Windows; elsewhere its stop alone ends it."""
    if sys.platform != "win32":
        return
    try:
        subprocess.run(["taskkill.exe", "/T", "/F", "/PID", str(process.pid)], capture_output=True, check=False,
                       timeout=wait_seconds, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired):
        # The stop that follows waits for the process itself and raises ProcessNotStopped when it is still running.
        return


def _profile_folder() -> Path:
    """The user's profile folder as Windows keeps it; the home folder elsewhere."""
    if sys.platform != "win32":
        return Path.home()
    folder = ctypes.c_wchar_p()
    shell = ctypes.windll.shell32
    if shell.SHGetKnownFolderPath(ctypes.byref(_Guid(_PROFILE_FOLDER_ID)), 0, None, ctypes.byref(folder)) != 0:
        return Path.home()
    try:
        return Path(folder.value)
    finally:
        ctypes.windll.ole32.CoTaskMemFree(folder)


class _Guid(ctypes.Structure):
    """A Windows GUID, read from its text."""

    _fields_ = [("first", ctypes.c_uint32), ("second", ctypes.c_uint16), ("third", ctypes.c_uint16), ("rest", ctypes.c_ubyte * 8)]

    def __init__(self, text: str) -> None:
        super().__init__()
        ctypes.windll.ole32.CLSIDFromString(ctypes.c_wchar_p(text), ctypes.byref(self))


def _note(log_path: Path, line: str) -> None:
    """Write line to the log, stamped with the time, before the started process writes there."""
    with open(log_path, "a", encoding="utf-8") as log:
        log.write(f"{LogTimestamp.now()} {line}\n")
