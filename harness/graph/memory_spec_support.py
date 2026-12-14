"""Spec support for what the graph costs in memory on a real-size project: a copy of this repository's files at HEAD,
and a process's memory, this process's or another's, such as a graph's kept worker, read from the system as Task
Manager reads it, never by attaching to the process."""

from __future__ import annotations

import gc
import io
import json
import os
import subprocess
import sys
import tarfile
import threading
import time
from pathlib import Path

from harness.graph.file_lines import long_path

REPOSITORY = Path(__file__).resolve().parents[2]
# What a copy leaves out: the sessions, about 520 MB, and the design canvas's versions, about 400 MB, which no graph
# spec reads; the copy is then 68 MB, written in about 6 s.
LEFT_OUT = [":(exclude).sessions", ":(exclude)harness/.context/ux/design-canvas"]
_MB = 2**20


def copy_of_repository(target: Path) -> None:
    """Write this repository's files at HEAD into target, where their whole path may be longer than Windows opens
    plainly."""
    archived = subprocess.run(["git", "archive", "HEAD", "--", ".", *LEFT_OUT], cwd=REPOSITORY, capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(archived)) as archive:
        for member in archive:
            if member.isfile():
                written = long_path(target / member.name)
                written.parent.mkdir(parents=True, exist_ok=True)
                written.write_bytes(archive.extractfile(member).read())


class ProcessMemory:
    """The memory of one process, this one when no pid is given: what it keeps, its private bytes once every cycle this
    process could collect is collected, and the most its working set reaches while a block runs, sampled on a thread
    of its own."""

    _SAMPLED_EVERY_SECONDS = 0.005

    def __init__(self, pid: int | None = None) -> None:
        self._pid = pid
        self._sampling = False
        self.highest = 0.0

    def kept(self) -> float:
        """The MB the process keeps, once every cycle this process holds outside the frozen heap is collected."""
        if self._pid is None:
            gc.collect()
        return self.private()

    def objects_kept(self) -> int:
        """How many blocks the interpreter's object allocator holds for live objects in this process, once every cycle
        outside the frozen heap is collected: what the objects still held take, without the arenas a few of them keep
        from going back to the system, which private bytes count too."""
        gc.collect()
        return sys.getallocatedblocks()

    def private(self) -> float:
        """The MB of the process's private bytes, as they are now."""
        if os.name == "nt":
            return self._windows_counters().PrivateUsage / _MB
        return self._status_kilobytes("RssAnon") * 1024 / _MB

    def working_set(self) -> float:
        if os.name == "nt":
            return self._windows_counters().WorkingSetSize / _MB
        return self._status_kilobytes("VmRSS") * 1024 / _MB

    def __enter__(self) -> ProcessMemory:
        self.highest = self.working_set()
        self._sampling = True
        self._sampler = threading.Thread(target=self._sampled, name="memory-sampler", daemon=True)
        self._sampler.start()
        return self

    def __exit__(self, *_exception) -> None:
        self._sampling = False
        self._sampler.join()

    def _sampled(self) -> None:
        while self._sampling:
            self.highest = max(self.highest, self.working_set())
            time.sleep(self._SAMPLED_EVERY_SECONDS)

    def _windows_counters(self):
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t), ("PrivateUsage", ctypes.c_size_t),
            ]

        kernel = ctypes.WinDLL("kernel32")
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        status = ctypes.WinDLL("psapi")
        status.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        # Reading another process's counters asks only to query it: PROCESS_QUERY_LIMITED_INFORMATION.
        handle = kernel.GetCurrentProcess() if self._pid is None else kernel.OpenProcess(0x1000, False, self._pid)
        counters = Counters()
        counters.cb = ctypes.sizeof(Counters)
        try:
            status.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
        finally:
            if self._pid is not None:
                kernel.CloseHandle(handle)
        return counters

    def _status_kilobytes(self, field: str) -> int:
        for line in Path(f"/proc/{self._pid or 'self'}/status").read_text(encoding="utf-8").splitlines():
            if line.startswith(field + ":"):
                return int(line.split()[1])
        raise LookupError(f"/proc/{self._pid or 'self'}/status gives no {field}")


class ProcessTreeMemory:
    """The most memory this process and every process it started, and they started in turn, such as the graphs' kept
    workers, held at once while a block runs: their working sets added up, sampled on a thread of its own. A heavy spec
    that warms several graphs holds it to a budget, since one run of it took 14 GB and starved the live cdd server (#227)."""

    _SAMPLED_EVERY_SECONDS = 0.05

    def __init__(self) -> None:
        self._sampling = False
        self.highest = 0.0

    def __enter__(self) -> ProcessTreeMemory:
        self.highest = self.working_sets()
        self._sampling = True
        self._sampler = threading.Thread(target=self._sampled, name="process-tree-memory-sampler", daemon=True)
        self._sampler.start()
        return self

    def __exit__(self, *_exception) -> None:
        self._sampling = False
        self._sampler.join()

    def working_sets(self) -> float:
        """The MB the working sets of this process and every process below it add up to now; a process that ended
        while it was read counts nothing."""
        total = 0.0
        for pid in [os.getpid(), *self._descendants()]:
            try:
                total += ProcessMemory(pid if pid != os.getpid() else None).working_set()
            except (OSError, LookupError):
                continue
        return total

    def _sampled(self) -> None:
        while self._sampling:
            self.highest = max(self.highest, self.working_sets())
            time.sleep(self._SAMPLED_EVERY_SECONDS)

    def _descendants(self) -> list[int]:
        parents = self._parents()
        below: list[int] = []
        reached = {os.getpid()}
        grew = True
        while grew:
            grew = False
            for pid, parent in parents.items():
                if parent in reached and pid not in reached:
                    reached.add(pid)
                    below.append(pid)
                    grew = True
        return below

    def _parents(self) -> dict[int, int]:
        """Each running process's parent, by pid."""
        if os.name != "nt":
            parents: dict[int, int] = {}
            for status in Path("/proc").glob("[0-9]*/stat"):
                try:
                    fields = status.read_text(encoding="utf-8").rsplit(")", 1)[1].split()
                except OSError:
                    continue
                parents[int(status.parent.name)] = int(fields[1])
            return parents
        return _windows_parents()


def _windows_parents() -> dict[int, int]:
    """Each running Windows process's parent, by pid, from a snapshot of every process."""
    import ctypes
    from ctypes import wintypes

    class Entry(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
            ("szExeFile", ctypes.c_char * 260),
        ]

    kernel = ctypes.WinDLL("kernel32")
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel.Process32First.argtypes = kernel.Process32Next.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    # TH32CS_SNAPPROCESS: a snapshot of every process.
    snapshot = kernel.CreateToolhelp32Snapshot(0x00000002, 0)
    parents: dict[int, int] = {}
    try:
        entry = Entry()
        entry.dwSize = ctypes.sizeof(Entry)
        found = kernel.Process32First(snapshot, ctypes.byref(entry))
        while found:
            parents[entry.th32ProcessID] = entry.th32ParentProcessID
            found = kernel.Process32Next(snapshot, ctypes.byref(entry))
    finally:
        kernel.CloseHandle(snapshot)
    return parents


def interpreter_of(pid: int) -> int:
    """The process that runs Python for the process pid started: a venv's python.exe on Windows starts the interpreter
    as a child of its own, so a kept worker started through it is that child; elsewhere, pid itself."""
    if sys.platform != "win32":
        return pid
    listed = subprocess.run(
        ["powershell", "-NoProfile", "-Command", f"Get-CimInstance Win32_Process -Filter 'ParentProcessId={pid}' | Select-Object ProcessId | ConvertTo-Json -Compress"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    found = json.loads(listed) if listed else []
    children = [entry["ProcessId"] for entry in (found if isinstance(found, list) else [found])]
    return children[0] if children else pid
