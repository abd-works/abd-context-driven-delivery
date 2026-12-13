"""What a practice's rules have not yet seen of the refreshes that ran none: CDR 0005, build step 6
(harness/graph/.context/cdr/0005-session-graph-is-cached-and-filters-never-build.md)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph import Node

# The fact on a practice's root that keeps what its rules owe, so the graph's saved file and a worker's answer keep it.
RULES_OWED_FACT = "rules_owed"


class RulesOwed:
    """What the rules of one practice owe the refreshes that ran none since they last ran, as a cdd server restarted, or
    a view, reads the files it finds changed: the checks over the whole practice whose reads those refreshes changed,
    by slug, and the nodes their change reached, by id, which the node rules check again. The next refresh that runs
    the rules runs these too, since it compares the graph with the one the refresh before it left, and finds nothing
    changed in a file read again as the refresh with no rules read it: a validate after a restart found no
    put-logic-on-the-owning-resource on a class the restart read again (card d21dd2050118).

    Kept on the practice's root, written there as data rather than as a fact a reading sets, so the refresh that notes it
    counts no fact changed by it."""

    def __init__(self, root: Node) -> None:
        self._root = root

    @property
    def checks(self) -> frozenset[str]:
        """The slugs of the checks over the whole practice owed."""
        return frozenset(self._kept().get("checks", ()))

    @property
    def nodes(self) -> frozenset[str]:
        """The ids of the nodes whose node rules are owed."""
        return frozenset(self._kept().get("nodes", ()))

    @property
    def is_owed(self) -> bool:
        """Whether the rules owe anything: a check over the whole practice or a node's rules."""
        return bool(self._kept())

    def add(self, checks: set[str], nodes: set[str]) -> None:
        """Owe checks and the node rules of nodes as well as what was owed already; nothing kept when nothing is owed."""
        checks, nodes = checks | self.checks, nodes | self.nodes
        if checks or nodes:
            self._root.data[RULES_OWED_FACT] = {"checks": sorted(checks), "nodes": sorted(nodes)}

    def paid(self) -> None:
        """Owe nothing: the rules ran on what the refreshes before changed."""
        self._root.data.pop(RULES_OWED_FACT, None)

    def paid_for(self, nodes: set[str]) -> None:
        """Owe the node rules of nodes no longer, and everything else as before: a check after an edit ran them on the
        nodes of the files it read, and leaves the rest to the catch-up that pays them in the background (card
        369967716e8d); nothing kept when nothing is left owed."""
        checks, left = self.checks, self.nodes - nodes
        if not checks and not left:
            self.paid()
            return
        self._root.data[RULES_OWED_FACT] = {"checks": sorted(checks), "nodes": sorted(left)}

    def _kept(self) -> dict:
        return self._root.data.get(RULES_OWED_FACT) or {}
