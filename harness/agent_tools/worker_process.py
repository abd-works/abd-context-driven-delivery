"""WorkerProcess: a Python module run in a process of its own for work that would hold the interpreter for minutes.

Every chat shares the cdd server's one interpreter, so work a chat's call starts that is minutes of CPU-bound Python,
such as the routing of a large class diagram's arrows, runs in a worker process
(``call.request.answers_a_chat``). The worker reports its progress one line at a time on its stdout, which goes on to
``report_progress`` for the call that started it. The thread that started it only waits while it runs
(``THREAD_WAITS``), so the server watch does not count that time as holding the interpreter."""

from __future__ import annotations

import os
import subprocess
import sys
import threading
from typing import IO

from harness.agent_tools.progress import report_progress
from harness.agent_tools.thread_waits import THREAD_WAITS

# Windows' CREATE_NO_WINDOW: the worker opens no console window beside a windowless server.
_CREATE_NO_WINDOW = 0x08000000


class WorkerProcesses:
    """Every worker process this process started that still runs, so the cdd server can stop them all before its own
    process is stopped: a restart that cut off the call running one would otherwise leave its build running for minutes
    with nobody to hear it (issue 119). The process keeps one
    (``WORKER_PROCESSES``)."""

    def __init__(self) -> None:
        self._running: set[subprocess.Popen] = set()
        self._lock = threading.Lock()

    def started(self, process: subprocess.Popen) -> subprocess.Popen:
        """Keep process until it is stopped or ends; answers it."""
        with self._lock:
            self._running.add(process)
        return process

    def ended(self, process: subprocess.Popen) -> None:
        with self._lock:
            self._running.discard(process)

    def stop_every(self) -> None:
        """Stop every worker process still running."""
        with self._lock:
            running, self._running = self._running, set()
        for process in running:
            process.terminate()


WORKER_PROCESSES = WorkerProcesses()


class WorkerProcess:
    """The module a worker process runs (``python -m module``), started with this interpreter, this import path, and
    this folder, so it imports the same code the server runs."""

    def __init__(self, module: str) -> None:
        self.module = module

    def run(self, arguments: list[str], errors: IO[str]) -> int:
        """Run the module on arguments until it exits, passing each line it prints on to report_progress and writing
        its error output to errors; answers its exit code."""
        process = WORKER_PROCESSES.started(subprocess.Popen(
            [sys.executable, "-m", self.module, *arguments],
            cwd=os.getcwd(),
            env={**os.environ, "PYTHONPATH": os.pathsep.join(path for path in sys.path if path), "PYTHONIOENCODING": "utf-8"},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=errors,
            encoding="utf-8",
            errors="replace",
            creationflags=_CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        ))
        assert process.stdout is not None
        try:
            # The thread only waits on the worker, holding no interpreter, so the server watch does not count it.
            with THREAD_WAITS.waiting():
                for line in process.stdout:
                    message = line.rstrip("\n")
                    if message:
                        report_progress(message)
                return process.wait()
        finally:
            WORKER_PROCESSES.ended(process)
