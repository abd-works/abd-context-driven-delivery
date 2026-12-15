"""The CDD launcher: what the per-user scheduled task runs, outside every Windows job, so a process it starts outlives the
chat that asked for it. Task Scheduler starts it, never a chat, so no chat's job holds it or what it starts.

Each request is a JSON file in the folder's ``requests`` folder: the command, the folder it runs in, its environment,
and the log its output and errors are appended to. The launcher claims a request by renaming it, starts the command
with no console window, and writes the answer, the started process's id or what went wrong, to the ``answers`` folder
under the request's name. It serves every request it finds, then exits once none has come for ``LINGER_SECONDS``; the
processes it started go on running. Each run of the task starts a new launcher, so a request is never left waiting on
one that is already exiting.

The installer copies this file into the launcher's folder, and the task runs that copy with the base Python, so it runs
with no package on its path and imports only the standard library.

Usage: ``pythonw launcher.py FOLDER``
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

# The command opens no console window and gets a process group of its own, as every background start gives it.
_WINDOWLESS = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
# How long the launcher waits for another request before it exits, and how often it looks.
LINGER_SECONDS = 2.0
# How long one launcher serves at most, however many requests come, so none is ever left running; the next run of the
# task serves what comes after.
LIFETIME_SECONDS = 60.0
_LOOK_SECONDS = 0.05
REQUEST_SUFFIX = ".json"
_CLAIMED_SUFFIX = ".claimed"
# How Windows is asked for a file that only appends: access to append and nothing else, shared with every other reader
# and writer, opened when it is there and made when it is not.
_FILE_APPEND_DATA = 0x0004
_SYNCHRONIZE = 0x00100000
_FILE_SHARE_READ_AND_WRITE = 0x0001 | 0x0002
_OPEN_ALWAYS = 4
_FILE_ATTRIBUTE_NORMAL = 0x80
_INVALID_HANDLE_VALUE = 2 ** (8 * 8) - 1


class AppendOnlyLog:
    """A log file that several processes write at once, such as a lane's server.log, which every server, its front door
    and the code starting them write to, opened for a started process's output so that each of its writes lands at the
    file's end. A file opened in Python with "a" gives the process it starts a handle that writes where that handle last
    stood, so its output, a traceback say, wrote over the lines other processes had appended since, and a server's stop
    line was lost (card d5ca25161b35). On Windows the file is opened with access to append only, which the system keeps at
    the end for every write; elsewhere with O_APPEND, which does the same."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    @contextmanager
    def opened(self) -> Iterator[int]:
        """A file descriptor on the log that only appends, to hand to a started process as its output, closed after."""
        descriptor = self._descriptor()
        try:
            yield descriptor
        finally:
            os.close(descriptor)

    def _descriptor(self) -> int:
        if sys.platform != "win32":
            return os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        import ctypes
        import msvcrt

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateFileW.restype = ctypes.c_void_p
        kernel32.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
        handle = kernel32.CreateFileW(str(self.path), _FILE_APPEND_DATA | _SYNCHRONIZE, _FILE_SHARE_READ_AND_WRITE, None, _OPEN_ALWAYS,
                                      _FILE_ATTRIBUTE_NORMAL, None)
        if handle is None or handle == _INVALID_HANDLE_VALUE:
            raise ctypes.WinError(ctypes.get_last_error())
        return msvcrt.open_osfhandle(handle, os.O_APPEND)


class Launcher:
    """The launcher serving one folder's requests."""

    def __init__(self, folder: Path) -> None:
        self.requests = folder / "requests"
        self.answers = folder / "answers"

    def serve(self) -> None:
        """Serve every request until none has come for LINGER_SECONDS, and for LIFETIME_SECONDS at most."""
        self.answers.mkdir(parents=True, exist_ok=True)
        idle_since = started = time.monotonic()
        while time.monotonic() - idle_since < LINGER_SECONDS and time.monotonic() - started < LIFETIME_SECONDS:
            if self._serve_waiting():
                idle_since = time.monotonic()
            time.sleep(_LOOK_SECONDS)

    def _serve_waiting(self) -> bool:
        served = False
        for request in sorted(self.requests.glob(f"*{REQUEST_SUFFIX}")):
            claimed = request.with_suffix(_CLAIMED_SUFFIX)
            try:
                request.replace(claimed)
            except OSError:
                continue
            self._answer(request.stem, self._start(claimed))
            served = True
        return served

    def _start(self, claimed: Path) -> dict:
        try:
            asked = json.loads(claimed.read_text(encoding="utf-8"))
            claimed.unlink()
            with AppendOnlyLog(Path(asked["log"])).opened() as log:
                process = subprocess.Popen(asked["command"], cwd=asked["cwd"], env=asked["env"], stdin=subprocess.DEVNULL,
                                           stdout=log, stderr=subprocess.STDOUT, creationflags=_WINDOWLESS, close_fds=True)
        except (OSError, ValueError, KeyError) as failed:
            return {"error": f"{type(failed).__name__}: {failed}"}
        return {"pid": process.pid}

    def _answer(self, name: str, answer: dict) -> None:
        written = self.answers / f"{name}.writing"
        written.write_text(json.dumps(answer), encoding="utf-8")
        written.replace(self.answers / f"{name}{REQUEST_SUFFIX}")


if __name__ == "__main__":
    Launcher(Path(sys.argv[1])).serve()
