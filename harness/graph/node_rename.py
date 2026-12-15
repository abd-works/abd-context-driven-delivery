"""NodeRename. A persistent node called by a new name, checked before any line is written (``persisted``), so one check
holds every kind's rename to the rule an add and a move hold: a name is held once among the children of one parent."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.persistent_node import PersistentNode


class NodeNotRenamable(ValueError):
    """A node is renamed to the name another child of its parent already has; the refusal names that node, so the caller
    renames one of them to a name of its own."""

    def __init__(self, node: PersistentNode, name: str, taken: Node) -> None:
        super().__init__(
            f"cannot rename {type(node).__name__} {node.name!r} to {name!r}: its parent already holds {taken.path}, and a "
            "name is held once among the children of one parent; rename one of them to a name of its own"
        )
        self.node = node
        self.name = name
        self.taken = taken


class NodeRename:
    """*NodeRename* is one node called name, refused when another child of its parent is already at the path that name
    gives it (*NodeNotRenamable*), so no line is written and nothing is logged for it. The same name under another parent
    is another path, and a node its place names, such as a step, keeps its path through a rename, so neither is refused.
    A node no parent holds has no siblings to share a name with."""

    def __init__(self, node: PersistentNode, name: str) -> None:
        self._renamed = node
        self._name = name

    def checked(self) -> NodeRename:
        """This rename, refused when a sibling already has the name (*NodeNotRenamable*)."""
        taken = self._sibling_named()
        if taken is not None:
            raise NodeNotRenamable(self._renamed, self._name, taken)
        return self

    def _sibling_named(self) -> Node | None:
        """The other child of the node's parent at the path the name gives the node; none when no child is there."""
        node = self._renamed._graph_node
        if node.practice is None:
            return self._held_at_new_path(node)
        edges = self._renamed.persisted_on.edges
        parent = edges.direct_parent(node)
        if parent is None:
            return None
        path = node.path_named(self._name)
        return next((child for child in edges.direct_children(parent) if child is not node and child.path == path), None)

    def _held_at_new_path(self, node: Node) -> Node | None:
        """The node the knowledge graph holds at the path the name gives node, a part of a model its parser built, such as
        a story of a story map shown, which no practice holds and whose path its tree gives; none when the name leaves
        its path as it is, or the graph holds none there, or its model names no practice whose nodes the graph holds. A
        path names the parent, so a node there is a sibling."""
        path, now = node.path_named(self._name), node.path
        if path == now or self._renamed.practice_class is None:
            return None
        in_graph = self._renamed.persisted_on.practices.of(self._renamed.practice_kind).reading.in_graph
        return next(iter(in_graph.nodes_at_path(path)), None)
