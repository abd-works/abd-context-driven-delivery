"""SamePaths. The nodes a UX map file held before a render, each found again only by the node at its path.

A node's path in a UX map is the kebab case of its name under its parent: a screen ``cart``, a region ``cart/summary``.
A node a render writes again is the file's node at the same path, so what only the file held stays with it. A rename
is a move: a screen renamed in a drawing is at another path, a new screen, and the file's screen of the old name is
left as one only the file holds. Nothing is found by its words or its place.
"""

from __future__ import annotations

from typing import Callable, Generic, Iterable, TypeVar

from harness.graph.graph import Node

Held = TypeVar("Held", bound=Node)


def path_in_screen(node: Node) -> str:
    """The path of a region's or a control's node under its screen: each local name from the screen down, such as
    ``summary/quantity``."""
    names: list[str] = []
    while node is not None and node.semantic_type() not in ("Screen", "UxMap"):
        names.append(node.local_name)
        node = node.parent
    return "/".join(reversed(names))


class SamePaths(Generic[Held]):
    """The nodes a file held, waiting to be found by the node a render writes at the same path."""

    def __init__(self, held: Iterable[Held], path: Callable[[Node], str] = lambda node: node.local_name) -> None:
        self._path = path
        self._waiting: list[Held] = list(held)

    def of(self, node: Node) -> Held | None:
        """The file's node at node's path, taken so no other node finds it; none when the file held none there."""
        found = next((held for held in self._waiting if self._path(held) == self._path(node)), None)
        if found is not None:
            self._waiting.remove(found)
        return found

    @property
    def left(self) -> list[Held]:
        """The file's nodes no node has found yet, in the file's order: what only the file holds."""
        return list(self._waiting)
