"""ViolatedOverAll. The nodes of one practice that hold a violation of a rule that runs over the whole working copy,
kept from one save to the next."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes


class ViolatedOverAll:
    """*ViolatedOverAll* names the nodes of one practice a rule over the whole working copy found a violation on, which
    a save of some files keeps wherever they are. Only the nodes judged since it was last asked are looked at again
    (``PracticeNodes.judged``): asking each of the fourteen thousand nodes whose rules were made took a fiftieth of a
    one-file check on this repository (card 2f5349326f11)."""

    def __init__(self, in_graph: PracticeNodes) -> None:
        self._in_graph = in_graph
        self._found: dict[int, Node] = {}

    def nodes(self) -> list[Node]:
        """Each node the practice holds now with such a violation."""
        judged = self._in_graph.judged.take(type(self).__name__)
        if judged is None:
            self._found = {id(node): node for node in self._in_graph.ruled_nodes() if node.holds_violation_over_all}
        else:
            for key, node in judged.items():
                if node.holds_violation_over_all:
                    self._found[key] = node
                else:
                    self._found.pop(key, None)
        gone = [key for key, node in self._found.items() if not self._in_graph.holds_this(node)]
        for key in gone:
            del self._found[key]
        return list(self._found.values())
