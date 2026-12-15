"""The code a lane's home names for its cdd server, held against the code the server behind the lane's front door runs."""
from __future__ import annotations

import os
import time
from datetime import datetime, timezone
from pathlib import Path

from harness.installation.json_file import JsonFile
from harness.mcp.cdd_home import CddHome
from harness.mcp.lane_front_door import FrontDoorStatus

# How long a runtime record just written is left to whoever wrote it: a pin or an install restarts the server itself once
# the record is written and the mods are published, and a start that restarted it in that moment would do so twice.
_WRITER_RESTARTS_SECONDS = 30.0


class NamedCode:
    """The code a lane's home names (``runtime.json``), and whether the server behind the lane's front door runs it. A
    restart that never came, or did not finish, leaves the server answering on the code it ran before, so every tool
    added or renamed since is missing there. A start restarts such a server once for each time the record is written
    (``begin_restart``): what became of it is kept in ``restart-tried.json``, so no later start tries it again and each
    says why the server still runs other code (``shortfall``)."""

    def __init__(self, home: CddHome) -> None:
        self._home = home
        self._record = JsonFile(home.runtime_record)
        self._tried = JsonFile(home.folder / "restart-tried.json")

    def is_run_by(self, status: FrontDoorStatus | None) -> bool:
        """Whether the live server status tells of runs the code the home names. True when there is nothing to hold
        against each other: no live server, one that does not say what it runs, or a home that names no code. A server
        on a checkout served from disk runs it whatever was edited there since."""
        if status is None or not status.has_live_server or not status.source or not self._home.is_installed:
            return True
        return _folder_key(status.source) == _folder_key(self._home.source)

    @property
    def awaits_restart(self) -> bool:
        """Whether a start is to restart a server that runs other code: no start tried it since the record was written,
        and whoever wrote the record has had the time to restart it."""
        return not self._was_tried and time.time() - self._home.runtime_record.stat().st_mtime >= _WRITER_RESTARTS_SECONDS

    def begin_restart(self) -> None:
        """Keep that a restart onto the named code begins, so one that never ends is not tried again by every start."""
        self._keep_tried("")

    def restart_failed(self, why: str) -> None:
        """Keep why the server was not restarted on the named code."""
        self._keep_tried(why)

    def restart_asked(self) -> None:
        """Forget what earlier restarts came to, as a pin or an install asks for one anew, or one has ended well."""
        self._tried.path.unlink(missing_ok=True)

    def difference(self, status: FrontDoorStatus | None) -> str:
        """In plain words, which code the live server runs in place of the code the home names; empty when it runs the
        named code."""
        if self.is_run_by(status):
            return ""
        return f"its server still runs the code in {status.source}, not the code in {self._home.source} it was given to serve"

    def shortfall(self, status: FrontDoorStatus | None) -> str:
        """``difference``, with what the server's restart came to and how to ask for another; empty when there is none."""
        difference = self.difference(status)
        return f"{difference}{self._restart_told}; {self._how_to_restart}" if difference else ""

    @property
    def _restart_told(self) -> str:
        if not self._was_tried:
            return ""
        tried = self._tried.read()
        came_to = f"failed: {tried['failure']}" if tried.get("failure") else "did not finish"
        return f"; the restart onto it at {tried.get('at')} {came_to}"

    @property
    def _how_to_restart(self) -> str:
        flag = "--pin-runtime" if self._home.mode == self._home.PINNED else "--serve-from-checkout"
        return f"to restart it, run `python scripts/install.py --ide Claude {flag}` in {self._home.served_worktree or self._home.source}"

    @property
    def _was_tried(self) -> bool:
        return self._tried.read().get("record") == self._record_version

    @property
    def _record_version(self) -> list[int]:
        return list(self._record.version or ())

    def _keep_tried(self, failure: str) -> None:
        at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self._tried.write({"record": self._record_version, "at": at, "failure": failure})


def _folder_key(folder: Path | str) -> str:
    """folder as one spelling, so the same folder written two ways, as Windows allows, is one."""
    return os.path.normcase(str(Path(folder).resolve()))
