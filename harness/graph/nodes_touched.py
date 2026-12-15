"""NodesTouched. The nodes of one practice a change touched since each reader last took them, so a reader that keeps its
answers between changes works out again only what those nodes change."""

from __future__ import annotations

import weakref
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from harness.graph.graph import Node

# The most nodes kept for a reader to look at one by one; past it the reader reads every node again, which takes about as
# long, so a whole read keeps no long list.
_TOUCHED_AT_MOST = 30_000


class NodeLetGo:
    """What a reader needs of a node the practice let go of, kept in its place once nothing else holds the node: its id
    in the graph, its type and the file it was read from, and that it holds no violation. A reader that still holds the
    node itself is given the node, so it finds it among what it keeps; one that does not holds nothing of it a stand-in
    could not answer."""

    __slots__ = ("node_id", "type", "source_file", "_node")

    holds_violation_over_all = False

    def __init__(self, node: Node) -> None:
        self.node_id = node.node_id
        self.type = node.type
        self.source_file = node.source_file
        self._node = weakref.ref(node)

    def stands_for(self, node: Node) -> bool:
        """Whether this stands for node, which is still held somewhere."""
        return self._node() is node

    def node_or_itself(self) -> Node | NodeLetGo:
        """The node let go of while something else still holds it; else this, in its place."""
        return self._node() or self


class NodesTouched:
    """*NodesTouched* keeps, for each reader that asked, by its name, the nodes touched since it last took them. What
    touches a node is said by whoever notes it: a practice's nodes note each node held, let go of, placed, renamed, or
    whose own fact changed (``PracticeNodes.touched``); its edges note each node whose leaving edges came, went or
    moved (``EdgeIndex.parents_touched``). A reader that never asked, or was touched too many for, takes none, and reads every
    node; a reader nobody asks again holds no more nodes than that (card 2f5349326f11).

    Given what tells which nodes the practice holds, it keeps no node the practice let go of, only what a reader needs of
    it (*NodeLetGo*): a reader asked once, by a hand edit's check, and never again kept every story map node a refresh
    let go of, with its tree and parsed source, up to 30,000 of them, for as long as the graph was open (card
    b60121333034)."""

    def __init__(self, holds: Callable[[Node], bool] | None = None) -> None:
        self._since: dict[str, dict[int, Node | NodeLetGo] | None] = {}
        self._holds = holds
        # Whether a reader is to be told of a node touched now: kept, not worked out, since a load of a saved graph asks it
        # for each of 400,000 edges.
        self.is_followed = False

    def take(self, reader: str) -> dict[int, Node | NodeLetGo] | None:
        """Each node touched since reader last took them, by the ``id`` it had, the first touched first, a node let go of
        that nothing else holds given as what is kept of it (*NodeLetGo*); none when reader is to read every node. What
        it answers is forgotten here."""
        touched = self._since.get(reader)
        self._since[reader] = {}
        self.is_followed = True
        if touched:
            for key, node in touched.items():
                if type(node) is NodeLetGo:
                    touched[key] = node.node_or_itself()
        return touched

    def stop_following(self, reader: str) -> None:
        """Keep no more nodes for reader, which asks no more until it takes them again."""
        self._since.pop(reader, None)
        self._is_still_followed()

    def note(self, node: Node) -> None:
        """Keep, for every reader, that node was touched."""
        if not self.is_followed:
            return
        kept = node if self._holds is None or self._holds(node) else NodeLetGo(node)
        key = id(node)
        # A copy, since an edit on another thread may begin or end following meanwhile.
        for reader, touched in list(self._since.items()):
            if touched is None:
                continue
            self._make_room(touched, key, node)
            touched[key] = kept
            if len(touched) > _TOUCHED_AT_MOST:
                self._since[reader] = None
                self._is_still_followed()

    def _is_still_followed(self) -> None:
        self.is_followed = any(nodes is not None for nodes in self._since.values())

    def _make_room(self, touched: dict[int, Node | NodeLetGo], key: int, node: Node) -> None:
        """Move what is kept of a node let go of, and freed since, from under key, the id node now has: node took its
        place in memory, and the reader is still to be told the other was let go of."""
        held = touched.get(key)
        if type(held) is NodeLetGo and not held.stands_for(node):
            del touched[key]
            touched[id(held)] = held

    def forget(self) -> None:
        """Have every reader read every node again, as once the practice let go of them all."""
        self._since = dict.fromkeys(self._since)
        self.is_followed = False
