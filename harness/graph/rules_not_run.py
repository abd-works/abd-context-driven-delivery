"""What a practice's rules have not yet seen of the refreshes that ran none: CDR 0005, build step 6
(harness/graph/.context/cdr/0005-session-graph-is-cached-and-filters-never-build.md)."""

from __future__ import annotations

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_reach import ChangeSoFar

# The fact on a practice's root that keeps what its rules have not yet run, so the graph's saved file and a worker's answer keep it.
RULES_NOT_RUN_FACT = "rules_not_run"
# The fact beside it that keeps what made the results of the rules that did run (*RulesCode*).
RULES_MADE_BY_FACT = "rules_made_by"


class RulesNotRun:
    """What one practice's rules have not yet run, because the refreshes since they last ran ran none, as a cdd server restarted, or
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
        """The slugs of the checks over the whole practice not yet run."""
        return frozenset(self._kept().get("checks", ()))

    @property
    def nodes(self) -> frozenset[str]:
        """The ids of the nodes whose node rules are not yet run."""
        return frozenset(self._kept().get("nodes", ()))

    def first_nodes(self, count: int) -> frozenset[str]:
        """The ids of the first count nodes whose node rules are not yet run, in the sorted order they are kept, so a batch
        takes them without sorting every id not yet run: a catch-up's batch sorted the tens of thousands not yet run several times
        over (card 0a45fcb26c4c)."""
        return frozenset(self._kept().get("nodes", ())[:count])

    @property
    def any_not_run(self) -> bool:
        """Whether any rule is not yet run: a check over the whole practice or a node's rules."""
        return bool(self._kept())

    def add(self, checks: set[str], nodes: set[str]) -> None:
        """Add checks and the node rules of nodes to the rules not yet run; nothing kept when no rule is left not yet run."""
        checks, nodes = checks | self.checks, nodes | self.nodes
        if checks or nodes:
            self._root.data[RULES_NOT_RUN_FACT] = {"checks": sorted(checks), "nodes": sorted(nodes)}

    @property
    def made_by(self) -> str | None:
        """What made the results of the rules that ran, as *RulesCode* says it; none when nobody kept it."""
        return self._root.data.get(RULES_MADE_BY_FACT)

    def keep_made_by(self, code: str) -> None:
        """Every rule has run, each by code."""
        self._root.data[RULES_MADE_BY_FACT] = code

    def all_run(self) -> None:
        """Every rule has run: the rules ran on what the refreshes before changed."""
        self._root.data.pop(RULES_NOT_RUN_FACT, None)

    def run_for(self, nodes: set[str], checks: set[str] | frozenset[str] = frozenset()) -> None:
        """The node rules of nodes and the checks over the whole practice of checks are not yet run no longer, and everything else
        stays as it was: a check after an edit ran the node rules of the nodes of the files it read, and a catch-up in the
        background runs the rest a batch at a time (card 369967716e8d, card c62eddea46ce); nothing kept when nothing is
        left not yet run. What is left keeps the sorted order it was kept in, so it is not sorted again (card 0a45fcb26c4c)."""
        kept = self._kept()
        left_checks = [check for check in kept.get("checks", ()) if check not in checks]
        left = [node for node in kept.get("nodes", ()) if node not in nodes]
        if not left_checks and not left:
            self.all_run()
            return
        self._root.data[RULES_NOT_RUN_FACT] = {"checks": left_checks, "nodes": left}

    def _kept(self) -> dict:
        return self._root.data.get(RULES_NOT_RUN_FACT) or {}


class RulesNotRunChangeRecord(TypedDict):
    """A change of what a practice's rules have not yet run, as a worker's answer and an edit's order write it."""

    ran_checks: list[str]
    ran_nodes: list[str]
    added_checks: list[str]
    added_nodes: list[str]


class RulesNotRunChange:
    """What changed of what one practice's rules have not yet run (*RulesNotRun*) between two times: the checks and the
    nodes whose rules ran, and those added. A worker's answer and an edit's order carry this, never the whole list:
    after a restart the list names every node of the repository, about 15 MB, and each check after an edit sent it
    whole both ways though a check runs the rules of a few dozen nodes (card e4ac104994da). Taken on a root whose list
    differs from the one it was found against, it runs what ran and adds what was added there, and keeps the rest."""

    def __init__(self, ran_checks: frozenset[str], ran_nodes: frozenset[str], added_checks: frozenset[str], added_nodes: frozenset[str]) -> None:
        self.ran_checks = frozenset(ran_checks)
        self.ran_nodes = frozenset(ran_nodes)
        self.added_checks = frozenset(added_checks)
        self.added_nodes = frozenset(added_nodes)

    @classmethod
    def between(cls, before: dict | None, after: dict | None) -> RulesNotRunChange | None:
        """What changed from before to after, each the fact *RulesNotRun* keeps on a root, or none; none when nothing did."""
        if before is after:
            return None
        checks_before, checks_after = set((before or {}).get("checks", ())), set((after or {}).get("checks", ()))
        nodes_before, nodes_after = set((before or {}).get("nodes", ())), set((after or {}).get("nodes", ()))
        change = cls(frozenset(checks_before - checks_after), frozenset(nodes_before - nodes_after), frozenset(checks_after - checks_before), frozenset(nodes_after - nodes_before))
        return None if change.is_empty else change

    @property
    def is_empty(self) -> bool:
        return not (self.ran_checks or self.ran_nodes or self.added_checks or self.added_nodes)

    def applied_to(self, kept: dict | None) -> dict | None:
        """The fact *RulesNotRun* keeps once this change is taken on kept, in the sorted order it keeps; none when no rule
        is left not yet run."""
        checks = [check for check in (kept or {}).get("checks", ()) if check not in self.ran_checks]
        nodes = [node for node in (kept or {}).get("nodes", ()) if node not in self.ran_nodes]
        if self.added_checks:
            checks = sorted(set(checks) | self.added_checks)
        if self.added_nodes:
            nodes = sorted(set(nodes) | self.added_nodes)
        return {"checks": checks, "nodes": nodes} if checks or nodes else None

    @property
    def record(self) -> RulesNotRunChangeRecord:
        return {
            "ran_checks": sorted(self.ran_checks),
            "ran_nodes": sorted(self.ran_nodes),
            "added_checks": sorted(self.added_checks),
            "added_nodes": sorted(self.added_nodes),
        }

    @classmethod
    def from_record(cls, record: RulesNotRunChangeRecord) -> RulesNotRunChange:
        return cls(*(frozenset(record.get(name) or ()) for name in ("ran_checks", "ran_nodes", "added_checks", "added_nodes")))


class RulesBatchNotYetRunDocument(TypedDict):
    """What a run of the rules runs of the rules not yet run, as a build's order writes it for the worker."""

    kind: str
    practice: str
    nodes: list[str]
    checks: list[str]


# How many nodes' node rules the first batch of a practice's catch-up checks, before its batches are sized by their time
# (*BatchSizes*).
NODES_NOT_YET_RUN_A_BATCH = 100
# How long one batch of node rules the catch-up runs should take: a call waiting for the graph's worker waits out the
# batch under way, so a check arriving meanwhile, budgeted 2 s, keeps most of its budget. Batches of 500 nodes took 1.2 s
# to 1.3 s on this repository's graph, and the check arriving behind one took over its budget (card c62eddea46ce).
BATCH_SECONDS = 0.4
# The fewest and the most nodes one batch checks, whatever the batch before took: a batch of a few nodes takes about the
# worker's fixed time for an order, and the rules of the whole graph's nodes would come in a few batches far too long.
FEWEST_BATCH_NODES = 20
MOST_BATCH_NODES = 2000


class BatchSizes:
    """How many nodes the next batch of node rules a catch-up runs takes for each practice, sized by the time the
    practice's last batch took so each takes about ``BATCH_SECONDS``: a node's rules take far longer in one practice
    than in another, and a fixed count of 500 took up to 1.3 s a batch (card c62eddea46ce). A batch at most doubles the
    one before, so one quick batch does not make the next one long."""

    def __init__(self) -> None:
        self._nodes: dict[str, int] = {}

    def nodes_of(self, practice: str) -> int:
        """How many nodes practice's next batch checks."""
        return self._nodes.get(practice, NODES_NOT_YET_RUN_A_BATCH)

    def took(self, batch: RulesBatchNotYetRun, seconds: float) -> None:
        """batch, a batch of node rules or of one check over a whole practice, either with the practice's rules not yet run by
        name that check no whole practice, took seconds: size the practice's next batch of node rules from it; a check
        over a whole practice sizes nothing."""
        if not batch.nodes:
            return
        count = len(batch.nodes)
        sized = int(count * BATCH_SECONDS / max(seconds, 0.001))
        self._nodes[batch.practice] = max(FEWEST_BATCH_NODES, min(MOST_BATCH_NODES, 2 * count, sized))


class RulesBatchNotYetRun:
    """What one run of the rules runs of what they have not yet run (*RulesNotRun*): every rule not yet run (``EVERY``), as a refresh that starts
    from the whole graph runs them; the node rules of the nodes read from the files the run reads (``READ``), as a check after
    an edit and a start's warm of the worker run them, with, for the rules stage of a check after an edit, the checks and
    nodes of one practice its read left not run (*RulesLeft*); or one batch a catch-up runs in the background (``from_rules_not_run``): the node
    rules of some not yet run nodes of one practice, or one of its not yet run checks over the whole practice, and with either every
    rule the practice has not yet run by name that checks no whole practice, such as a node rule, which runs nothing as a batch of
    its own (card 8df196c59ccd). A catch-up that ran everything in one run held the graph's worker for a minute, and
    every check that arrived meanwhile waited it out (card c62eddea46ce); run a batch at a time, a call waits out one
    batch, and the graph saved between batches keeps what has run when a restart cuts the catch-up short."""

    def __init__(self, kind: str, practice: str = "", nodes: frozenset[str] = frozenset(), checks: frozenset[str] = frozenset()) -> None:
        self.kind = kind
        self.practice = practice
        self.nodes = frozenset(nodes)
        self.checks = frozenset(checks)

    @classmethod
    def from_rules_not_run(cls, practices: dict[str, Node], whole_checks: dict[str, frozenset[str]], sizes: BatchSizes | None = None) -> RulesBatchNotYetRun | None:
        """The next batch of what the practices, each by its key with its root, have not yet run: the first practice that has not yet run
        anything, its checks over the whole practice first (whole_checks, the slugs of each practice's by its key), each
        check a batch of its own, since one check over the whole of a large practice can take seconds, then as many of
        its not yet run nodes as sizes gives it (*BatchSizes*), ``NODES_NOT_YET_RUN_A_BATCH`` with none; none when every rule has run. A
        rule not yet run by its name that checks no whole practice, such as a node rule, runs nothing as a batch, so every one
        the practice has not yet run is run with its next batch: 32 Stories batches ran nothing at about 0.2 s each (card
        8df196c59ccd)."""
        for key, root in practices.items():
            not_run = RulesNotRun(root)
            runs = not_run.checks & whole_checks.get(key, frozenset())
            idle = not_run.checks - runs
            if runs:
                return cls("batch", key, checks=frozenset(sorted(runs)[:1]) | idle)
            nodes = not_run.first_nodes(NODES_NOT_YET_RUN_A_BATCH if sizes is None else sizes.nodes_of(key))
            if nodes:
                return cls("batch", key, nodes=nodes, checks=idle)
            if idle:
                return cls("batch", key, checks=idle)
        return None

    def __eq__(self, other: object) -> bool:
        return isinstance(other, RulesBatchNotYetRun) and self.document == other.document

    def __hash__(self) -> int:
        return hash((self.kind, self.practice, self.nodes, self.checks))

    @property
    def runs_every(self) -> bool:
        return self.kind == "every"

    @property
    def runs_read(self) -> bool:
        return self.kind == "read"

    def not_run_in(self, practice: str, not_run: RulesNotRun) -> tuple[frozenset[str], frozenset[str]]:
        """The checks over the whole practice and the nodes practice has not yet run (not_run) that a batch runs: those it names, when
        it is practice's, and nothing of any other practice. Every rule not yet run for ``EVERY``; ``READ`` runs by the files
        read, which only the practice's part of the graph knows."""
        if self.runs_every:
            return not_run.checks, not_run.nodes
        if self.kind != "batch" or practice != self.practice:
            return frozenset(), frozenset()
        return self.checks, self.nodes

    @property
    def document(self) -> RulesBatchNotYetRunDocument:
        return {"kind": self.kind, "practice": self.practice, "nodes": sorted(self.nodes), "checks": sorted(self.checks)}

    @classmethod
    def from_document(cls, document: RulesBatchNotYetRunDocument | None) -> RulesBatchNotYetRun:
        if document is None:
            return EVERY_RULE_NOT_YET_RUN
        return cls(document["kind"], document.get("practice", ""), frozenset(document.get("nodes", ())), frozenset(document.get("checks", ())))


EVERY_RULE_NOT_YET_RUN = RulesBatchNotYetRun("every")
RULES_OF_READ_FILES_NOT_YET_RUN = RulesBatchNotYetRun("read")


class RulesLeft:
    """What the read of an after-edit check left not run, by practice key, and how far the rules stage that runs it has
    gone (``BuildStep.RULES``): the check reads its files with no rule run, holding the graph's reads only for that read,
    then runs their rules a step at a time, each supplement overlay a step and each practice's rules a step, so a call
    waiting for the graph's reads goes ahead of the steps left (*GraphReads* ``refreshed``). Before, the read and the rules
    were one build, and every edit arriving meanwhile waited out the whole check, about 24 s on the cdd server, half of it
    the TDD overlay (card 9eb5fa46b8a1). What a practice's read left is each check over the whole practice its change
    reached and each node it reached (``PracticeRuleRun.keep_rules_not_run``), which the refresh would have run had it run
    the rules."""

    def __init__(self) -> None:
        self._left: dict[str, tuple[frozenset[str], frozenset[str]]] = {}
        # What the read, and each build of the stage so far, changed in each practice, by its key (``changed_in``).
        self._changed: dict[str, ChangeSoFar] = {}
        # The supplement overlays the stage has read, in the order the graph applies them.
        self.overlays_read = 0
        self._ran: set[str] = set()
        # Whether every step of the stage is taken.
        self.finished = False

    def add(self, practice: str, checks: frozenset[str], nodes: frozenset[str]) -> None:
        """A read left the checks over the whole practice and the node rules of nodes of practice, by its key, not run."""
        held_checks, held_nodes = self._left.get(practice, (frozenset(), frozenset()))
        self._left[practice] = (held_checks | checks, held_nodes | nodes)

    def changed(self, practice: str, change: ChangeSoFar) -> None:
        """A build of the read or of the stage changed change in practice, by its key, after what the builds before it
        changed there."""
        held = self._changed.get(practice)
        self._changed[practice] = change if held is None else held.followed_by(change)

    def changed_in(self, practice: str) -> ChangeSoFar | None:
        """What the read and the builds of the stage so far changed in practice, by its key, as one change: a supplement
        overlay the stage reads asks it as it would of the one build that read the files and ran their rules, so it
        works out again what the read changed; none when they changed nothing there that was kept."""
        return self._changed.get(practice)

    def batch_of(self, practice: str) -> RulesBatchNotYetRun:
        """What the stage runs of practice's rules not yet run: what the read left of it, with the node rules not yet run of
        every node read from the files the graph's refresh names (``RULES_OF_READ_FILES_NOT_YET_RUN``)."""
        checks, nodes = self._left.get(practice, (frozenset(), frozenset()))
        return RulesBatchNotYetRun("read", practice, nodes, checks)

    def has_run(self, practice: str) -> bool:
        """Whether the stage has run practice's rules."""
        return practice in self._ran

    def ran(self, practice: str) -> None:
        """The stage has run practice's rules."""
        self._ran.add(practice)
