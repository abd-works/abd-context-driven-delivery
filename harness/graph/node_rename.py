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
    A practice hangs its top nodes, such as a top bounded context, UX map or module, under its root, so they are the
    root's children and checked among themselves; a node no parent holds has no siblings to share a name with. A story
    a scenarios file holds and the story map does not, whose path is its name alone, is a part of a shown model, found
    by the path the name gives it (card 2e5448a073a0)."""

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
        a story of a story map shown, which no practice holds; none when the name leaves its path as it is, or the graph
        holds none there but the node itself, or its model names no practice whose nodes the graph holds. The path is the
        one the graph's own node of the part takes once called name, found at the path its tools name it by
        (``read_path``), since a part's tree can place it otherwise: a shown map's increment stands at its name alone
        and a scenarios file's scenario under the file's own top, so a second increment, or scenario of one story, of one
        name was let through or refused for no reason the person could read (card 967f33d57d1f). A path names the
        parent, so another node there is a sibling."""
        if self._renamed.practice_class is None:
            return None
        in_graph = self._renamed.persisted_on.practices.of(self._renamed.practice_kind).reading.in_graph
        held = next((each for each in in_graph.nodes_at_path(self._renamed.change_path) if each.type == node.type), None)
        now = held.path if held is not None else node.path
        path = held.path_named(self._name) if held is not None else node.path_named(self._name)
        if path == now:
            return None
        return next((each for each in in_graph.nodes_at_path(path) if each is not held), None)
