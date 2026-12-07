"""SameIdentities. The nodes a UX map file held before a render, each found again only by the node carrying its identity.

Every UX node is given an identity the first time ux.json is written, and every format carries it, so a node a render
writes again is the file's node of the same identity, whatever either is named. A node carrying no identity is a new
node: nothing in the UX map is found by its name or its place, so a screen renamed or added in a drawing is never mistaken for
another screen of the same name.
"""

from __future__ import annotations

from typing import Hashable

from harness.graph.same_nodes import Held, SameNodes, WrittenNode


class SameIdentities(SameNodes[Held]):
    """The nodes a UX map file held, waiting to be found by the node carrying the same identity."""

    def _at(self, node: WrittenNode, place: Hashable) -> Held | None:
        """No node is found by its place in a UX map."""
        return None
