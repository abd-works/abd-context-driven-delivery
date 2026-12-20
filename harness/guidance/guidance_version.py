"""The version of a session's guidance, which every change of its stages, practices, formats, rules or files shown
raises once, so a page waiting on it hears the change at once."""
from __future__ import annotations

import threading
import time
from typing import TYPE_CHECKING

from harness.agent_tools.thread_waits import THREAD_WAITS

if TYPE_CHECKING:
    from space.session.session import Session

# How long a page's waiting read waits for a change before answering it unchanged, and how often it looks for a change
# another process wrote.
GUIDANCE_WAIT_SECONDS = 25
GUIDANCE_CHECK_SECONDS = 1.0
# Wakes every waiting read of a session this server changed, so none of them checks the disk in a loop.
_GUIDANCE_CHANGED = threading.Condition()


class GuidanceVersion:
    """The version of a session's guidance, kept in its session.json: raised by every change of what the session's
    pages show, so a page that drew version N waits for N + 1 and ignores any answer older."""

    def __init__(self, session: Session) -> None:
        self._session = session

    @property
    def number(self) -> int:
        """The version as this answer read session.json."""
        return self._session.record.fields.guidance.version

    def changed(self) -> None:
        """Raise the version, so every page waiting on it hears the change."""
        def raised(fields) -> None:
            # Raised from the version the file holds inside the change, so two changes at once raise it twice.
            fields.guidance.version = fields.guidance.version + 1

        self._session.record.update(raised, "guidance version raised")
        with _GUIDANCE_CHANGED:
            _GUIDANCE_CHANGED.notify_all()

    def wait_past(self, version: int, changes_mark: str = "", changes_at: int = -1) -> None:
        """Return once the version is past version, or, for a page that names the changes it drew (``changes_mark``),
        once other files are changed, or, for one that names the change log's position it drew the formats' standing at
        (``changes_at``), once the log moved past it: at once when it already is, else as soon as a change raises it, else
        after GUIDANCE_WAIT_SECONDS with it unchanged. A version below the one asked about waits too, so a chat bar that
        drew a version past its session's, as after a session switch, reads again only as often as one that is up to
        date, never in a tight loop, and takes the lower answer when the wait ends. The thread holds no interpreter while
        it waits, so the time counts as waiting (*ThreadWaits*), not as running Python."""
        deadline = time.monotonic() + GUIDANCE_WAIT_SECONDS
        while self._is_unchanged(version, changes_mark, changes_at) and time.monotonic() < deadline:
            # Woken at once by a change this server makes; a change another process writes is seen within a check.
            with THREAD_WAITS.waiting(), _GUIDANCE_CHANGED:
                _GUIDANCE_CHANGED.wait(min(GUIDANCE_CHECK_SECONDS, max(0.0, deadline - time.monotonic())))
        self._session.record.read_again()

    def _is_unchanged(self, version: int, changes_mark: str, changes_at: int) -> bool:
        """Whether nothing the page named has moved: the version as session.json holds it now, read past this answer's
        reads, the files changed since the last commit, and the change log's last position."""
        if self._session.record.fields_on_disk.guidance.version > version:
            return False
        if changes_mark and changes_mark != self._session.session_files.uncommitted.mark:
            return False
        return changes_at < 0 or self._session.session_graph.changes.last_position <= changes_at
