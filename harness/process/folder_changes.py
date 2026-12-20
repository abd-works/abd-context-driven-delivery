"""FolderChanges. The files written, added, removed or renamed under one folder since they were last taken, as Windows
tells them to a read of the folder's changes kept under way (``ReadDirectoryChangesW``).

A graph made current on every call looked at every file it had read to find the few that changed: 10,723 files, 0.3 to
0.6 s of every view's call on this repository, with nothing changed (card bdf717056bba). Windows keeps the changes of a
folder being watched for the one who watches it, as each file is written, so the call that asks next takes them from
its own thread, at once, and no thread waits on the folder.

Elsewhere than on Windows, and when Windows lost changes because more came than it keeps, ``taken`` cannot say what
changed; the caller then looks at every file, as before."""

from __future__ import annotations

import ctypes
import sys
import threading
import weakref
from pathlib import Path

# Bytes Windows keeps changes in between two takes; past it, it says it lost some (``taken`` answers None).
_KEPT_BYTES = 1 << 16
_LIST_FOLDER = 0x1
_SHARED = 0x1 | 0x2 | 0x4
_EXISTING = 3
_FOLDERS_TOO = 0x02000000
_OVERLAPPED = 0x40000000
# A file's name, a folder's name, a file's size and the time a file was last written.
_CHANGES = 0x1 | 0x2 | 0x8 | 0x10
_STILL_UNDER_WAY = 996
_NOT_OPENED = ctypes.c_void_p(-1).value


class _Overlapped(ctypes.Structure):
    _fields_ = [("internal", ctypes.c_void_p), ("internal_high", ctypes.c_void_p), ("offset", ctypes.c_uint32), ("offset_high", ctypes.c_uint32), ("event", ctypes.c_void_p)]


class _Kernel:
    """The calls of Windows this module makes; none of them waits."""

    def __init__(self) -> None:
        from ctypes import wintypes

        dll = ctypes.WinDLL("kernel32", use_last_error=True)
        self.open = dll.CreateFileW
        self.open.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        self.open.restype = wintypes.HANDLE
        self.read_changes = dll.ReadDirectoryChangesW
        self.read_changes.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p, ctypes.c_void_p]
        self.result = dll.GetOverlappedResult
        self.result.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD), wintypes.BOOL]
        self.cancel = dll.CancelIoEx
        self.cancel.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
        self.close = dll.CloseHandle
        self.close.argtypes = [wintypes.HANDLE]


_KERNEL = _Kernel() if sys.platform == "win32" else None


class _Read:
    """The read of a folder's changes kept under way: the folder's handle, the bytes Windows writes the changes into and
    the record of the read, which must outlive any read Windows has not ended, so they are let go of only once the read
    is cancelled and ended (``closed``), never when the object holding them is."""

    def __init__(self, handle: int) -> None:
        self.handle: int | None = handle
        self.kept = ctypes.create_string_buffer(_KEPT_BYTES)
        self.under_way = _Overlapped()
        self.is_under_way = False

    def begun(self) -> bool:
        """Begin the read Windows keeps the next changes for; whether it began."""
        self.under_way = _Overlapped()
        self.is_under_way = bool(_KERNEL.read_changes(self.handle, self.kept, len(self.kept), True, _CHANGES, None, ctypes.byref(self.under_way), None))
        return self.is_under_way

    def ended(self) -> int | None:
        """How many bytes of changes the read under way wrote, once it has ended, 0 when Windows lost changes; none while
        it is under way, or when no read is."""
        if not self.is_under_way:
            return None
        count = ctypes.c_ulong()
        if not _KERNEL.result(self.handle, ctypes.byref(self.under_way), ctypes.byref(count), False):
            if ctypes.get_last_error() == _STILL_UNDER_WAY:
                return None
            self.is_under_way = False
            return 0
        self.is_under_way = False
        return count.value

    def closed(self) -> None:
        """Cancel the read under way, wait for Windows to end it, and close the folder's handle."""
        handle, self.handle = self.handle, None
        if handle is None:
            return
        if self.is_under_way:
            _KERNEL.cancel(handle, None)
            _KERNEL.result(handle, ctypes.byref(self.under_way), ctypes.byref(ctypes.c_ulong()), True)
            self.is_under_way = False
        _KERNEL.close(handle)


class FolderChanges:
    """The changes under one folder, every level down, since ``taken`` was last asked: each file or folder written,
    added, removed or renamed, by its path from the folder with forward slashes, a rename by both its names. Made by
    ``of``, which answers none where Windows cannot watch the folder. The folder is watched until ``close``, or until
    nothing holds this any more."""

    def __init__(self, folder: Path, handle: int) -> None:
        self.folder = folder
        self._read = _Read(handle)
        # Whether Windows lost changes, or a read of them failed, since the last take.
        self._lost = not self._read.begun()
        # One caller takes the changes at a time, since each take starts the next read.
        self._taking = threading.Lock()
        self._closing = weakref.finalize(self, self._read.closed)

    @classmethod
    def of(cls, folder: Path) -> FolderChanges | None:
        """The changes under folder from now on; none elsewhere than on Windows, or for a folder Windows cannot watch."""
        if _KERNEL is None:
            return None
        handle = _KERNEL.open(str(folder), _LIST_FOLDER, _SHARED, None, _EXISTING, _FOLDERS_TOO | _OVERLAPPED, None)
        if handle in (None, _NOT_OPENED):
            return None
        return cls(folder, handle)

    def taken(self) -> list[str] | None:
        """The paths changed since the last take, each once, in the order first told; none when Windows lost some, so
        what changed cannot be said."""
        with self._taking:
            read = self._read
            if read.handle is None:
                return None
            names: dict[str, None] = {}
            while (count := read.ended()) is not None:
                if count == 0:
                    self._lost = True
                else:
                    self._took_into(names, count)
                if not read.begun():
                    self._lost = True
                    break
            if not read.is_under_way and not read.begun():
                self._lost = True
            lost, self._lost = self._lost, False
            return None if lost else list(names)

    def close(self) -> None:
        """Stop watching the folder."""
        with self._taking:
            self._closing()

    def _took_into(self, names: dict[str, None], count: int) -> None:
        """Put into names the paths of the count bytes of changes the read wrote."""
        start, base = 0, ctypes.addressof(self._read.kept)
        while start < count:
            following, _action, length = (ctypes.c_uint32 * 3).from_address(base + start)
            names[ctypes.wstring_at(base + start + 12, length // 2).replace("\\", "/")] = None
            if not following:
                return
            start += following
