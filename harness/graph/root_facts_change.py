"""RootFactsChange. How the facts kept on one practice's root changed between two times, which a worker's answer and an
edit's order carry in place of the facts themselves (card e4ac104994da)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypedDict

from harness.graph.rules_not_run import RULES_NOT_RUN_FACT, RulesNotRunChange, RulesNotRunChangeRecord

if TYPE_CHECKING:
    from harness.graph.saved_graph import NodeFacts


class RootFactsChangeRecord(TypedDict):
    """A change of a practice's root facts, as a worker's answer and an edit's order write it."""

    changed: dict[str, Any]
    dropped: list[str]
    rules_not_run: RulesNotRunChangeRecord | None


class RootFactsChange:
    """*RootFactsChange* is how the facts about one practice as a whole, kept on its root, changed: each fact new or
    changed, whole, each fact gone, and of what its rules have not yet run (*RulesNotRun*) only the ids whose rules ran and
    those added (*RulesNotRunChange*). After a restart that list names every node of the repository, and a check after an
    edit sent the whole facts to the worker in its order and back in its answer, about 15 MB each way on this repository,
    though the check ran the rules of a few dozen nodes (card e4ac104994da)."""

    def __init__(self, changed: NodeFacts, dropped: list[str], rules_not_run: RulesNotRunChange | None) -> None:
        self.changed = dict(changed)
        self.dropped = list(dropped)
        self.rules_not_run = rules_not_run

    @classmethod
    def between(cls, before: NodeFacts, after: NodeFacts) -> RootFactsChange | None:
        """What changed from the root facts before to after; none when nothing did. A fact held by the same value in both
        is not compared, so a list of every node not yet run is compared only when it was set again."""
        changed = {name: value for name, value in after.items() if name != RULES_NOT_RUN_FACT and _differs(before, name, value)}
        dropped = [name for name in before if name != RULES_NOT_RUN_FACT and name not in after]
        rules_not_run = RulesNotRunChange.between(before.get(RULES_NOT_RUN_FACT), after.get(RULES_NOT_RUN_FACT))
        if not changed and not dropped and rules_not_run is None:
            return None
        return cls(changed, dropped, rules_not_run)

    def applied_to(self, facts: NodeFacts) -> NodeFacts:
        """The root facts once this change is taken on facts: what it sets set, what it drops gone, and what the rules have
        not yet run changed as it says, the rest of facts kept."""
        taken = {name: value for name, value in facts.items() if name not in self.dropped}
        taken.update(self.changed)
        if self.rules_not_run is None:
            return taken
        not_run = self.rules_not_run.applied_to(taken.get(RULES_NOT_RUN_FACT))
        if not_run is None:
            taken.pop(RULES_NOT_RUN_FACT, None)
        else:
            taken[RULES_NOT_RUN_FACT] = not_run
        return taken

    @property
    def record(self) -> RootFactsChangeRecord:
        return {"changed": self.changed, "dropped": self.dropped, "rules_not_run": None if self.rules_not_run is None else self.rules_not_run.record}

    @classmethod
    def from_record(cls, record: RootFactsChangeRecord) -> RootFactsChange:
        rules_not_run = record.get("rules_not_run")
        return cls(dict(record.get("changed") or {}), list(record.get("dropped") or []), None if rules_not_run is None else RulesNotRunChange.from_record(rules_not_run))


def _differs(before: NodeFacts, name: str, value: Any) -> bool:
    """Whether the fact name holds another value than value in before, or none."""
    if name not in before:
        return True
    earlier = before[name]
    return earlier is not value and earlier != value
