"""The CDD guidance pattern's rules on the Clean Engineering practice (cdd_guidance_pattern.md, Shared rules), each on
the node types the pattern's schema lists it under. Each reads only what the overlay typed: a guidance class, its
document, the sections and the named rules of that document, and the edges between them."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.practice_rule import PracticeGraphRule
from harness.graph.violation import Finding

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_context import RuleCheckContext

# The sections every guidance document has, by heading, in the order they are written.
_SECTIONS_EVERY_DOCUMENT_HAS = ("Overview", "Shared rules")


class GuidanceHasDocument(PracticeGraphRule):
    """Guidance whose document is missing hands an agent no instructions and installs no rules."""

    slug = "guidance-has-document"
    node_types = ("CddGuidanceClass",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if context.targets(node, "document"):
            return []
        source = node.source
        file = source.file if source is not None else node.name
        folder = file.rsplit("/", 2)[-2] if file.count("/") else file
        return [Finding(node, f"{file}: `{node.name}` is guidance with no {folder}.md beside it; write its document there.")]


class DocumentHasOverviewAndSharedRules(PracticeGraphRule):
    """The instructions an agent is handed are joined from the Overview and the Shared rules, so a document without them
    hands over less than it says."""

    slug = "document-has-overview-and-shared-rules"
    node_types = ("CddGuidanceDocument",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        held = {section.name for section in context.targets(node, "sections")}
        missing = [heading for heading in _SECTIONS_EVERY_DOCUMENT_HAS if heading not in held]
        if not missing:
            return []
        return [Finding(node, f"{node.source.file}: has no {', '.join(f'## {heading}' for heading in missing)} section; add each.")]


class RuleNamedOnce(PracticeGraphRule):
    """A rule named twice in one document has two texts, and an agent follows whichever it reads first."""

    slug = "rule-named-once"
    node_types = ("CddGuidanceRule",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        here = node.source
        if here is None:
            return []
        earlier = [other.source.start_line for other in context.nodes(node.type) if other is not node and other.name == node.name
                   and other.source is not None and other.source.file == here.file and other.source.start_line < here.start_line]
        if not earlier:
            return []
        return [Finding(node, f"{here.file}:{here.start_line}: `{node.name}` is named again, first at line {min(earlier)}; keep one and remove the other.")]
