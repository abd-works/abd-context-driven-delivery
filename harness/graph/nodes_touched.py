"""NodesTouched. The nodes of one practice a change touched since each reader last took them, so a reader that keeps its
answers between changes works out again only what those nodes change."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph import Node

# The most nodes kept for a reader to look at one by one; past it the reader reads every node again, which takes about as
# long, so a whole read keeps no long list.
_TOUCHED_AT_MOST = 30_000


class NodesTouched:
    """*NodesTouched* keeps, for each reader that asked, by its name, the nodes touched since it last took them. What
    touches a node is said by whoever notes it: a practice's nodes note each node held, let go of, placed, renamed, or
    whose own fact changed (``PracticeNodes.touched``); its edges note each node whose leaving edges came, went or
    moved (``EdgeIndex.parents_touched``). A reader that never asked, or was touched too many for, takes none, and reads every
    node; a reader nobody asks again holds no more nodes than that (card 2f5349326f11)."""

    def __init__(self) -> None:
        self._since: dict[str, dict[int, Node] | None] = {}
        # Whether a reader is to be told of a node touched now: kept, not worked out, since a load of a saved graph asks it
        # for each of 400,000 edges.
        self.is_followed = False

    def take(self, reader: str) -> dict[int, Node] | None:
        """Each node touched since reader last took them, by its ``id``, the first touched first; none when reader is to
        read every node. What it answers is forgotten here."""
        touched = self._since.get(reader)
        self._since[reader] = {}
        self.is_followed = True
        return touched

    def note(self, node: Node) -> None:
        """Keep, for every reader, that node was touched."""
        if not self.is_followed:
            return
        for reader, touched in self._since.items():
            if touched is None:
                continue
            touched[id(node)] = node
            if len(touched) > _TOUCHED_AT_MOST:
                self._since[reader] = None
                self.is_followed = any(nodes is not None for nodes in self._since.values())

    def forget(self) -> None:
        """Have every reader read every node again, as once the practice let go of them all."""
        self._since = dict.fromkeys(self._since)
        self.is_followed = False
