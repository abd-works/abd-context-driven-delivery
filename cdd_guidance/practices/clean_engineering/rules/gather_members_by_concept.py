"""gather-members-by-concept — a class gathers its members by the concepts its responsibility bullets name, when it has
more than one."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from harness.graph.violation import Finding

from cdd_guidance.practices.clean_engineering.model.concept import GROUPS
from cdd_guidance.practices.clean_engineering.rules.production_code_rule import ProductionCodeRule

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_context import RuleCheckContext

# The edge from a class to each of its concepts.
_CONCEPTS = "concepts"
# A responsibility bullet in a class's language, named in bold: `- **Placing the order.** The Cart ...`.
_RESPONSIBILITY = re.compile(r"^\s*[-*]\s+\*\*(.+?)\*\*", re.MULTILINE)


class GatherMembersByConcept(ProductionCodeRule):
    """A class that writes exactly one concept is reported, since one heading over every member tells a reader nothing,
    and so is a concept that groups no member. The members a class writes before its first concept are its identity,
    which serve no concept, and pass. Whether a concept's name is one of its class's responsibilities takes a reading: a
    concept whose name is none of the bold bullets of its class's language is listed for a judge."""

    slug = "gather-members-by-concept"
    node_types = ("OoadClass", "Concept")

    def check_production(self, node: "Node", context: "RuleCheckContext") -> list[Finding]:
        if node.type == "Concept":
            return self._check_concept(node, context)
        concepts = context.targets(node, _CONCEPTS)
        if len(concepts) != 1:
            return []
        return [Finding(node, f"Class '{node.name}' gathers every member under the one concept '{concepts[0].name}': one heading "
                              "over every member tells a reader nothing. Write no concept line, or gather the members under each "
                              "concept its responsibilities name.")]

    def _check_concept(self, concept: "Node", context: "RuleCheckContext") -> list[Finding]:
        owner = context.graph.edges.direct_parent(concept)
        owner_name = owner.name if owner is not None else ""
        if not context.targets(concept, GROUPS):
            return [Finding(concept, f"Concept '{concept.name}' of '{owner_name}' groups no member: put the members that serve "
                                     "it under it, or take its line out.")]
        named = self._responsibilities(owner)
        if not named or concept.name.casefold() in {name.casefold() for name in named}:
            return []
        return [Finding(concept, f"Concept '{concept.name}' of '{owner_name}' is named by none of its class's responsibilities "
                                 f"({', '.join(named)}). Read whether it is one of them under another name; if it is, name it as "
                                 "the bullet does.", candidate=True)]

    def _responsibilities(self, owner: "Node | None") -> list[str]:
        """The name of each responsibility the bold bullets of the class's language name, without its closing stop."""
        if owner is None:
            return []
        return [found.rstrip(". ") for found in _RESPONSIBILITY.findall(str(owner.get_fact("description") or ""))]
