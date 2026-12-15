"""NodesByPath. One practice's nodes by the path each is at, by which an edit finds the node it changes."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

from harness.graph.file_node import FILE_NODE_TYPE

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes
    from harness.graph.schema_rules import PracticeSchema

# How many nodes may change before every node is gathered again: past it, finding each one's place among the nodes of its
# type takes as long as gathering them all, and a load holds a hundred thousand.
_FEW_CHANGED = 256
# Of a practice that holds many nodes, the share that may change before every node is gathered again: a story test edited
# by hand reads again a few hundred of this repository's 16,000 Stories nodes, and gathering them all again for it took
# about 0.1 s (card a9d45fb6a011).
_SHARE_CHANGED = 8


class NodesByPath:
    """*NodesByPath* holds the nodes of one practice by path, each path's in the order the practice holds them. A
    File node stands for a whole file, not a part of the model, so it has none. They are gathered from every node once, then
    kept: a node held, let go of, renamed or moved is told to it (``changed``), and only those nodes are looked at again
    when a path is next asked for. Every node is gathered again when many changed, when every path may have
    (``HeldPaths.generation``), or when the nodes were put in another order (``forget``)."""

    def __init__(self, in_graph: PracticeNodes) -> None:
        self._in_graph = in_graph
        self._found: dict[str, list[Node]] | None = None
        # What the paths were worked out under: when either changed since, every path may have.
        self._gathered_under: tuple[int, PracticeSchema] | None = None
        # Each node changed since the nodes were last looked at, with the path it was at then, by the node's id.
        self._changed: dict[int, tuple[Node, str | None]] = {}
        # How many nodes may change before every node is gathered again, by how many were gathered last.
        self._most_changed = _FEW_CHANGED
        # Whether paths were taken out and put in since all were gathered, so they no longer come in the nodes' order.
        self._out_of_order = False
        # A view may ask for a path while another thread makes an edit.
        self._taking_turns = threading.RLock()

    def at(self, path: str) -> list[Node]:
        """Every node at path, in the order the practice holds them; none for a path no node is at."""
        with self._taking_turns:
            return list(self._current().get(path, []))

    def all(self) -> list[tuple[str, list[Node]]]:
        """Each path with the nodes at it, in the order the practice holds the first of them."""
        with self._taking_turns:
            found = self._current()
            if self._out_of_order:
                found = self._gathered()
            return [(path, list(nodes)) for path, nodes in found.items()]

    def changed(self, node: Node, path: str | None) -> None:
        """Look at node again when a path is next asked for: it was held, let go of, renamed or moved, and was at path
        until then; none when no path was worked out for it since it last changed."""
        if self._found is None:
            return
        with self._taking_turns:
            self._changed.setdefault(id(node), (node, path))
            if len(self._changed) > self._most_changed:
                self.forget()

    def put_in_order(self, nodes: list[Node]) -> None:
        """Look at nodes again when a path is next asked for, each at the path it is at: the practice put them in
        another place in its order, so each takes its place among the nodes at its path. Working out every node's path
        again after a refresh placed the nodes it read took about 0.1 s of a story test edited by hand on this
        repository (card a9d45fb6a011)."""
        for node in nodes:
            if node.type != FILE_NODE_TYPE and self._in_graph.holds_this(node):
                self.changed(node, node.path)

    def forget(self) -> None:
        """Gather every node again when a path is next asked for."""
        with self._taking_turns:
            self._found = None
            self._changed = {}

    def _current(self) -> dict[str, list[Node]]:
        if self._found is None or self._gathered_under != self._under():
            return self._gathered()
        if self._changed:
            self._take_changed(self._found)
        return self._found

    def _under(self) -> tuple[int, PracticeSchema]:
        return self._in_graph.graph.paths.generation, self._in_graph.rule_run.schema

    def _gathered(self) -> dict[str, list[Node]]:
        found: dict[str, list[Node]] = {}
        self._changed = {}
        gathered = 0
        for node in (*self._in_graph.nodes(), *self._in_graph.named_only()):
            if node.type != FILE_NODE_TYPE:
                found.setdefault(node.path, []).append(node)
                gathered += 1
        self._found, self._gathered_under, self._out_of_order = found, self._under(), False
        self._most_changed = max(_FEW_CHANGED, gathered // _SHARE_CHANGED)
        return found

    def _take_changed(self, found: dict[str, list[Node]]) -> None:
        """Take each changed node out of the path it was at, and put it at the path it is at now when the practice still
        holds it."""
        changed, self._changed = list(self._changed.values()), {}
        self._out_of_order = True
        for node, path in changed:
            left = [each for each in found.pop(path, []) if each is not node] if path is not None else []
            if left:
                found[path] = left
        joined: set[str] = set()
        for node, _ in changed:
            if node.type != FILE_NODE_TYPE and self._in_graph.holds_this(node):
                found.setdefault(node.path, []).append(node)
                joined.add(node.path)
        for path in joined:
            if len(found[path]) > 1:
                found[path].sort(key=self._in_graph.place_held_at)
