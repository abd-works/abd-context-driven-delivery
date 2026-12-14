"""WorkerProcess: a Python module run in a process of its own for work that would hold the interpreter for minutes.

Every chat shares the cdd server's one interpreter, so work a chat's call starts that is minutes of CPU-bound Python,
such as a graph build or the routing of a large class diagram's arrows, runs in a worker process
(``call.request.answers_a_chat``). The worker reports its progress one line at a time on its stdout, which goes on to
``report_progress`` for the call that started it. The thread that started it only waits while it runs
(``THREAD_WAITS``), so the server watch does not count that time as holding the interpreter."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import weakref
from typing import IO

from harness.agent_tools.progress import report_progress
from harness.agent_tools.thread_waits import THREAD_WAITS

# Windows' CREATE_NO_WINDOW: the worker opens no console window beside a windowless server.
_CREATE_NO_WINDOW = 0x08000000


class WorkerStopped(RuntimeError):
    """A worker process was stopped with the server while it carried out an order: the order neither failed nor
    finished, and the process that asked for it took nothing from it."""

    def __init__(self, module: str) -> None:
        super().__init__(f"the worker process running {module} was stopped with the cdd server before it answered")
        self.module = module


class WorkerProcesses:
    """Every worker process this process started that still runs, so the cdd server can stop them all before its own
    process is stopped: a restart that cut off the call running one would otherwise leave its build running for minutes
    with nobody to hear it, and a kept worker would outlive the server it served (issue 119). The process keeps one
    (``WORKER_PROCESSES``)."""

    def __init__(self) -> None:
        self._running: set[subprocess.Popen] = set()
        # The processes ``stop_every`` stopped, so a build that waited on one is told the stop ended it (*WorkerStopped*).
        self._stopped: weakref.WeakSet[subprocess.Popen] = weakref.WeakSet()
        self._lock = threading.Lock()

    def started(self, process: subprocess.Popen) -> subprocess.Popen:
        """Keep process until it is stopped or ends; answers it."""
        with self._lock:
            self._running.add(process)
        return process

    def ended(self, process: subprocess.Popen) -> None:
        with self._lock:
            self._running.discard(process)

    @property
    def now(self) -> list[int]:
        """The process id of each worker process still running."""
        with self._lock:
            return [process.pid for process in self._running]

    def stop_every(self) -> None:
        """Stop every worker process still running."""
        with self._lock:
            running, self._running = self._running, set()
            self._stopped.update(running)
        for process in running:
            process.terminate()

    def stopped(self, process: subprocess.Popen) -> bool:
        """Whether process ended because ``stop_every`` stopped it."""
        with self._lock:
            return process in self._stopped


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


# The line a kept worker prints when it has carried out an order, followed by the order's exit code.
KEPT_WORKER_DONE = "\x1edone "
# The argument a kept worker is started with, so its module reads one order a line from its stdin until it closes.
KEPT_WORKER_FLAG = "--kept"


class KeptWorkerProcess:
    """A worker process that stays alive between orders, so what it built for one order is still in memory for the next:
    a graph's refresh then builds on the graph the worker holds instead of reading the whole graph from a file and
    writing it back (#129). Each order is one line of JSON arguments on its stdin; the worker prints its progress, one
    report a line, then ``KEPT_WORKER_DONE`` and the order's exit code. A worker that dies is started again for the next
    order, as a process of a new generation, which holds nothing an earlier one built."""

    def __init__(self, module: str) -> None:
        self.module = module
        self.generation = 0
        self._process: subprocess.Popen | None = None

    @property
    def is_alive(self) -> bool:
        """Whether the process of the current generation still runs."""
        return self._process is not None and self._process.poll() is None

    def run(self, arguments: list[str]) -> int:
        """Have the worker carry out the order arguments name, passing each line it prints on to report_progress;
        answers the order's exit code, and a failure when the worker died while carrying it out; raises
        *WorkerStopped* when the server's stop ended it (``WorkerProcesses.stop_every``)."""
        process = self._running()
        assert process.stdin is not None and process.stdout is not None
        process.stdin.write(json.dumps(arguments) + "\n")
        process.stdin.flush()
        with THREAD_WAITS.waiting():
            for line in iter(process.stdout.readline, ""):
                message = line.rstrip("\n")
                if message.startswith(KEPT_WORKER_DONE):
                    return int(message[len(KEPT_WORKER_DONE):])
                if message:
                    report_progress(message)
        self._process = None
        WORKER_PROCESSES.ended(process)
        exit_code = process.wait() or 1
        if WORKER_PROCESSES.stopped(process):
            raise WorkerStopped(self.module)
        return exit_code

    def stop(self) -> None:
        """End the worker of the current generation, if one runs."""
        if self._process is not None:
            self._process.terminate()
            WORKER_PROCESSES.ended(self._process)
            self._process = None

    def _running(self) -> subprocess.Popen:
        if not self.is_alive:
            self.generation += 1
            self._process = WORKER_PROCESSES.started(subprocess.Popen(
                [sys.executable, "-m", self.module, KEPT_WORKER_FLAG],
                cwd=os.getcwd(),
                env={**os.environ, "PYTHONPATH": os.pathsep.join(path for path in sys.path if path), "PYTHONIOENCODING": "utf-8"},
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                encoding="utf-8",
                errors="replace",
                creationflags=_CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            ))
        return self._process
