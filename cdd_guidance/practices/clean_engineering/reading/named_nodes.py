"""NamedNodes. The nodes of some types a practice holds, by their names, kept from one read to the next."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, TypeVar

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes

_Made = TypeVar("_Made")


class NamedNodes:
    """*NamedNodes* are the nodes of types that in_graph holds, by name, those of one name in the order order gives: those
    of the files read, and those held by their names alone (``PracticeNodes.named_only``), so code that names a class of
    a file nobody opened is joined to it.
    A read starts a new round (``renew``); the first question after it takes in the nodes touched since the last one
    (``PracticeNodes.touched``), so a refresh that reads one file again names again only its nodes, not the 45,000
    classes and members of this repository (card 2f5349326f11). What a reader works out of the nodes of one name
    (``made_of``) is kept as long as they are."""

    def __init__(self, reader: str, types: tuple[str, ...], order: Callable[[Node], tuple]) -> None:
        self._reader = reader
        self._types = types
        self._order = order
        self._in_graph: PracticeNodes | None = None
        self._is_current = False
        self._by_name: dict[str, list[Node]] = {}
        # The name each node held is kept under, by its ``id``: a node renamed since is taken from under the old one.
        self._name_of: dict[int, str] = {}
        # What a reader worked out of the nodes of each name, by the name, then by what it is called.
        self._made: dict[str, dict[str, object]] = {}

    def renew(self) -> None:
        """Take in what changed when next asked."""
        self._is_current = False

    def named(self, in_graph: PracticeNodes, name: str) -> list[Node]:
        """The nodes in_graph holds under name."""
        if not self._is_current or self._in_graph is not in_graph:
            self._take_in(in_graph)
        return self._by_name.get(name, [])

    def made_of(self, in_graph: PracticeNodes, name: str, what: str, make: Callable[[list[Node]], _Made]) -> _Made:
        """What make, called what, gives for the nodes of name, worked out once while they are the same nodes."""
        nodes = self.named(in_graph, name)
        made = self._made.setdefault(name, {})
        if what not in made:
            made[what] = make(nodes)
        return made[what]

    def _take_in(self, in_graph: PracticeNodes) -> None:
        touched = in_graph.touched.take(self._reader)
        if touched is None or self._in_graph is not in_graph:
            self._name_all(in_graph)
        else:
            self._name_again([node for node in touched.values() if node.type in self._types], in_graph)
        self._in_graph = in_graph
        self._is_current = True

    def _name_all(self, in_graph: PracticeNodes) -> None:
        self._by_name, self._name_of, self._made = {}, {}, {}
        for node in (node for kind in self._types for node in (*in_graph.nodes(kind), *in_graph.named_only(kind))):
            self._by_name.setdefault(node.name, []).append(node)
            self._name_of[id(node)] = node.name
        for nodes in self._by_name.values():
            if len(nodes) > 1:
                nodes.sort(key=self._order)

    def _name_again(self, touched: list[Node], in_graph: PracticeNodes) -> None:
        """Name touched again, each node the practice still holds, and put the nodes of their names in order."""
        if not touched:
            return
        held = {id(node) for kind in {node.type for node in touched} for node in (*in_graph.nodes(kind), *in_graph.named_only(kind))}
        gone = {id(node) for node in touched}
        # Those still held by name, since a refresh in the graph's worker touches thousands.
        now: dict[str, list[Node]] = {}
        for node in (node for node in touched if id(node) in held):
            now.setdefault(node.name, []).append(node)
        for name in {self._name_of.pop(key) for key in gone if key in self._name_of} | now.keys():
            kept = [node for node in self._by_name.get(name, []) if id(node) not in gone]
            self._by_name[name] = sorted([*kept, *now.get(name, [])], key=self._order)
            self._made.pop(name, None)
        self._name_of.update((id(node), name) for name, nodes in now.items() for node in nodes)
