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

    def check_practice(self, context: RuleCheckContext) -> list[Finding]:
        """Every node of the practice that carries an identity, grouped by it: a practice that extends another, as DDD
        extends Clean Engineering, runs the rule of the practice it extends on its own nodes too, so the practice's
        schema, not the rule's node types, says which nodes the findings are kept on."""
        by_identity: dict[str, list[Node]] = {}
        for node in context.nodes():
            if node.identity:
                by_identity.setdefault(node.identity, []).append(node)
        return [finding for carried in by_identity.values() if len(carried) > 1 for finding in self._found_among(carried)]

    def _found_among(self, carried: list[Node]) -> list[Finding]:
        """What breaks among the nodes that carry one identity, each found on a node after the first that carries it."""
        first, *others = carried
        found: list[Finding] = []
        for node in others:
            if node.source.file == first.source.file:
                found.append(Finding(node, f"{node.type} {node.name!r} carries the identity {node.identity} that {first.type} {first.name!r} carries in the same file; give it an identity of its own."))
            elif node.type != first.type:
                found.append(Finding(node, f"identity {node.identity} is a {first.type} in {first.source.file} and a {node.type} in {node.source.file}; one identity is one node."))
            elif node.name != first.name:
                found.append(Finding(node, f"{node.type} {node.identity} is called {first.name!r} in {first.source.file} and {node.name!r} in {node.source.file}; carry the rename into the other format."))
        return found
