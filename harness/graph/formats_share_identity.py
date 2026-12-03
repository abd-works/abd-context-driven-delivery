"""FormatsShareIdentity: the graph rule every practice runs so that a node read from one format is known as the node
read from another. Every format a practice writes carries each node's identity (a markdown line's identity mark, a code
line's identity comment, a drawing cell's ``cdd_id``, a JSON record's ``id``), and nodes that carry one identity are
one node. The rule finds where that breaks: one identity on two nodes of one file, which a copied line makes; one
identity on nodes of different types; and one identity called by two names in two files, a rename made in one format
and not carried into the other. Each practice runs it on its own node types through a subclass in its rules package."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.practice_rule import PracticeGraphRule
from harness.graph.violation import Finding

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_context import RuleCheckContext


class FormatsShareIdentity(PracticeGraphRule):
    """Nodes that carry one identity are one node: of one type, under one name, and never twice in one file."""

    slug = "formats-share-identity"

    def applies_to(self, node_type: str) -> bool:
        """Every node type the practice's schema lists the rule on: a practice that extends another, as DDD extends
        Clean Engineering, runs the rule of the practice it extends on its own types too, so the schema, not the node
        types one practice's rule names, says where it runs."""
        return True

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        """What breaks between node and the first node held that carries its identity, read from the practice's index of
        identities, which the graph keeps as it holds each node: nothing for the first, or for a node that carries none."""
        if not node.identity:
            return []
        carried = context.practice.reading.in_graph.nodes_with_identity(node.identity)
        if not carried or carried[0] is node:
            return []
        return self._found_against(carried[0], node)

    def _found_against(self, first: Node, node: Node) -> list[Finding]:
        if node.source.file == first.source.file:
            return [Finding(node, f"{node.type} {node.name!r} carries the identity {node.identity} that {first.type} {first.name!r} carries in the same file; give it an identity of its own.")]
        if node.type != first.type:
            return [Finding(node, f"identity {node.identity} is a {first.type} in {first.source.file} and a {node.type} in {node.source.file}; one identity is one node.")]
        if node.name != first.name:
            return [Finding(node, f"{node.type} {node.identity} is called {first.name!r} in {first.source.file} and {node.name!r} in {node.source.file}; carry the rename into the other format.")]
        return []
