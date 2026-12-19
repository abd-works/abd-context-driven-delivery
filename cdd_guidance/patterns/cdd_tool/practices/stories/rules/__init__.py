"""The CDD tool's graph rules on the Stories practice, loaded when the cdd_tool overlay is applied: what its heavy and
e2e story tests must do, which only a reading of each test decides, so each is judged and its check lists the tier
stories a judge or the person reads."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.practice_rule import PracticeGraphRule
from harness.graph.violation import Finding

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_context import RuleCheckContext


def _file(node: Node) -> str:
    return node.source.file if node.source is not None else node.name


class TestTheAdapterAgainstRealCdd(PracticeGraphRule):
    """A stubbed tool still passes after the Python changed."""

    slug = "test-the-adapter-against-real-cdd"
    node_types = ("CddHeavyStory",)
    requires_judge = True

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        return [Finding(node, f"{_file(node)}: read whether it calls the MCP tools on a real cdd server, with nothing between them stubbed.", candidate=True)]


class ActOnAThrowawayProject(PracticeGraphRule):
    """These tools really move, close, commit and push."""

    slug = "act-on-a-throwaway-project"
    node_types = ("CddHeavyStory", "CddE2eStory")
    requires_judge = True

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        return [Finding(node, f"{_file(node)}: read whether every move, close or commit it makes is on a throwaway project with no real remote.", candidate=True)]


RULES: tuple[PracticeGraphRule, ...] = (TestTheAdapterAgainstRealCdd(), ActOnAThrowawayProject())

BY_SLUG = {rule.slug: rule for rule in RULES}

__all__ = ["BY_SLUG", "RULES"]
