"""UX rules from cdd_guidance.practices/ux/scanners (main history) — graph Screen / UxMap nodes."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.practice_rule import PracticeGraphRule
from harness.graph.violation import Finding

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_context import RuleCheckContext


class ScreenStoryBudget(PracticeGraphRule):
    """A screen shows about four stories. It counts its ``shows`` edges: the stories on the graph the screen shows,
    each recorded with the story's ``shownOn`` edge to the screen. Scenarios and steps it shows are not counted."""

    slug = "screen-story-budget"
    node_types = ("Screen",)
    soft_max = 4

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        count = len(context.targets(node, "shows"))
        if count <= self.soft_max:
            return []
        return [Finding(node, f"Screen {node.name!r} has {count} stories (budget ~{self.soft_max}).")]


class ScreenNamesUseDomainTerms(PracticeGraphRule):
    slug = "screen-names-use-domain-terms"
    requires_judge = True
    node_types = ("Screen",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        name = node.name.strip()
        if not name:
            return [Finding(node, "Screen name is empty.")]
        if name.lower() in {"screen", "page", "view", "home", "main"}:
            return [Finding(node, f"Screen {name!r} should use a domain term, not a generic label.")]
        return []


class InteractionCarriesAWholePair(PracticeGraphRule):
    """An interaction carries out one whole When→Then pair of a scenario: the When that sets it off and every Then that
    answers it. The UX reading links no step of a pair that is not one, and keeps why on the interaction."""

    slug = "interaction-carries-a-whole-pair"
    node_types = ("Interaction",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        broken = node.get_fact("step_pair_broken") or ""
        return [Finding(node, broken)] if broken else []
