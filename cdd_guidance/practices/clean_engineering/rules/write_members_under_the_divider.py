"""write-members-under-the-divider — a class card writes its members below its `------`."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.violation import Finding

from cdd_guidance.practices.clean_engineering.rules.production_code_rule import ProductionCodeRule

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_context import RuleCheckContext

# The member lines a class's card writes above its `------` that are not its constructor, as its markdown reading keeps
# them (``MarkdownOoadClass.members_above_divider``).
_ABOVE_DIVIDER = "members_above_divider"


class WriteMembersUnderTheDivider(ProductionCodeRule):
    """A class whose card writes a member line above its `------`, other than the constructor named after the class, is
    reported with every such line: a card with no `------`, or a factory written beside the constructor. No format
    reads those lines as members, so the class shows none of them anywhere until the card writes them below the
    divider."""

    slug = "write-members-under-the-divider"
    node_types = ("OoadClass",)

    def check_production(self, node: "Node", context: "RuleCheckContext") -> list[Finding]:
        written = node.get_fact(_ABOVE_DIVIDER) or []
        if not written:
            return []
        lines = ", ".join(f"'{line}'" for line in written)
        return [Finding(node, f"Class '{node.name}' writes {lines} above its card's `------`, where a card writes only its "
                              "language and its constructor, named after the class: no format reads them as members. "
                              "Write `------` above them, and an operation below a `----` under the properties.")]
