"""Heavy: a real background start from a starter inside a Windows job that kills every process it holds when it closes
and refuses breakaway, as a chat's job does. The start goes through the CDD launcher, a scheduled task Task Scheduler
runs outside every job; the started process is outside the job and outlives it, and the launched process that started
it, which keeps it in its pid file, stops it. Windows only.

The starter runs the base Python, not the virtual environment's ``python.exe``: that one is a small program that starts
the base Python inside a job of its own, which lets its children break away into the job above it, so a starter run
through it would not meet the refusal a chat's job gives.

Every example uses a launcher with a test-only task name and folder, and the task is deleted at the end.

Story: story_tests/register-and-install-toolsets/serve-cdd-code-in-lanes/keep-a-lane-s-server-running-after-its-chat-ends/
"""
import ctypes
import json
import os
import shutil
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

from expects import be_below, be_false, be_none, be_true, contain, equal, expect
from mamba import after, before, description, it

from harness.process.launcher import LAUNCHER_ANSWER_SECONDS, LaunchedProcess, OutsideJobLauncher
from harness.process.process import RunningProcess
from harness.process.process_priority import ProcessPriority
from space.session.spec_support.spec_folders import SPEC_FOLDERS

REPO = Path(__file__).resolve().parents[2]
# A job whose processes all end when its last handle closes, and which lets none of them break away.
_KILL_ON_JOB_CLOSE = 0x2000
_BREAKAWAY_OK = 0x800
_EXTENDED_LIMIT_INFORMATION = 9
_CREATE_SUSPENDED = 0x4
# How long the started process runs, how long the spec waits on it, and how fast a start must be.
_RUN_SECONDS = 6
_WAIT_SECONDS = 15
_START_LIMIT_SECONDS = 5
_PROBE = "started-outside-the-job"
_TEST_TASK = f"CDD Launcher heavy spec {os.getpid()}"
# The starter: inside the job, it starts the command in the background and prints how it went, then waits to be killed.
_STARTER = """
import json, os, sys, time
from pathlib import Path
from harness.process.launcher import LaunchedProcess, OutsideJobLauncher, OutsideJobStartFailed
folder, task, python, log_path, pid_path, cwd, command = json.loads(sys.stdin.readline())
began = time.monotonic()
try:
    probe = LaunchedProcess("probe", Path(pid_path), OutsideJobLauncher(Path(folder), task, python))
    answer = {"pid": probe.start(command, Path(cwd), dict(os.environ, CDD_PROBE="%s"), Path(log_path)).pid}
except OutsideJobStartFailed as failed:
    answer = {"failed": str(failed)}
answer["seconds"] = time.monotonic() - began
print(json.dumps(answer), flush=True)
sys.stdin.readline()
""" % _PROBE


class _IoCounters(ctypes.Structure):
    _fields_ = [(name, ctypes.c_ulonglong) for name in ("reads", "writes", "others", "read_bytes", "written_bytes", "other_bytes")]


class _BasicLimits(ctypes.Structure):
    _fields_ = [
        ("process_time", ctypes.c_longlong), ("job_time", ctypes.c_longlong), ("flags", wintypes.DWORD),
        ("minimum_working_set", ctypes.c_size_t), ("maximum_working_set", ctypes.c_size_t), ("process_limit", wintypes.DWORD),
        ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD), ("scheduling", wintypes.DWORD),
    ]


class _ExtendedLimits(ctypes.Structure):
    _fields_ = [
        ("basic", _BasicLimits), ("io", _IoCounters), ("process_memory", ctypes.c_size_t), ("job_memory", ctypes.c_size_t),
        ("peak_process_memory", ctypes.c_size_t), ("peak_job_memory", ctypes.c_size_t),
    ]


class ChatJob:
    """A Windows job like a chat's: closing it kills every process it holds, and it refuses breakaway unless made
    allowing it, as some chats' jobs do."""

    def __init__(self, allows_breakaway: bool = False) -> None:
        self._kernel = ctypes.windll.kernel32
        self._kernel.CreateJobObjectW.restype = wintypes.HANDLE
        self.handle = self._kernel.CreateJobObjectW(None, None)
        limits = _ExtendedLimits()
        limits.basic.flags = _KILL_ON_JOB_CLOSE | (_BREAKAWAY_OK if allows_breakaway else 0)
        self._kernel.SetInformationJobObject(wintypes.HANDLE(self.handle), _EXTENDED_LIMIT_INFORMATION, ctypes.byref(limits), ctypes.sizeof(limits))

    def starter(self) -> subprocess.Popen:
        """A Python starter running inside this job from its first instruction."""
        environment = dict(os.environ, PYTHONPATH=os.pathsep.join([str(REPO), str(REPO / ".venv" / "Lib" / "site-packages")]))
        process = subprocess.Popen([sys._base_executable, "-c", _STARTER], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   text=True, env=environment, creationflags=_CREATE_SUSPENDED)
        self._kernel.AssignProcessToJobObject(wintypes.HANDLE(self.handle), wintypes.HANDLE(int(process._handle)))
        ctypes.windll.ntdll.NtResumeProcess(wintypes.HANDLE(int(process._handle)))
        return process

    def holds(self, pid: int) -> bool:
        handle = self._kernel.OpenProcess(0x1000, False, pid)
        inside = wintypes.BOOL()
        try:
            self._kernel.IsProcessInJob(wintypes.HANDLE(handle), wintypes.HANDLE(self.handle), ctypes.byref(inside))
        finally:
            self._kernel.CloseHandle(handle)
        return bool(inside.value)

    def close(self) -> None:
        self._kernel.CloseHandle(wintypes.HANDLE(self.handle))


def _launcher_folder() -> Path:
    """A launcher folder in the home folder, as the user's launcher has: Windows gives a packaged app, such as the
    Claude desktop app, a private copy of the local application data, which Task Scheduler does not see."""
    return Path(SPEC_FOLDERS.made(prefix=".cdd-launcher-spec-", dir=Path.home()))


def _wait_for(done, seconds: float) -> bool:
    deadline = time.monotonic() + seconds
    while not done():
        if time.monotonic() > deadline:
            return False
        time.sleep(0.1)
    return True


def _start_from_a_chat_job(launcher_folder: Path, folder: Path, command: list[str], cwd: Path | None = None,
                           python: str | None = None, allows_breakaway: bool = False) -> tuple[ChatJob, subprocess.Popen, dict]:
    """Start command from a starter inside a chat's job, in cwd (folder when none), its log and pid file in folder."""
    job = ChatJob(allows_breakaway)
    starter = job.starter()
    request = [str(launcher_folder), _TEST_TASK, python, str(folder / "server.log"), str(folder / "server.pid"), str(cwd or folder), command]
    starter.stdin.write(json.dumps(request) + "\n")
    starter.stdin.flush()
    return job, starter, json.loads(starter.stdout.readline())


with description("a background start from a chat's Windows job that refuses breakaway") as self:
    with before.all:
        self.windows = sys.platform == "win32"
        if self.windows:
            self.launcher_folder = _launcher_folder()
            self.folder = Path(SPEC_FOLDERS.made(prefix="outside-job-"))
            command = [sys.executable, "-c", f"import os,time; print(os.environ['CDD_PROBE'], os.getcwd(), flush=True); time.sleep({_RUN_SECONDS})"]
            self.job, self.starter, self.answer = _start_from_a_chat_job(self.launcher_folder, self.folder, command)
            self.started = RunningProcess(self.answer.get("pid", 0))
            self.inside_job = self.job.holds(self.started.pid) if self.started.alive else None
            self.priority = ProcessPriority.of(self.started.pid)
            self.job.close()
            self.starter.wait(_WAIT_SECONDS)

    with after.all:
        if self.windows:
            OutsideJobLauncher(self.launcher_folder, _TEST_TASK).remove()
            shutil.rmtree(self.launcher_folder, ignore_errors=True)

    with it("should start the process in under five seconds through the launcher"):
        if self.windows:
            expect(self.answer.get("failed")).to(be_none)
            expect(self.answer["seconds"]).to(be_below(_START_LIMIT_SECONDS))

    with it("should start the process outside the chat's job"):
        expect(not self.windows or self.inside_job is False).to(be_true)

    # The cdd server stood still for 81 seconds on 2026-12-15, behind every other program for the processor, disk and memory.
    with it("should start the process at the priority of a program a person starts"):
        if self.windows:
            expect(self.priority).to(equal(ProcessPriority.normal()))

    with it("should keep the started process running after the job killed its starter"):
        expect(not self.windows or (self.starter.returncode is not None and self.started.alive)).to(be_true)

    with it("should append its output, from its own environment and folder, to the log"):
        if self.windows:
            log = self.folder / "server.log"
            _wait_for(lambda: _PROBE in log.read_text(encoding="utf-8"), _WAIT_SECONDS)
            expect(log.read_text(encoding="utf-8")).to(contain(f"{_PROBE} {self.folder}"))

    with it("should keep the started process as the launched process's own"):
        if self.windows:
            expect(LaunchedProcess("probe", self.folder / "server.pid").running.pid).to(equal(self.started.pid))

    with it("should stop the started process when the launched process is stopped"):
        if self.windows:
            LaunchedProcess("probe", self.folder / "server.pid").stop(_WAIT_SECONDS)
            expect(self.started.alive).to(be_false)


with description("a background start from a chat's job, in a folder that is not there") as self:
    with before.all:
        self.windows = sys.platform == "win32"
        if self.windows:
            self.launcher_folder = _launcher_folder()
            folder = Path(SPEC_FOLDERS.made(prefix="outside-job-"))
            job, starter, self.answer = _start_from_a_chat_job(self.launcher_folder, folder, [sys.executable, "-c", "pass"], folder / "not-there")
            job.close()

    with after.all:
        if self.windows:
            OutsideJobLauncher(self.launcher_folder, _TEST_TASK).remove()
            shutil.rmtree(self.launcher_folder, ignore_errors=True)

    with it("should refuse with OutsideJobStartFailed naming the folder, within five seconds"):
        if self.windows:
            expect(self.answer.get("failed", "")).to(contain("not-there"))
            expect(self.answer["seconds"]).to(be_below(_START_LIMIT_SECONDS))


with description("a background start from a chat's job, through a launcher whose Python is gone") as self:
    with before.all:
        self.windows = sys.platform == "win32"
        if self.windows:
            self.launcher_folder = _launcher_folder()
            folder = Path(SPEC_FOLDERS.made(prefix="outside-job-"))
            gone = str(folder / "no-python" / "pythonw.exe")
            job, starter, self.answer = _start_from_a_chat_job(self.launcher_folder, folder, [sys.executable, "-c", "pass"], python=gone)
            job.close()

    with after.all:
        if self.windows:
            OutsideJobLauncher(self.launcher_folder, _TEST_TASK).remove()
            shutil.rmtree(self.launcher_folder, ignore_errors=True)

    with it("should refuse with OutsideJobStartFailed within the launcher's wait, saying how to repair the task"):
        if self.windows:
            expect(self.answer.get("failed", "")).to(contain("schtasks /delete"))

    with it("should give up within the launcher's wait rather than hang"):
        if self.windows:
            expect(self.answer["seconds"]).to(be_below(LAUNCHER_ANSWER_SECONDS + _START_LIMIT_SECONDS))


# A test run with its own home folder made the user's task run a launcher in that folder, so every start waited out
# its whole wait and failed, while the launcher's own copy of the task's definition still matched.
with description("a background start from a chat's job, through a launcher whose task another launcher changed") as self:
    with before.all:
        self.windows = sys.platform == "win32"
        if self.windows:
            self.launcher_folder = _launcher_folder()
            self.other_folder = _launcher_folder()
            OutsideJobLauncher(self.launcher_folder, _TEST_TASK).ensure()
            OutsideJobLauncher(self.other_folder, _TEST_TASK).ensure()
            shutil.rmtree(self.other_folder, ignore_errors=True)
            folder = Path(SPEC_FOLDERS.made(prefix="outside-job-"))
            job, starter, self.answer = _start_from_a_chat_job(self.launcher_folder, folder, [sys.executable, "-c", "pass"])
            job.close()

    with after.all:
        if self.windows:
            OutsideJobLauncher(self.launcher_folder, _TEST_TASK).remove()
            shutil.rmtree(self.launcher_folder, ignore_errors=True)

    with it("should make the task again and start the process"):
        if self.windows:
            expect(self.answer.get("failed")).to(be_none)

    with it("should start it within the launcher's wait"):
        if self.windows:
            expect(self.answer["seconds"]).to(be_below(LAUNCHER_ANSWER_SECONDS))


# A stable pin waited on Task Scheduler and left the lane with no server, where a start breaking away worked at once.
with description("a background start from a chat's Windows job that allows breakaway") as self:
    with before.all:
        self.windows = sys.platform == "win32"
        if self.windows:
            self.launcher_folder = _launcher_folder()
            self.folder = Path(SPEC_FOLDERS.made(prefix="outside-job-"))
            command = [sys.executable, "-c", f"import time; time.sleep({_RUN_SECONDS})"]
            self.job, self.starter, self.answer = _start_from_a_chat_job(self.launcher_folder, self.folder, command, allows_breakaway=True)
            self.started = RunningProcess(self.answer.get("pid", 0))
            self.inside_job = self.job.holds(self.started.pid) if self.started.alive else None
            self.job.close()
            self.starter.wait(_WAIT_SECONDS)

    with after.all:
        if self.windows:
            LaunchedProcess("probe", self.folder / "server.pid").stop(_WAIT_SECONDS)
            shutil.rmtree(self.launcher_folder, ignore_errors=True)

    with it("should start the process itself, never asking Task Scheduler"):
        if self.windows:
            expect((self.launcher_folder / "task.xml").exists()).to(be_false)

    with it("should start the process outside the chat's job"):
        expect(not self.windows or self.inside_job is False).to(be_true)

    with it("should keep the started process running after the job killed its starter"):
        expect(not self.windows or self.started.alive).to(be_true)
