"""The memory a running process keeps for itself, as its system counts it."""
from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path

if sys.platform == "win32":
    from ctypes import wintypes

_MB = 2**20
# The right Windows asks for to read another process's counters.
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def private_megabytes(process: int) -> float | None:
    """The MB the process of that id has taken for itself alone, whether in memory now or written to the page file: what
    grows as it keeps more, however much of it the system has moved out of memory. None once it has ended, or where the
    system does not say, such as macOS."""
    if sys.platform == "win32":
        return _windows_private_megabytes(process)
    try:
        lines = Path(f"/proc/{process}/status").read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    kept = [int(line.split()[1]) for line in lines if line.startswith(("RssAnon:", "VmSwap:"))]
    return sum(kept) * 1024 / _MB if kept else None


def _windows_private_megabytes(process: int) -> float | None:
    class Counters(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
            *((name, ctypes.c_size_t) for name in (
                "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage", "PrivateUsage")),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.restype = wintypes.HANDLE
    handle = kernel.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, process)
    if not handle:
        return None
    counters = Counters()
    counters.cb = ctypes.sizeof(Counters)
    try:
        answered = ctypes.WinDLL("psapi").GetProcessMemoryInfo(wintypes.HANDLE(handle), ctypes.byref(counters), counters.cb)
    finally:
        kernel.CloseHandle(wintypes.HANDLE(handle))
    return counters.PrivateUsage / _MB if answered else None


def own_private_megabytes() -> float | None:
    """The MB this process has taken for itself alone."""
    return private_megabytes(os.getpid())
