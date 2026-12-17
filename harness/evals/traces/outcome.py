"""What a card's commits left in the knowledge graph, read from the graph history (harness/graph/graph_history.py)."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone

from harness.evals.traces.run_record import Score
from harness.graph.graph_history import GraphDelta, GraphHistory

# How long after a card's last commit a change to its nodes by another card counts as rework of it.
REWORK_WINDOW = timedelta(days=14)
# Measures where a larger figure is worse: paths, nesting, and the size of what a node depends on and sets off.
WORSE_WHEN_HIGHER = ("paths_through", "total_complexity", "max_control_flow_depth", "methods_set_off",
                     "classes_depended_on", "unshared_method_groups", "unresolved_calls_on_outside_objects",
                     "unresolved_calls_otherwise")
# Measures of a node's own body: a change to one means the node itself was edited, where the others also move when
# something the node calls changes.
OWN_BODY = ("line_count", "paths_through", "readability_score", "expect_count", "method_count")
# Who a score read from the graph history is by.
SCORED_BY = "graph history"


class Outcome:
    """What a card's commits left in the knowledge graph, read from the graph history's deltas that name the card: the nodes it touched, the violations it added and removed by rule, the measures it made worse, and what came after within 14 days: its nodes other cards changed (reworked, and by which cards) and the nodes it added that a later commit removed (torn out)."""

    def __init__(self, card: str, deltas: list[GraphDelta], later: list[GraphDelta]) -> None:
        """deltas: the card's own, oldest first; later: those after its last within the rework window."""
        self.card = card
        self.deltas = deltas
        self.later = later

    @classmethod
    def of(cls, card: str, history: GraphHistory, window: timedelta = REWORK_WINDOW) -> "Outcome":
        """The outcome of card as history holds it now; one with no delta while main holds none of its commits."""
        deltas = history.deltas_naming(card)
        if not deltas:
            return cls(card, [], [])
        last = deltas[-1].source_at or datetime.now(timezone.utc)
        later = [delta for delta in history.deltas_since(deltas[-1].source)
                 if card not in delta.cards and delta.source_at is not None and delta.source_at <= last + window]
        return cls(card, deltas, later)

    @property
    def nodes_touched(self) -> int:
        return len(self._touched_by_card())

    @property
    def violations_by_rule(self) -> dict[str, int]:
        """The violations the card's commits added less those they removed, by rule, leaving out a rule that nets to none."""
        net: Counter = Counter()
        for delta in self.deltas:
            net.update(delta.violations_added)
            net.subtract(delta.violations_removed)
        return {rule: count for rule, count in sorted(net.items()) if count}

    @property
    def measures_worse(self) -> dict[str, float]:
        """How much each measure where higher is worse grew, over every node the card's commits changed."""
        worse: Counter = Counter()
        for delta in self.deltas:
            for changed in delta.measures_changed.values():
                worse.update({name: changed[name] for name in WORSE_WHEN_HIGHER if changed.get(name, 0) > 0})
        return dict(worse)

    @property
    def reworked_by(self) -> dict[str, int]:
        """For each later card, or "(no card)", how many of this card's nodes its commits changed within the window."""
        mine = self._touched_by_card()
        reworked: Counter = Counter()
        for delta in self.later:
            hit = mine & self._touched(delta)
            for other in delta.cards or ["(no card)"]:
                reworked[other] += len(hit)
        return {card: count for card, count in reworked.most_common() if count}

    @property
    def torn_out(self) -> int:
        """How many nodes the card added a later commit removed within the window."""
        added = {node for delta in self.deltas for node in delta.nodes_added}
        return len(added & {node for delta in self.later for node in delta.nodes_removed})

    def signals(self) -> list[Score]:
        """The scores error analysis flags a card by: reworked, violations added and measures made worse, each by code."""
        at = (self.deltas[-1].source_at or datetime.now(timezone.utc)).isoformat() if self.deltas else ""
        found = {"reworked": sum(self.reworked_by.values()), "torn_out": self.torn_out,
                 "violations_added": sum(count for count in self.violations_by_rule.values() if count > 0),
                 "measures_worse": len(self.measures_worse)}
        return [Score(name, value, SCORED_BY, at) for name, value in found.items() if value]

    def as_json(self) -> dict:
        return {"card": self.card, "commits": [delta.source[:9] for delta in self.deltas], "nodes_touched": self.nodes_touched,
                "violations_by_rule": self.violations_by_rule, "measures_worse": self.measures_worse,
                "reworked_by": self.reworked_by, "torn_out": self.torn_out}

    def _touched_by_card(self) -> set[str]:
        return {node for delta in self.deltas for node in self._touched(delta)}

    def _touched(self, delta: GraphDelta) -> set[str]:
        """The nodes a commit edited itself: added, removed, or with a measure of its own body changed."""
        edited = {node for node, changed in delta.measures_changed.items() if any(name in changed for name in OWN_BODY)}
        return set(delta.nodes_added) | set(delta.nodes_removed) | edited
