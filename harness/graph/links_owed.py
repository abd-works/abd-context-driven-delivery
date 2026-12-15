"""LinksOwed - the practices a refresh made for an edit did not read again, whose links are made after the edit answers."""

from __future__ import annotations

import threading
from pathlib import Path


class LinksOwed:
    """The practices refreshes made for edits on a graph opened by names left unread (``BuildTask.links_after``), and
    the files those refreshes read: each practice would have been read again only because it reads after a practice the
    refresh read, to link its nodes to what that practice read again, as DDD, Stories, UX and BDD link to the classes a
    code file holds. Reading them before the edit answered took 1.9 s of a code file's first edit on this repository,
    and 4.8 s once a session had opened 352 files (card 68a06042552d), so the refresh reads only the practices that may
    read its files, and the graph reads these again over those files, in one build (``BuildStep.LINK``), once the edit
    answered: on a thread of its own for a chat's call, at once for any other caller, and before any read that runs the
    rules or shows the whole graph (``GraphReads``)."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._practices: set[str] = set()
        self._files: list[Path] = []
        # Whether a thread is started to make the links owed and has not taken them yet.
        self._started = False
        self._made = threading.Event()
        self._made.set()

    @property
    def owed(self) -> bool:
        """Whether any practice owes its links."""
        with self._guard:
            return bool(self._practices)

    def owes_any(self, practices: set[str]) -> bool:
        """Whether a practice keyed in practices owes its links."""
        with self._guard:
            return not self._practices.isdisjoint(practices)

    @property
    def files(self) -> list[Path]:
        """The files the refreshes that owe links read, each once."""
        with self._guard:
            return list(self._files)

    def owe(self, practices: list[str], files: list[Path]) -> None:
        """Note that the practices keyed practices owe their links to what a refresh of files read."""
        if not practices:
            return
        with self._guard:
            self._practices.update(practices)
            self._files = list(dict.fromkeys([*self._files, *files]))
            self._made.clear()

    def starts_thread(self) -> bool:
        """Whether the caller starts the thread that makes the links owed: none is started yet that has not taken them,
        and some practice owes them."""
        with self._guard:
            if self._started or not self._practices:
                return False
            self._started = True
            return True

    def taken(self) -> list[str]:
        """The keys of the practices owing their links, taken by the build that reads them again, which owe none from
        then on."""
        with self._guard:
            taken, self._practices, self._files, self._started = sorted(self._practices), set(), [], False
            return taken

    def settled(self) -> None:
        """Say the links owed are made, once a build read them, or failed to, and none is owed since."""
        with self._guard:
            if not self._practices:
                self._made.set()

    def dropped(self) -> None:
        """Owe nothing, as a read of the whole graph, or of its names, reads every practice again."""
        self.taken()
        self.settled()

    def wait_until_made(self) -> None:
        """Wait until no practice owes its links."""
        self._made.wait()
