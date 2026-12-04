"""SameNodes. The nodes a file held before a render, each found again by the node the render made of it.

A render written over a file keeps what only the file held: the words a drawing does not hold, the lines a person
wrote under a heading. It gives them to the node the render writes again, which is the file's node carrying the same
identity, whatever either is named, so a node renamed or moved in another format keeps them. A node that carries no
identity, or one the file wrote before it carried identities, is found by its name instead, and then takes the file's
identity, so every format writes it as the one node. Each node of the file is found once, in the file's order, so two
nodes of one name, such as a story of the same name under two epics, are each found for one node.
"""

from __future__ import annotations

from typing import Generic, Iterable, Protocol, TypeVar


class WrittenNode(Protocol):
    """A node as a format reads or writes it: its name and the identity it carries, empty when it carries none."""

    name: str
    identity: str


Held = TypeVar("Held", bound=WrittenNode)


def same_node(one: WrittenNode, other: WrittenNode) -> bool:
    """Whether one and other are one node written in two places: both carrying the same identity, whatever each is
    named; or, when either carries none, both of one name. Two of one name carrying two identities are two nodes."""
    if one.identity and other.identity:
        return one.identity == other.identity
    return one.name.strip() == other.name.strip()


class SameNodes(Generic[Held]):
    """The nodes a file held, waiting to be found by the nodes a render writes over it."""

    def __init__(self, held: Iterable[Held]) -> None:
        self._waiting: list[Held] = list(held)

    def of(self, node: WrittenNode) -> Held | None:
        """The file's node that node writes again, taken so no other node finds it: the one carrying node's identity;
        else the first of node's name that carries no other identity, whose identity node then takes; none when the
        file held neither."""
        found = self._carrying(node.identity) or self._named(node)
        if found is None:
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

    def _named(self, node: WrittenNode) -> Held | None:
        return next((held for held in self._waiting if same_node(held, node)), None)
