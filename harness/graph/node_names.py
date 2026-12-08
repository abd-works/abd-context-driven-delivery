"""NodeNames. A node of the knowledge graph called by a new name, under the graph id that name gives it, as a rename
edit calls it."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes


class NodeNames:
    """*NodeNames* call a node of the knowledge graph by a new name, under the graph id that name gives it, as an edit
    renames it, and say whether another node already holds that id."""

    def __init__(self, nodes: PracticeNodes) -> None:
        self._nodes = nodes

    def taken(self, node: Node, name: str) -> bool:
        """Whether another node already holds the id node takes once called name."""
        held = self._nodes.node(self._id_once_called(node, name))
        return held is not None and held is not node

    def call(self, node: Node, name: str) -> None:
        """Call node name, under the graph id that name gives it, and forget what rules said of its old name."""
        self._nodes.release(node)
        node.node_id, node.name = self._id_once_called(node, name), name
        self._nodes.hold(node)
        node.forget_rules()

    def _id_once_called(self, node: Node, name: str) -> str:
        """node's graph id once called name: a node's id ends in its name, which name takes the place of."""
        ending = f":{node.name}"
        return node.node_id[: -len(ending)] + f":{name}" if node.node_id.endswith(ending) else node.node_id
