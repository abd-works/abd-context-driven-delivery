"""How the system ranks a running process beside the other programs, for the processor, the disk and memory."""
from __future__ import annotations

import ctypes
import sys
from typing import NamedTuple

if sys.platform == "win32":
    from ctypes import wintypes

# The right Windows asks for to read another process's priorities.
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
# What NtQueryInformationProcess calls a process's disk priority and its memory priority.
_DISK_PRIORITY, _MEMORY_PRIORITY = 33, 39
# Windows' processor classes below normal: idle and below normal.
_CLASSES_BELOW_NORMAL = (0x40, 0x4000)
_NORMAL_CLASS = 0x20
_NORMAL_DISK, _NORMAL_MEMORY = 2, 5


class ProcessPriority(NamedTuple):
    """A process's processor class, disk priority and memory priority, as Windows numbers them. What a scheduled task
    starts gets all three below normal unless the task asks otherwise, and then waits behind every other program."""

    processor: int
    disk: int
    memory: int

    @classmethod
    def normal(cls) -> ProcessPriority:
        """The priority of a program a person starts."""
        return cls(_NORMAL_CLASS, _NORMAL_DISK, _NORMAL_MEMORY)

    @classmethod
    def of(cls, pid: int) -> ProcessPriority | None:
        """The priority of the process of that id; none once it has ended, or on a system other than Windows."""
        if sys.platform != "win32":
            return None
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = wintypes.HANDLE
        opened = kernel.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not opened:
            return None
        handle = wintypes.HANDLE(opened)
        try:
            held = [cls._told(handle, kind) for kind in (_DISK_PRIORITY, _MEMORY_PRIORITY)]
            processor = kernel.GetPriorityClass(handle)
        finally:
            kernel.CloseHandle(handle)
        return None if not processor or None in held else cls(processor, *held)

    @staticmethod
    def _told(handle: wintypes.HANDLE, kind: int) -> int | None:
        told = ctypes.c_ulong()
        refused = ctypes.WinDLL("ntdll").NtQueryInformationProcess(handle, kind, ctypes.byref(told), ctypes.sizeof(told), None)
        return None if refused else told.value

    @property
    def below_normal(self) -> list[str]:
        """What it waits behind other programs for, of the processor, the disk and memory; none at normal priority."""
        waits = {"the processor": self.processor in _CLASSES_BELOW_NORMAL, "the disk": self.disk < _NORMAL_DISK, "memory": self.memory < _NORMAL_MEMORY}
        return [what for what, is_below in waits.items() if is_below]
