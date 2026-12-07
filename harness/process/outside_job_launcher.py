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
import subprocess
import sys
import time
from pathlib import Path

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
            with open(asked["log"], "a", encoding="utf-8") as log:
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
