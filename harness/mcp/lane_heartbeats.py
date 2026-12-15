"""LaneHeartbeats - the heartbeats folder of a lane's home, and removing the files of the servers that have ended."""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path

from harness.mcp.front_door import Heartbeat
from harness.process.launcher import PidFileUnreadable
from harness.process.process import RunningProcess

logger = logging.getLogger(__name__)

# How old the files of a server that names no process must be before they are removed: a heartbeat half written as its
# server was stopped. A starting server names its process within its start time, three minutes at most (ServersBehind).
_UNNAMED_SECONDS = 60 * 60


class LaneHeartbeats:
    """The folder of a lane's home (``heartbeats``) where each cdd server behind the front door writes its heartbeat,
    ``<name>.json``, and the pid file of its start, ``<name>.pid``, beside it (*ServersBehind*). A server stopped from
    outside, as a restart on Windows stops one, leaves both, so a starting server removes those of servers that have
    ended (``remove_ended``); ~/.cdd/heartbeats held 156 such files on 2026-12-13 (card eb3ecfb2cd64)."""

    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder)

    def live_sources(self) -> list[str]:
        """The checkout each live server runs, by its heartbeat."""
        beats = [Heartbeat(path).read() for path in sorted(self.folder.glob("*.json"))]
        return [str(beat["source"]) for beat in beats if beat.get("source") and RunningProcess(int(beat.get("pid") or 0)).alive]

    def remove_ended(self) -> int:
        """Remove every file of each server whose processes, as its heartbeat and pid file name them, have all ended, and
        of each that names none and is over an hour old; answer how many servers' files were removed. A server whose
        process still runs, or that may still be starting, keeps its files."""
        if not self.folder.is_dir():
            return 0
        names = sorted({path.name.split(".", 1)[0] for path in self.folder.iterdir()})
        return len([name for name in names if self._has_ended(name) and self._removed(name)])

    def _has_ended(self, name: str) -> bool:
        """Whether every process the server named name names has ended, or it names none and is over an hour old. A
        server whose pid file cannot be read is kept, since which process it started cannot be told."""
        try:
            pids = self._pids_named(name)
        except PidFileUnreadable as unreadable:
            logger.info("kept the heartbeat files of the server %s: %s", name, unreadable)
            return False
        if pids:
            return not any(RunningProcess(pid).alive for pid in pids)
        return time.time() - self._newest_change(name) > _UNNAMED_SECONDS

    def _pids_named(self, name: str) -> list[int]:
        """The processes the server's heartbeat and its pid file name. A heartbeat is written whole, so one that does
        not read is one not yet written (*Heartbeat.read*); a pid file that does not read raises *PidFileUnreadable*."""
        named = [Heartbeat(self.folder / f"{name}.json").read().get("pid"), self._pid_in_pid_file(self.folder / f"{name}.pid")]
        return [pid for pid in named if isinstance(pid, int) and pid > 0]

    def _pid_in_pid_file(self, pid_file: Path) -> object:
        try:
            return json.loads(pid_file.read_text(encoding="utf-8"))["pid"]
        except FileNotFoundError:
            return None
        except (ValueError, KeyError, TypeError) as unreadable:
            raise PidFileUnreadable(pid_file, unreadable) from unreadable

    def _newest_change(self, name: str) -> float:
        return max((path.stat().st_mtime for path in self._files_of(name)), default=0.0)

    def _files_of(self, name: str) -> list[Path]:
        return [path for path in self.folder.iterdir() if path.name.split(".", 1)[0] == name]

    def _removed(self, name: str) -> bool:
        """Remove each file of the server named name; answer whether all of them are gone. A file another program holds
        stays, and the next start tries again."""
        for path in self._files_of(name):
            try:
                path.unlink(missing_ok=True)
            except OSError as held:
                logger.info("could not remove the heartbeat file %s: %s", path, held)
        return not self._files_of(name)
