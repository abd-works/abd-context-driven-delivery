"""A session graph a spec hands the graph it built."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.graph import Graph
from space.session.session_graph import SessionGraph

if TYPE_CHECKING:
    from space.session.session import Session
    from space.session.practices.session_practices import SessionPractices


class SessionGraphHolding(SessionGraph):
    """A *SessionGraph* holding a graph a spec made, which it answers as the graph it has made (``made``), so a spec
    counts the violations of a graph it built through the session's own count (``violations_held``) without setting the
    session graph's private fields (from the review of card 8712105d8c54)."""

    def __init__(self, session: Session, practices: SessionPractices, graph: Graph) -> None:
        super().__init__(session, practices)
        self._held = graph

    @property
    def made(self) -> Graph | None:
        """The graph the spec made: what the session's count reads (``violations_held``)."""
        return self._held
