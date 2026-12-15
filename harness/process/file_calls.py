"""A file's size and time, its bytes, and its whole path, asked of Windows while this thread keeps the interpreter.

Python hands the interpreter to another thread at every call that reaches the disk, and a thread that comes back from one
waits for it again, a millisecond or more each time beside a long call (``interpreter_turns``). The first check after a
start of the cdd server reads 3,700 files to see which changed: 0.9 s with the process to itself, 40 s beside one other
call, and a validate of one file took 286 s (card 5596f56e27ef). Each call here is made without handing the interpreter
on, which holds the other threads for about the twentieth of a millisecond it takes.

Each answers None where it cannot say: elsewhere than on Windows, for a file that is not there, a link, one another
program keeps to itself, or one too big to hold the others for. The caller then asks the plain way, which says why."""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes
from pathlib import Path
from typing import Any, NamedTuple

# A file of more bytes is read the plain way: reading it would hold every other thread for milliseconds.
MOST_BYTES = 1_000_000
_READ = 0x80000000
# Others may read, write, rename and delete the file while it is open here, as ``FileSwap.opened_to_read`` lets them.
_SHARED = 0x1 | 0x2 | 0x4
_EXISTING = 3
# Opens a folder as it does a file.
_FOLDERS_TOO = 0x02000000
_FOLDER, _LINK = 0x10, 0x400
_NOT_OPENED = ctypes.c_void_p(-1).value
# From 1601, which Windows counts a file's time from in steps of 100 nanoseconds, to 1970.
_STEPS_TO_1970 = 116_444_736_000_000_000
_LONGEST_PATH = 1_024
# The most bytes hashlib takes in without handing the interpreter on.
_HASHED_AT_ONCE = 2_047


class FileStated(NamedTuple):
    """What ``os.stat`` says of a file's size, and of its modification time in nanoseconds."""

    st_size: int
    st_mtime_ns: int


class _Attributes(ctypes.Structure):
    _fields_ = [("attributes", wintypes.DWORD), ("created", wintypes.FILETIME), ("accessed", wintypes.FILETIME), ("written", wintypes.FILETIME),
                ("size_high", wintypes.DWORD), ("size_low", wintypes.DWORD)]


class _Kernel:
    """The calls of Windows this module makes; ``ctypes.PyDLL`` keeps the interpreter through each."""

    def __init__(self) -> None:
        dll = ctypes.PyDLL("kernel32")
        self.attributes = dll.GetFileAttributesExW
        self.attributes.argtypes = [wintypes.LPCWSTR, ctypes.c_int, ctypes.c_void_p]
        self.open = dll.CreateFileW
        self.open.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        self.open.restype = wintypes.HANDLE
        self.read = dll.ReadFile
        self.read.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        self.final_path = dll.GetFinalPathNameByHandleW
        self.final_path.argtypes = [wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD]
        self.close = dll.CloseHandle
        self.close.argtypes = [wintypes.HANDLE]


_KERNEL = _Kernel() if sys.platform == "win32" else None


def stated(path: Path | str) -> FileStated | None:
    """The size and time of the file at path."""
    if _KERNEL is None:
        return None
    found = _Attributes()
    if not _KERNEL.attributes(str(path), 0, ctypes.byref(found)) or found.attributes & (_FOLDER | _LINK):
        return None
    steps = found.written.dwHighDateTime << 32 | found.written.dwLowDateTime
    return FileStated(found.size_high << 32 | found.size_low, (steps - _STEPS_TO_1970) * 100)


def bytes_read(path: Path | str) -> bytes | None:
    """The bytes the file at path holds."""
    said = stated(path)
    if said is None or said.st_size > MOST_BYTES:
        return None
    opened = _KERNEL.open(str(path), _READ, _SHARED, None, _EXISTING, 0, None)
    if opened == _NOT_OPENED:
        return None
    try:
        # One byte more than it held, which tells one that grew since.
        held, count = ctypes.create_string_buffer(said.st_size + 1), wintypes.DWORD()
        is_read = _KERNEL.read(opened, held, said.st_size + 1, ctypes.byref(count), None)
        return held.raw[: count.value] if is_read and count.value <= said.st_size else None
    finally:
        _KERNEL.close(opened)


def final_path(path: Path | str) -> str | None:
    """The path from the drive of the file or folder at path, its links followed, as Windows names it: in its
    extended-length form."""
    if _KERNEL is None:
        return None
    opened = _KERNEL.open(str(path), 0, _SHARED, None, _EXISTING, _FOLDERS_TOO, None)
    if opened == _NOT_OPENED:
        return None
    try:
        held = ctypes.create_unicode_buffer(_LONGEST_PATH)
        length = _KERNEL.final_path(opened, held, _LONGEST_PATH, 0)
        return held.value if 0 < length < _LONGEST_PATH else None
    finally:
        _KERNEL.close(opened)


def hashed_into(digest: Any, data: bytes) -> None:
    """Take data into digest, a hash of hashlib's, a part at a time: longer data has hashlib hand the interpreter on, which
    this thread then waits for again."""
    whole = memoryview(data)
    for start in range(0, len(data), _HASHED_AT_ONCE):
        digest.update(whole[start : start + _HASHED_AT_ONCE])
