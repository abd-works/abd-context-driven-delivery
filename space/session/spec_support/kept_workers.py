"""The kept graph workers a spec's own process started, counted from the processes the system lists, so a spec counts only
what its run started and never another chat's or the cdd server's workers."""

from __future__ import annotations

import json
import os
import subprocess
import sys

from harness.agent_tools.worker_process import KEPT_WORKER_FLAG

# The module a kept graph worker runs (``harness.graph.graph_worker``), as its command line names it.
GRAPH_WORKER_MODULE = "harness.graph.graph_worker"


class KeptWorkers:
    """The kept graph workers that one process started and that still run."""

    def __init__(self, parent: int | None = None) -> None:
        self._parent = os.getpid() if parent is None else parent

    def running(self) -> int:
        """How many of the process's own children run ``harness.graph.graph_worker --kept``. A venv's python.exe on
        Windows starts the interpreter as a child of its own, which a stop ends with it, so only the process's own
        children are counted, one for each worker."""
        return sum(1 for command in self._child_commands() if GRAPH_WORKER_MODULE in command and KEPT_WORKER_FLAG in command)

    def _child_commands(self) -> list[str]:
        if sys.platform == "win32":
            listed = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 f"Get-CimInstance Win32_Process -Filter 'ParentProcessId={self._parent}' | Select-Object CommandLine | ConvertTo-Json -Compress"],
                capture_output=True, text=True, check=True,
            ).stdout.strip()
            found = json.loads(listed) if listed else []
            return [entry.get("CommandLine") or "" for entry in (found if isinstance(found, list) else [found])]
        listed = subprocess.run(["ps", "-o", "ppid=,args=", "-e"], capture_output=True, text=True, check=True).stdout
        parts = [line.split(None, 1) for line in listed.splitlines()]
        return [part[1] for part in parts if len(part) == 2 and part[0] == str(self._parent)]
