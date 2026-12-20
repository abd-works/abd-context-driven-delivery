"""Practices - a session's one instance of each practice."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.installation.data_class import data_field
from harness.guidance.practice import Practice

if TYPE_CHECKING:
    from space.session.session import Session


class UnknownPracticeError(ValueError):
    """A session was asked for a practice it does not know, such as astrology. It names the practice, so a caller can
    say which request was refused."""

    def __init__(self, practice: str) -> None:
        self.practice = practice
        super().__init__(f"Unknown practice {practice}")


class Practices:
    """*Practices* are one session's instances of every practice, each working in that session, made once on its root,
    and found by key (``session.practices["stories"]``). Calls from several chats reach the one session at once; the
    first to ask makes them and the others wait, so a session never holds two. The session's knowledge graph
    (*SessionGraph*) keeps the graph it holds under the same reentrant lock (``lock``), and makes it under a turn of its
    own, so a call asking for the practices never waits while a saved graph is restored (#214)."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._by_key: dict[str, Practice] | None = None
        self._every: list[Practice] = []
        # The main session's practices the outputs wrap, for a session holding its checkout's one graph; none for
        # outputs of practices of the session's own.
        self._shared_from: list[Practice] | None = None
        self.lock = threading.RLock()

    @property
    @data_field
    def every(self) -> list[Practice]:
        """Every practice as the session has it, switched on or off, without opening the session's graph: the same list
        each time until the session's root moves. A session holding its checkout's one graph (*CheckoutGraph*) other
        than the main session has the main session's instances, which that graph is made with, each in a Practice of
        its own, so its practices read the one graph while what it switches on and the formats it chooses stay its own;
        any other session makes a new instance of every practice, working in it."""
        with self.lock:
            self._made()
            return self._every

    def named(self, key: str) -> Practice:
        """The practice whose key is key, on or off for the session, as every lists it, without opening the session's
        graph: what a press of its dot turns on or off, which reads nothing of the graph. A key the session has no
        practice of is refused."""
        with self.lock:
            found = self._made().get(key)
        if found is None:
            raise UnknownPracticeError(key)
        return found

    def __getitem__(self, key: str) -> Practice:
        """The practice whose key is key, on or off for the session: the session's one instance of it, so a practice
        turned off can be turned on again. It is opened in the session's graph first, which holds every practice; a key
        the session has no practice of is refused before the graph is opened, since no graph holds it."""
        with self.lock:
            found = self._made().get(key)
        if found is None or key not in self._session.graph.practices.held:
            raise UnknownPracticeError(key)
        return found

    def _made(self) -> dict[str, Practice]:
        """Every practice by key, made once on the session's root, or again when the main session's practices it wraps
        were made again."""
        shared = self._shared()
        if shared is not None:
            if self._by_key is None or self._shared_from is not shared:
                self._held([Practice(output.guidance, self._session) for output in shared])
                self._shared_from = shared
            return self._by_key
        if self._by_key is None or self._shared_from is not None:
            self._held([Practice(practice, self._session) for practice in PRACTICE_CATALOGUE.create_all()])
            self._shared_from = None
            for output in self._every:
                output.guidance.work_in(output)
        return self._by_key

    def _held(self, practices: list[Practice]) -> None:
        self._every = practices
        self._by_key = {practice.name: practice for practice in practices}

    def _shared(self) -> list[Practice] | None:
        """The main session's practices, when the session holds its checkout's one graph and is not the main session."""
        checkout_graph = self._session.session_graph.checkout_graph
        if checkout_graph is None or checkout_graph.main is self._session:
            return None
        return checkout_graph.shared_practices

    @property
    def working(self) -> list[str]:
        """The keys of the practices switched on for the session, which the board, the Files app, and the chat bar
        show. Switching a practice off changes only what is shown: the session's graph holds every practice, and a
        view of it keeps these (``SessionGraph.viewed``)."""
        return [practice.name for practice in self.every if practice.enabled]

    def forget(self) -> None:
        """The practices were made on the session's old root, so they are made again when next asked for."""
        with self.lock:
            self._by_key = None
            self._every = []
            self._shared_from = None
