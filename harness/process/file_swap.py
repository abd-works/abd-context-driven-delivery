"""Putting a whole file in another's place at once, as a writer does that must never leave a reader half a file."""
from __future__ import annotations

import contextlib
import errno
import ctypes
import functools
import os
import re
import stat
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO, TextIO

from harness.process.process import RunningProcess
from harness.process.whole_path import whole_path

# How long a swap keeps trying while Windows refuses it, and how long apart its tries are.
SWAP_SECONDS = 5.0
SWAP_RETRY_SECONDS = 0.05
# What ends the name of the text a write stages beside the file before renaming it over the file.
STAGED_SUFFIX = ".tmp"
# How far back a file system, such as FAT, may round the time a file was written.
_WRITTEN_TIME_SECONDS = 2


# Windows: what a reader lets others do with the file it has open (read, write and delete), and how a rename takes the
# place of a file others have open that way (FileRenameInfoEx, replacing it with POSIX semantics).
_SHARE_READ_WRITE_DELETE = 0x7
_GENERIC_READ = 0x80000000
_DELETE_ACCESS = 0x00010000
_OPEN_EXISTING = 3
_NORMAL_ATTRIBUTES = 0x80
_FILE_RENAME_INFO_EX = 22
_REPLACE_WITH_POSIX_SEMANTICS = 0x1 | 0x2
_INVALID_HANDLE = ctypes.c_void_p(-1).value


class FileSwap:
    """The swap of a file written beside target into target's place: a reader at that moment reads the file before or
    the file after, never part of one. Windows refuses the rename while another process has target open, as a reader or
    a watcher does for a moment, so a refusal is tried again until seconds pass, then raised. A reader that opens target
    through ``opened_to_read`` or ``read_bytes`` lets the swap happen while it reads, and goes on reading the file it
    opened: a file many calls read at once, such as a chat's prompt queue, would otherwise refuse every swap while one
    of them has it open (card 56f470430db5)."""

    def __init__(self, target: Path, seconds: float = SWAP_SECONDS, retry_seconds: float = SWAP_RETRY_SECONDS) -> None:
        self._target = target
        self._seconds = seconds
        self._retry_seconds = retry_seconds

    def write_text(self, text: str, newline: str | None = None) -> None:
        """Write text, in UTF-8, as the whole target, making its folder when there is none: staged beside it, named for
        this process and thread so two writers never share one, then swapped in. Opening target itself to write it
        fails on Windows while another process maps it into memory, as ``git diff`` does each tracked file it reads,
        with ``OSError [Errno 22] Invalid argument``; the swap is refused then instead, and tried again until it is
        let go. newline, as ``open`` takes it, writes line endings as they are with ``""``."""
        self._staged_and_swapped(lambda staged: open(staged, "w", encoding="utf-8", newline=newline), lambda file: file.write(text))

    def write_bytes(self, data: bytes) -> None:
        """Write data as the whole target, as ``write_text`` writes text: staged beside it, then swapped in."""
        self._staged_and_swapped(lambda staged: open(staged, "wb"), lambda file: file.write(data))

    def write_through(self, write: Callable[[TextIO], object], buffering: int = -1) -> None:
        """Have write write the whole target's text, in UTF-8 with line endings as they are, a piece at a time, as a
        document of hundreds of megabytes is written without ever being held as one text: staged beside it, then swapped
        in, as ``write_text`` writes. buffering, as ``open`` takes it, is how much is gathered before it goes to disk."""
        self._staged_and_swapped(lambda staged: open(staged, "w", encoding="utf-8", newline="", buffering=buffering), write)

    def opened_to_read(self) -> BinaryIO:
        """target opened to read its bytes, letting a swap take its place meanwhile: on Windows it shares reading,
        writing and deleting with everyone, which a swap needs from every reader; elsewhere a rename never waits."""
        if sys.platform != "win32":
            return open(self._target, "rb")
        import msvcrt

        return os.fdopen(msvcrt.open_osfhandle(self._read_handle(), os.O_RDONLY | os.O_BINARY), "rb")

    def _read_handle(self) -> int:
        """A Windows handle reading target. Windows answers an open made the moment a swap puts a new file in target's
        place as if target were not there, though it never stops being there (card 54c25a8ad980), so that answer is
        tried again until seconds pass while target is still there; a target truly taken away is refused at once."""
        deadline = time.monotonic() + self._seconds
        while True:
            try:
                return _windows_handle(self._target, _GENERIC_READ)
            except FileNotFoundError:
                if time.monotonic() >= deadline or not self._target.exists():
                    raise
                time.sleep(self._retry_seconds)

    @property
    def version(self) -> tuple[int, int, int] | None:
        """target's identity, last-written time and size; none while it is not there. Every swap puts a new file in
        target's place, with an identity of its own, so the version changes with each swap however soon it follows
        the last, where the time alone may stay the same for writes a few milliseconds apart."""
        try:
            status = self._target.stat()
        except FileNotFoundError:
            return None
        return status.st_ino, status.st_mtime_ns, status.st_size

    def read_bytes(self) -> bytes:
        """target's bytes, read as ``opened_to_read`` reads them."""
        with self.opened_to_read() as file:
            return file.read()

    def _staged_and_swapped(self, opened, written: Callable) -> None:
        """Make target's folder, have written write into a file staged beside target, named for this process and thread
        so two writers never share one, as opened opens it, and swap it in; a refused swap, or a write that fails, takes
        the staged file away."""
        self._target.parent.mkdir(parents=True, exist_ok=True)
        staged = self._target.with_name(f"{self._target.name}.{os.getpid()}.{threading.get_ident()}{STAGED_SUFFIX}")
        try:
            with opened(staged) as file:
                written(file)
            self.swap_in(staged)
        except BaseException:
            staged.unlink(missing_ok=True)
            raise
        self.clear_left_behind()

    def clear_left_behind(self) -> None:
        """Take away the text staged beside target by processes no longer running, such as a cdd server stopped from
        outside while it swapped target in: nothing will ever swap it in or take it away. Staged text of a running
        process stays, since it may be swapping it in now, but for one staged before that process started, whose id the
        system gave it since. One the system refuses to take away stays too: target holds what it should without it."""
        if not self._target.parent.is_dir():
            return
        named = re.compile(re.escape(self._target.name) + r"\.(\d+)\.\d+" + re.escape(STAGED_SUFFIX))
        with os.scandir(self._target.parent) as entries:
            left = [(Path(entry.path), RunningProcess(int(found.group(1)))) for entry in entries if (found := named.fullmatch(entry.name))]
        for staged, process in left:
            with contextlib.suppress(OSError):
                if not process.alive or self._is_staged_before(staged, process):
                    staged.unlink(missing_ok=True)

    def _is_staged_before(self, staged: Path, process: RunningProcess) -> bool:
        """Whether staged was last written before process started, so another process, gone since, wrote it. Not known of a
        process whose start the system does not tell."""
        started = process.started_at
        return started is not None and staged.stat().st_mtime + _WRITTEN_TIME_SECONDS < started.timestamp()

    def swap_in(self, staged: Path) -> None:
        """Rename staged over the target. A target marked read-only refuses every try, so its refusal is raised at
        once: waiting out the seconds only keeps the caller, such as a Story UI edit, from showing the failed save. The
        refusal names the target, the file the caller asked to write, since nobody finds the staged one once it is
        taken away. Unix renames over a read-only file, since the folder's permission decides a rename, so the mark is
        read before the first try and refused the same on every system."""
        if self._is_read_only():
            raise PermissionError(errno.EACCES, "the file is marked read-only", str(self._target))
        deadline = time.monotonic() + self._seconds
        while True:
            try:
                _replace(staged, self._target)
                return
            except PermissionError as refused:
                if time.monotonic() >= deadline or self._is_read_only():
                    refused.filename, refused.filename2 = str(self._target), None
                    raise
                time.sleep(self._retry_seconds)

    def _is_read_only(self) -> bool:
        """Whether the target is marked read-only, which no reader letting go of it changes."""
        return self._target.exists() and not self._target.stat().st_mode & stat.S_IWRITE


def take_away(file: Path, seconds: float = SWAP_SECONDS, retry_seconds: float = SWAP_RETRY_SECONDS) -> None:
    """Delete file, nothing when it is not there, and answer once its name is gone from its folder. Windows refuses the
    delete while a program that shares no deleting has file open, as a virus scanner does for a moment after a write,
    and keeps the name there, though nobody can open it, until every program lets go of a file deleted under it; so both
    are waited out until seconds pass, then raised. An aggregate's rename was refused, or told as a failed write of a
    file it had itself moved, one time in six while several ran at once (card d8a4494eed73)."""
    deadline = time.monotonic() + seconds
    while True:
        try:
            file.unlink(missing_ok=True)
            file.lstat()
        except FileNotFoundError:
            return
        except PermissionError:
            if time.monotonic() >= deadline or (os.path.exists(file) and not os.access(file, os.W_OK)):
                raise
        else:
            if time.monotonic() >= deadline:
                raise PermissionError(f"{file} was deleted and its name is still held by another program")
        time.sleep(retry_seconds)


def _replace(staged: Path, target: Path) -> None:
    """Rename staged over target. On Windows the rename replaces target with POSIX semantics, so a reader that shares
    deleting, as ``FileSwap.opened_to_read`` does, keeps the file it opened and does not refuse the rename, where
    ``os.replace`` is refused while any reader has target open. A file system that has no such rename, such as FAT,
    answers that the request is not valid, and is renamed with ``os.replace``."""
    if sys.platform != "win32":
        os.replace(staged, target)
        return
    try:
        _posix_rename_on_windows(staged, target)
    except OSError as refused:
        if getattr(refused, "winerror", None) not in _NO_POSIX_RENAME:
            raise
        os.replace(staged, target)


# What Windows answers for a rename with POSIX semantics on a file system or Windows that has none.
_NO_POSIX_RENAME = (1, 50, 87)


def _posix_rename_on_windows(staged: Path, target: Path) -> None:
    from ctypes import wintypes

    destination = str(whole_path(target))

    class RenameInfo(ctypes.Structure):
        _fields_ = [("Flags", wintypes.DWORD), ("RootDirectory", wintypes.HANDLE), ("FileNameLength", wintypes.DWORD),
            ("FileName", ctypes.c_wchar * (len(destination) + 1))]

    info = RenameInfo(_REPLACE_WITH_POSIX_SEMANTICS, None, len(destination) * ctypes.sizeof(ctypes.c_wchar), destination)
    kernel = _kernel()
    handle = _windows_handle(staged, _DELETE_ACCESS)
    try:
        if not kernel.SetFileInformationByHandle(handle, _FILE_RENAME_INFO_EX, ctypes.byref(info), ctypes.sizeof(info)):
            _raise_last_error(staged, target)
    finally:
        kernel.CloseHandle(handle)


def _windows_handle(path: Path, access: int) -> int:
    """A Windows handle on the file at path with access, sharing reading, writing and deleting with everyone."""
    handle = _kernel().CreateFileW(str(whole_path(path)), access, _SHARE_READ_WRITE_DELETE, None, _OPEN_EXISTING, _NORMAL_ATTRIBUTES, None)
    if handle is None or handle == _INVALID_HANDLE:
        _raise_last_error(path)
    return handle


def _raise_last_error(path: Path, other: Path | None = None) -> None:
    code = ctypes.get_last_error()
    raise OSError(None, ctypes.FormatError(code).strip(), str(path), code, str(other) if other is not None else None)


@functools.cache
def _kernel():
    """kernel32, its calls given the types they take and answer, made once for the process."""
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    kernel.SetFileInformationByHandle.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel.SetFileInformationByHandle.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    return kernel
