"""EdgesOfKind. The edges of one kind a practice holds, in the order they were recorded, each knowing its place, so an
edge is taken out or led elsewhere without reading the others."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.edge import Edge

# The share of its places left empty past which the edges are placed again, so a kind whose edges come and go all day
# holds few empty places.
_EMPTY_AT_MOST = 0.25


class EdgesOfKind:
    """*EdgesOfKind* holds the edges of one kind in order, each in a place it keeps (``Edge.place``). An edge taken out
    leaves its place empty, and one led to another node gives its place to the new edge, so a refresh that drops and
    leads the few hundred edges of one file reads none of the hundred thousand beside them: finding each by its place
    among them all took a twelfth of a one-file refresh on this repository (card 2f5349326f11)."""

    def __init__(self) -> None:
        self._places: list[Edge | None] = []
        self._empty = 0

    def in_order(self) -> list[Edge]:
        """Each edge held, in order."""
        return [edge for edge in self._places if edge is not None] if self._empty else list(self._places)

    def append(self, edge: Edge) -> None:
        edge.place = len(self._places)
        self._places.append(edge)

    def take_out(self, edge: Edge) -> None:
        """Take edge out, leaving its place empty; nothing for an edge no longer held."""
        if edge.place >= len(self._places) or self._places[edge.place] is not edge:
            return
        self._places[edge.place] = None
        self._empty += 1
        if self._empty > len(self._places) * _EMPTY_AT_MOST:
            self._placed_again(self.in_order())

    def put_in_place_of(self, edge: Edge, other: Edge) -> None:
        """Put other where edge is, which is held no more."""
        other.place = edge.place
        self._places[edge.place] = other

    def insert_before(self, edge: Edge, before: Edge) -> None:
        self._insert(edge, before, 0)

    def insert_after(self, edge: Edge, after: Edge) -> None:
        self._insert(edge, after, 1)

    def _insert(self, edge: Edge, beside: Edge, offset: int) -> None:
        self._places.insert(beside.place + offset, edge)
        self._placed_again(self.in_order())

    def _placed_again(self, edges: list[Edge]) -> None:
        """Hold edges, each at its own place and none of them empty."""
        self._places, self._empty = edges, 0
        for place, edge in enumerate(edges):
            edge.place = place
