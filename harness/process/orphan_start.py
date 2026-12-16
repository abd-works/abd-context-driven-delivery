"""An orphan start: a server started by a short-lived Python that exits at once, so the process that asked for it is not
its parent. Windows ends a process's whole tree by following each process's parent (``taskkill /T``), as a lane's cdd
server is ended when it is replaced, so a server the cdd server started as its own child went with it."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Callable

from harness.process.process import PythonInterpreter, RunningProcess

# The script the short-lived Python runs: it starts the command, prints the started process's id and exits.
ORPHAN_STARTER = Path(__file__).resolve().parent / "orphan_starter.py"
# How long the short-lived Python may take to start the command and exit; it takes a fraction of a second.
STARTER_SECONDS = 30


class OrphanNotStarted(OSError):
    """The short-lived Python could not start the command: the command and what the starter said."""

    def __init__(self, command: list[str], reason: str) -> None:
        super().__init__(f"{subprocess.list2cmdline(command)} could not be started as an orphan process: {reason}")
        self.command = command


class OrphanStart:
    """How a server is started as an orphan process, one whose parent has ended: a short-lived Python starts it and exits at once, so the process that asked for it is not its parent, and ending that process's whole tree, as a lane's cdd server is ended when it is replaced, leaves the server running."""

    def __init__(self, python: str | None = None, run: Callable[..., subprocess.CompletedProcess] = subprocess.run) -> None:
        self.python = python or PythonInterpreter(getattr(sys, "_base_executable", sys.executable)).windowless
        self.run = run

    def start(self, command: list[str], folder: Path) -> RunningProcess:
        """Start command in folder, with no console window and its output dropped, and answer the process started;
        raises *OrphanNotStarted* saying what the starter said."""
        try:
            finished = self.run([self.python, "-I", str(ORPHAN_STARTER), str(folder), *command], capture_output=True, text=True,
                                timeout=STARTER_SECONDS, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.TimeoutExpired) as failed:
            raise OrphanNotStarted(command, str(failed)) from failed
        started = finished.stdout.strip()
        if finished.returncode != 0 or not started.isdigit():
            said = (finished.stderr or finished.stdout).strip().splitlines()
            raise OrphanNotStarted(command, said[-1] if said else f"the starter exited with {finished.returncode}")
        return RunningProcess(int(started))
