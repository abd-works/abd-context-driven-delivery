"""What a practice's rules have not yet seen of the refreshes that ran none: CDR 0005, build step 6
(harness/graph/.context/cdr/0005-session-graph-is-cached-and-filters-never-build.md)."""

from __future__ import annotations

from typing import TYPE_CHECKING, TypedDict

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

    def paid_for(self, nodes: set[str], checks: set[str] | frozenset[str] = frozenset()) -> None:
        """Owe the node rules of nodes and the checks over the whole practice of checks no longer, and everything else
        as before: a check after an edit ran the node rules of the nodes of the files it read, and a catch-up in the
        background pays the rest a batch at a time (card 369967716e8d, card c62eddea46ce); nothing kept when nothing is
        left owed."""
        left_checks, left = self.checks - checks, self.nodes - nodes
        if not left_checks and not left:
            self.paid()
            return
        self._root.data[RULES_OWED_FACT] = {"checks": sorted(left_checks), "nodes": sorted(left)}

    def _kept(self) -> dict:
        return self._root.data.get(RULES_OWED_FACT) or {}


class OwedPaymentDocument(TypedDict):
    """What a run of the rules pays of what they owe, as a build's order writes it for the worker."""

    kind: str
    practice: str
    nodes: list[str]
    checks: list[str]


# How many owed nodes' node rules one batch of a catch-up's payment checks. A call waiting for the graph's worker waits
# out the batch under way, so a batch is kept to a fraction of a second of rules on this repository's graph.
OWED_NODES_A_BATCH = 500


class OwedPayment:
    """What one run of the rules pays of what they owe (*RulesOwed*): every rule owed (``EVERY``), as a refresh that starts
    from the whole graph pays; the node rules of the nodes read from the files the run reads (``READ``), as a check after
    an edit and a start's warm of the worker pay; or one batch a catch-up pays in the background (``from_owed``): the node
    rules of some owed nodes of one practice, or one practice's owed checks over the whole practice. A catch-up that paid
    everything in one run held the graph's worker for a minute, and every check that arrived meanwhile waited it out
    (card c62eddea46ce); paid a batch at a time, a call waits out one batch, and the graph saved between batches keeps
    what was paid when a restart cuts the payment short."""

    def __init__(self, kind: str, practice: str = "", nodes: frozenset[str] = frozenset(), checks: frozenset[str] = frozenset()) -> None:
        self.kind = kind
        self.practice = practice
        self.nodes = frozenset(nodes)
        self.checks = frozenset(checks)

    @classmethod
    def from_owed(cls, practices: dict[str, Node]) -> OwedPayment | None:
        """The next batch of what the practices, each by its key with its root, owe: the first practice that owes
        anything, its checks over the whole practice first, each check a batch of its own, since one check over the whole
        of a large practice can take seconds, then ``OWED_NODES_A_BATCH`` of its owed nodes; none when nothing is owed."""
        for key, root in practices.items():
            owed = RulesOwed(root)
            if owed.checks:
                return cls("batch", key, checks=frozenset(sorted(owed.checks)[:1]))
            if owed.nodes:
                return cls("batch", key, nodes=frozenset(sorted(owed.nodes)[:OWED_NODES_A_BATCH]))
        return None

    def __eq__(self, other: object) -> bool:
        return isinstance(other, OwedPayment) and self.document == other.document

    def __hash__(self) -> int:
        return hash((self.kind, self.practice, self.nodes, self.checks))

    @property
    def pays_every(self) -> bool:
        return self.kind == "every"

    @property
    def pays_read(self) -> bool:
        return self.kind == "read"

    def owed_in(self, practice: str, owed: RulesOwed) -> tuple[frozenset[str], frozenset[str]]:
        """The checks over the whole practice and the nodes practice owes (owed) that a batch pays: those it names, when
        it is practice's, and nothing of any other practice. Every rule owed for ``EVERY``; ``READ`` pays by the files
        read, which only the practice's part of the graph knows."""
        if self.pays_every:
            return owed.checks, owed.nodes
        if self.kind != "batch" or practice != self.practice:
            return frozenset(), frozenset()
        return self.checks, self.nodes

    @property
    def document(self) -> OwedPaymentDocument:
        return {"kind": self.kind, "practice": self.practice, "nodes": sorted(self.nodes), "checks": sorted(self.checks)}

    @classmethod
    def from_document(cls, document: OwedPaymentDocument | None) -> OwedPayment:
        if document is None:
            return EVERY_OWED
        return cls(document["kind"], document.get("practice", ""), frozenset(document.get("nodes", ())), frozenset(document.get("checks", ())))


EVERY_OWED = OwedPayment("every")
OWED_OF_READ = OwedPayment("read")
