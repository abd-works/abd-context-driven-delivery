"""NodeMove. A persistent node moved under a parent, before a child the parent holds or last, checked before any line
is written (``PersistentNode.moved_under``), so one operation moves every kind of node, each under the kinds of parent
its practice's schema puts it under."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.persistent_node import PersistentNode


class NodeNotMovable(ValueError):
    """A node is moved where its graph cannot hold it: under a parent its practice's schema puts no node of its kind
    under, under itself, into another file, before a node the parent does not hold, or to a path another node stands
    at; the refusal says which, and where it can go. place says where it was moved, such as ``under catalogue``."""

    def __init__(self, node: PersistentNode, place: str, why: str) -> None:
        super().__init__(f"cannot move {type(node).__name__} {node.name!r} {place}: {why}")
        self.node = node
        self.place = place


class NodeMove:
    """*NodeMove* is one node moved under parent, a node of its practice that may hold no node yet: just before the
    child of parent at the path before, or last when before is empty. A move the graph cannot hold is refused
    (*NodeNotMovable*), so no line is written for it."""

    def __init__(self, node: PersistentNode, parent: PersistentNode, before: str = "") -> None:
        self._moved = node
        self._parent = parent
        self._before = before
        self._edges = parent.persisted_on.edges

    @property
    def parent(self) -> Node:
        """The knowledge graph's node of the parent it goes under."""
        return self._parent._graph_node

    @property
    def sibling(self) -> Node | None:
        """The knowledge graph's node it goes just before; none when it goes last."""
        return next((child for child in self._siblings if child.path == self._before), None) if self._before else None

    @property
    def changes_nothing(self) -> bool:
        """Whether the node stands where it is asked to go already: under parent, the next node after it the one it goes
        before, or no node after it when it goes last."""
        node, held = self._node, self._edges.direct_children(self.parent)
        if not any(child is node for child in held):
            return False
        line = self._line_of(node)
        after = [child for child in self._siblings if self._line_of(child) > line]
        return min(after, key=self._line_of, default=None) is self.sibling

    def checked(self) -> NodeMove:
        """This move, refused when the graph cannot hold it (*NodeNotMovable*)."""
        why = self._refused_for_parent() or self._refused_for_place()
        if why:
            raise NodeNotMovable(self._moved, f"under {self._parent.graph_path}", why)
        return self

    @property
    def _node(self) -> Node:
        return self._moved._graph_node

    @property
    def _siblings(self) -> list[Node]:
        """The nodes parent holds besides the one moved."""
        return [child for child in self._edges.direct_children(self.parent) if child is not self._node]

    def _refused_for_parent(self) -> str:
        """Why parent cannot hold the node; empty when it can."""
        node, parent, file = self._node, self.parent, self._moved.change_file
        if self._is_under(parent, node):
            return f"{parent.path} is {node.path} or under it"
        if not node.schema.holds_under(parent.type, node.type):
            holders = node.schema.holders_of(node.type)
            return f"the {node.practice.key} schema puts a {node.type} under {' or '.join(holders) if holders else 'no node'}, never a {parent.type}"
        if not self._is_written_in(parent, file):
            return f"it is written in {file} and {parent.path} in {parent.source_file or 'no file'}, and a move stays in one file"
        return ""

    def _refused_for_place(self) -> str:
        """Why the node cannot stand at its place among the nodes parent holds; empty when it can."""
        node, siblings = self._node, self._siblings
        if self._before and self.sibling is None:
            held = ", ".join(child.path for child in siblings)
            return f"it holds no other node at {self._before!r} to go before; it holds {held or 'none'}"
        if self._before and not self._is_written_in(self.sibling, self._moved.change_file):
            return f"{self._before} is not written in {self._moved.change_file}"
        if not self._moved.path_names_it:
            return ""
        taken = next((child for child in siblings if child.local_name == node.local_name), None)
        return f"it already holds {taken.path}; rename one of them first" if taken is not None else ""

    def _is_under(self, inner: Node, outer: Node) -> bool:
        """Whether inner is outer, or hangs under it."""
        node: Node | None = inner
        while node is not None:
            if node is outer:
                return True
            node = self._edges.direct_parent(node)
        return False

    def _line_of(self, node: Node) -> int:
        """The line node is written on in the file the move is made in; 0 when that file does not write it."""
        return place.line or 0 if (place := node.place_in(self._moved.change_file)) is not None else 0

    def _is_written_in(self, node: Node, file: str) -> bool:
        return node.place_in(file) is not None


class NodeMovedOnto:
    """*NodeMovedOnto* is one node a move gives path, the path its move tool would leave it at
    (``PersistentNode.path_moved_to``), checked before the move is logged or any line is written (``persisted``), so one
    check holds every kind's move to the rule a rename holds (*NodeRename*): a path holds one node. A move is refused
    when another node of the practice already stands at path (*NodeNotMovable*), whatever kind it is, as a sub-epic
    moved under an epic holding a story of its name, or a class moved to a module another file of which declares a
    class of its name. A move that leaves the node at the path it has, as a class moved to a file of its own in its
    module, is not refused (card 4f2106e4bc60)."""

    def __init__(self, node: PersistentNode, place: str, path: str) -> None:
        self._moved = node
        self._place = place
        self._path = path

    def checked(self) -> NodeMovedOnto:
        """This move, refused when another node stands at its path (*NodeNotMovable*)."""
        taken = self._taken()
        if taken is not None:
            raise NodeNotMovable(self._moved, self._place, f"it already holds {taken.path}; rename one of them first")
        return self

    def _taken(self) -> Node | None:
        """The node the practice's graph holds at the path, other than the one moved; none when the move leaves the node
        at its path. A model that names no practice is refused by ``practice_kind`` (*ModelWithoutPractice*), since no
        graph can be asked what stands at the path."""
        moved = self._moved
        if self._path == moved.change_path:
            return None
        in_graph = moved.persisted_on.practices.of(moved.practice_kind).reading.in_graph
        own = {id(each) for each in in_graph.nodes_at_path(moved.change_path)}
        return next((each for each in in_graph.nodes_at_path(self._path) if id(each) not in own and each is not moved._graph_node), None)
