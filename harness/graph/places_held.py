"""PlacesHeld. The place of each node a practice holds, kept from one refresh to the next, so a refresh tells the nodes
it moved from those it left without reading every node's place twice."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes

# A node's place: its file, and its first and last line.
Place = tuple[str | None, int | None, int | None]


class PlacesHeld:
    """*PlacesHeld* keeps the place of each node of one practice, by the node's ``id``, as it was when last asked for
    (``before``) or settled (``settle``), and answers which nodes were touched since (``touched_since``). Only the nodes
    touched between two refreshes are placed again: placing each of this repository's hundred thousand nodes before a refresh and comparing
    each after it took a sixteenth of a one-file refresh (card 2f5349326f11)."""

    def __init__(self, in_graph: PracticeNodes) -> None:
        self._in_graph = in_graph
        self._places: dict[int, Place] = {}

    def before(self) -> dict[int, Place]:
        """The place of each node the practice holds now, by its ``id``, as a refresh is about to begin. The next ask
        changes what this one answered, so a refresh asks once and is done with it before the next begins."""
        self.settle()
        return self._places

    def settle(self) -> None:
        """Keep the place of each node touched since the places were last kept, and forget those of the nodes let go of
        since, so the nodes noted as touched are let go of here too: settled as a refresh ends, the nodes it let go of
        no longer wait for the next refresh, which kept the 26,000 nodes a refresh of 360 files let go of, and the edges
        their reach held, alive in a kept worker (card d8e1a081e014)."""
        touched = self._in_graph.touched.take("places before a refresh")
        if touched is None:
            self._places = {id(node): (source.file, source.start_line, source.end_line) for node in self._in_graph.nodes() for source in (node.source,)}
        elif touched:
            held = self._held_among(touched)
            for key, node in touched.items():
                if key in held:
                    self._places[key] = (node.source.file, node.source.start_line, node.source.end_line)
                else:
                    self._places.pop(key, None)
        self._in_graph.touched.take("nodes a refresh moved")

    def touched_since(self) -> list[Node] | None:
        """Each node the practice holds that was touched since ``before`` was asked, each held since among them; none
        when every node is to be read."""
        touched = self._in_graph.touched.take("nodes a refresh moved")
        if touched is None:
            return None
        held = self._held_among(touched)
        return [node for key, node in touched.items() if key in held]

    def _held_among(self, touched: dict[int, Node]) -> set[int]:
        """The ids of those of touched the practice holds, its own root left out."""
        types = {node.type for node in touched.values()}
        return touched.keys() & {id(node) for kind in types for node in self._in_graph.nodes(kind)}
