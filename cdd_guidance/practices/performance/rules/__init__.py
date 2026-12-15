"""The Performance overlay's graph rules: each binds to the Then steps of Stories and the operations of Clean
Engineering, and reads one fact the overlay recorded on the node (``graph_overlay.py``). The rules a graph cannot
decide, optimisation-cites-profile, targets-watched-while-running, measure-says-what-it-times, target-only-where-risk-is-real and
profile-a-throwaway-copy, stay rules validate judges."""
from __future__ import annotations

from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.performance.graph_overlay import LATEST_FACT, PROFILE_FACT, RAISED_FACT, STALE_FACT, TARGET_FACT, UNREADABLE_FACT
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.practice_rule import SharedPracticeGraphRule
from harness.graph.violation import Finding

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_context import RuleCheckContext
    from harness.graph.saved_graph import FactValue

_TARGET_HOLDERS = {Stories: ("Then",), CleanEngineering: ("Operation",)}


def _own(node: Node, fact: str) -> FactValue:
    """What node itself holds as fact. ``get_fact`` goes on to the node above when a node holds none, so each And line
    under a Then step would be reported for the step's target."""
    return node.get_fact(fact) if node.has_fact(fact) else None


def _wording(node: Node) -> str:
    return str((_own(node, TARGET_FACT) or {}).get("wording", ""))


class TargetNamesItsDataset(SharedPracticeGraphRule):
    """A speed or memory target that names no dataset to measure on."""

    slug = "target-names-its-dataset"
    node_types_by_practice = _TARGET_HOLDERS

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        target = _own(node, TARGET_FACT)
        if not target or target.get("names_its_dataset", True):
            return []
        return [Finding(node, f"Its {target['type']} target names no dataset to measure on: write "
                              f"`(target: {target['type']} at most {target['limit']:g} {target['unit']} on dataset <name>)`.")]


class TargetHasBudgetTest(SharedPracticeGraphRule):
    """A target no budget test has recorded a measured fact for."""

    slug = "target-has-budget-test"
    node_types_by_practice = _TARGET_HOLDERS

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if not _own(node, TARGET_FACT) or _own(node, UNREADABLE_FACT) or _own(node, LATEST_FACT):
            return []
        return [Finding(node, f"No budget test has recorded its target ({_wording(node)}): add a heavy budget test that "
                              "records a measured fact through Measurements.")]


class LatestMeasurementMeetsTarget(SharedPracticeGraphRule):
    """A target whose latest measured fact is past its limit, or whose facts the log cannot read."""

    slug = "latest-measurement-meets-target"
    node_types_by_practice = _TARGET_HOLDERS

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        unreadable = _own(node, UNREADABLE_FACT)
        if unreadable:
            return [Finding(node, f"Its measured facts cannot be read: {unreadable}")]
        latest = _own(node, LATEST_FACT)
        if not latest or latest.get("met", True):
            return []
        behind = _own(node, PROFILE_FACT) or []
        profile = f" Profile the operations behind it: {', '.join(behind)}." if behind else ""
        return [Finding(node, f"{latest['summary']}.{profile}")]


class MeasurementIsCurrent(SharedPracticeGraphRule):
    """A target whose latest fact was taken before a later commit changed the node's files."""

    slug = "measurement-is-current"
    node_types_by_practice = _TARGET_HOLDERS

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        stale_after = _own(node, STALE_FACT)
        latest = _own(node, LATEST_FACT)
        if not stale_after or not latest:
            return []
        return [Finding(node, f"Its latest measured fact is from {latest['commit']}, but commit {stale_after} changed it "
                              "since: run its budget test again.")]


class BudgetRaisedOnlyByPerson(SharedPracticeGraphRule):
    """A target looser than the limit its latest fact was measured against, with no person's word recorded."""

    slug = "budget-raised-only-by-person"
    node_types_by_practice = _TARGET_HOLDERS

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        raised = _own(node, RAISED_FACT)
        return [Finding(node, f"{raised}: only the person raises a target; record their words as raised_by.")] if raised else []


RULES: tuple = (TargetNamesItsDataset(), TargetHasBudgetTest(), LatestMeasurementMeetsTarget(), MeasurementIsCurrent(), BudgetRaisedOnlyByPerson())
BY_SLUG = {rule.slug: rule for rule in RULES}
