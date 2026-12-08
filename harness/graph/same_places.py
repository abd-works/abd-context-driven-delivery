"""SamePlaces. The nodes a file held before a render, each found again by the node the render writes at its place.

A render written over a file keeps what only the file held: the words a drawing does not hold, the lines a person
wrote under a heading. It gives them to the node the render writes again at the same place under the same parent, so
a drawing that leaves out a node's words still writes them back. A node is never found by its name elsewhere, since
two nodes may share a name. A node that no node of the file stands at the place of is joined to nothing: it is kept as
unjoined, and noted for the render running (``UnjoinedNodes``), whose result names it.
"""

from __future__ import annotations

from typing import Generic, Hashable, Iterable, Protocol, Sequence, TypeVar

from harness.guidance.unjoined_nodes import UnjoinedNodes


class WrittenNode(Protocol):
    """A node as a format reads or writes it: its name."""

    name: str


Held = TypeVar("Held")


class SamePlaces(Generic[Held]):
    """The nodes a file held, waiting to be found by the nodes a render writes over it. Each held node stands at a place:
    its index among held, or the place given for it, such as its path of indexes down the tree it was read in, so a
    node is found at its place under the same parent."""

    def __init__(self, held: Iterable[Held], places: Sequence[Hashable] | None = None) -> None:
        self._waiting: list[Held] = list(held)
        chosen = list(places) if places is not None else list(range(len(self._waiting)))
        self._places: dict[int, Hashable] = {id(node): place for node, place in zip(self._waiting, chosen)}
        self.unjoined: list[WrittenNode] = []

    def of(self, node: WrittenNode, place: Hashable) -> Held | None:
        """The file's node at place, the place node stands at, taken so no other node finds it; none when the file
        held none there, and node is kept as unjoined."""
        found = next((held for held in self._waiting if self._places[id(held)] == place), None)
        if found is None:
            self.unjoined.append(node)
            UnjoinedNodes.note(node.name)
            return None
        self._waiting.remove(found)
        return found

    @property
    def left(self) -> list[Held]:
        """The file's nodes no node has found yet, in the file's order: what only the file holds."""
        return list(self._waiting)


def tree_places(roots: Iterable, children) -> tuple[list, list[tuple]]:
    """Each node of the trees under roots, each before its children, beside its place: the path of indexes from the
    roots down to it, so two nodes stand at one place only under parents at one place. children answers a node's
    children."""
    nodes: list = []
    places: list[tuple] = []

    def walk(level: Iterable, above: tuple) -> None:
        for index, node in enumerate(level):
            nodes.append(node)
            places.append((*above, index))
            walk(children(node), (*above, index))

    walk(roots, ())
    return nodes, places
