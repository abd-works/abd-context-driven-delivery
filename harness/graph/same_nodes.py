"""SameNodes. The nodes a file held before a render, each found again by the node the render made of it.

A render written over a file keeps what only the file held: the words a drawing does not hold, the lines a person
wrote under a heading. It gives them to the node the render writes again, which is the file's node carrying the same
identity, whatever either is named, so a node renamed or moved in another format keeps them. A node that carries no
identity, or one the file wrote before it carried identities, is found by its place instead: the file's node at the same
place under the same parent, which it then takes the identity of, so every format writes it as the one node. A node is
never found by its name, since two nodes may share a name and one node may be renamed. A node carrying no identity that
no node of the file stands at the place of is joined to nothing: it is kept as unjoined, and noted for the render
running (``UnjoinedNodes``), whose result names it.
"""

from __future__ import annotations

from typing import Generic, Hashable, Iterable, Protocol, Sequence, TypeVar

from harness.guidance.unjoined_nodes import UnjoinedNodes


class WrittenNode(Protocol):
    """A node as a format reads or writes it: its name and the identity it carries, empty when it carries none."""

    name: str
    identity: str


Held = TypeVar("Held", bound=WrittenNode)


def same_node(one: WrittenNode, other: WrittenNode) -> bool:
    """Whether one and other are one node written in two places: both carrying the same identity, whatever each is
    named. A node that carries no identity is the same node as no other by this test; only its place can join it."""
    return bool(one.identity) and one.identity == other.identity


class SameNodes(Generic[Held]):
    """The nodes a file held, waiting to be found by the nodes a render writes over it. Each held node stands at a place:
    its index among held, or the place given for it, such as its path of indexes down the tree it was read in, so a
    node is found at its place under the same parent."""

    def __init__(self, held: Iterable[Held], places: Sequence[Hashable] | None = None) -> None:
        self._waiting: list[Held] = list(held)
        chosen = list(places) if places is not None else list(range(len(self._waiting)))
        self._places: dict[int, Hashable] = {id(node): place for node, place in zip(self._waiting, chosen)}
        self.unjoined: list[WrittenNode] = []

    def of(self, node: WrittenNode, place: Hashable = None) -> Held | None:
        """The file's node that node, standing at place, writes again, taken so no other node finds it: the one carrying
        node's identity; else, when either carries none and place is given, the one at node's place, whose identity node
        then takes; none when the file held neither, and node, carrying no identity, is kept as unjoined."""
        found = self._carrying(node.identity) or self._at(node, place)
        if found is None:
            if not node.identity:
                self.unjoined.append(node)
                UnjoinedNodes.note(node.name)
            return None
        self._waiting.remove(found)
        if not node.identity:
            node.identity = found.identity
        return found

    @property
    def left(self) -> list[Held]:
        """The file's nodes no node has found yet, in the file's order: what only the file holds."""
        return list(self._waiting)

    def _carrying(self, identity: str) -> Held | None:
        return next((held for held in self._waiting if identity and held.identity == identity), None)

    def _at(self, node: WrittenNode, place: Hashable) -> Held | None:
        if place is None:
            return None
        return next((held for held in self._waiting if self._places[id(held)] == place and not (held.identity and node.identity)), None)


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
