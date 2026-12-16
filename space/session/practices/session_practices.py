"""SessionPractices - a session's one instance of each practice."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session.practices.practice_session_output import PracticeSessionOutput

if TYPE_CHECKING:
    from space.session.session import Session


class SessionPractices:
    """*SessionPractices* are one session's instances of every practice, each working in that session, made once on its
    root. Calls from several chats reach the one session at once; the first to ask makes them and the others wait, so a
    session never holds two. The session's knowledge graph (*SessionGraph*) keeps the graph it holds under the same
    reentrant lock (``lock``), and makes it under a turn of its own, so a call asking for the practices never waits while
    a saved graph is restored (#214)."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._outputs: dict[str, PracticeSessionOutput] | None = None
        # The main session's practices the outputs wrap, for a session holding its checkout's one graph; none for
        # outputs of practices of the session's own.
        self._shared_from: dict[str, PracticeSessionOutput] | None = None
        self.lock = threading.RLock()

    @property
    def every(self) -> dict[str, PracticeSessionOutput]:
        """Every practice, by key, as the session has it: made once on its root. A session holding its checkout's one
        graph (*CheckoutGraph*) other than the main session has the main session's instances, which that graph is made
        with, each in an output of its own, so its practices read the one graph while what it switches on and the
        formats it chooses stay its own; any other session makes a new instance of every practice, working in it."""
        with self.lock:
            shared = self._shared()
            if shared is not None:
                if self._outputs is None or self._shared_from is not shared:
                    self._outputs = {key: PracticeSessionOutput(output.guidance, self._session) for key, output in shared.items()}
                    self._shared_from = shared
                return self._outputs
            if self._outputs is None or self._shared_from is not None:
                self._outputs = {practice.key: PracticeSessionOutput(practice, self._session) for practice in PRACTICE_CATALOGUE.create_all()}
                self._shared_from = None
                for output in self._outputs.values():
                    output.guidance.work_in(output)
            return self._outputs

    def _shared(self) -> dict[str, PracticeSessionOutput] | None:
        """The main session's practices, when the session holds its checkout's one graph and is not the main session."""
        checkout_graph = self._session.session_graph.checkout_graph
        if checkout_graph is None or checkout_graph.main is self._session:
            return None
        return checkout_graph.main.session_practices.every

    @property
    def working(self) -> list[str]:
        """The keys of the practices switched on for the session, which the board, the Files app, and the chat bar
        show. Switching a practice off changes only what is shown: the session's graph holds every practice, and a
        view of it keeps these (``SessionGraph.viewed``)."""
        return [key for key, output in self.every.items() if output.enabled]

    def forget(self) -> None:
        """The practices were made on the session's old root, so they are made again when next asked for."""
        with self.lock:
            self._outputs = None
            self._shared_from = None
