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
# The edges from a class to its properties and to its operations, each in the order its file writes them.
_MEMBER_PARTS = ("properties", "owns")
# A responsibility bullet in a class's language, named in bold: `- **Placing the Order.** The Cart ...`.
# The short words a title keeps small unless it starts with one: articles, conjunctions and short prepositions.
_SMALL_WORDS = frozenset(("a", "an", "the", "and", "but", "or", "nor", "for", "so", "yet", "as", "at", "by", "in", "of", "off",
                          "on", "per", "to", "up", "via", "from", "into", "onto", "with"))
_RESPONSIBILITY = re.compile(r"^\s*[-*]\s+\*\*(.+?)\*\*", re.MULTILINE)


class GatherMembersByConcept(ProductionCodeRule):
    """A class that writes exactly one concept is reported, since one heading over every member tells a reader nothing,
    and so is a concept that groups no member. The members a class writes before its first concept are its identity,
    which serve no concept, and pass; a member that serves no concept written after one, below a `----` or an empty
    `//` between groups or after the last, is reported, since a reader cannot tell which part of the class it serves.
    Concept names are title case and written once: every format reads `// stock` under `// Stock` as one concept, which
    is reported with each other spelling, and so is a concept whose name is not in title case: each word starts with a
    capital, except a short word such as `the`, `of` or `a` after the first, which stays small (`Placing the Order`). Whether a
    concept's name is one of its class's responsibilities takes a reading: a concept whose name is none of the bold
    bullets of its class's language is listed for a judge."""

    slug = "gather-members-by-concept"
    node_types = ("OoadClass", "Concept")

    def check_production(self, node: "Node", context: "RuleCheckContext") -> list[Finding]:
        if node.type == "Concept":
            return self._check_concept(node, context)
        concepts = context.targets(node, _CONCEPTS)
        found = [Finding(node, f"Member '{member.name}' of '{node.name}' is written after the concept '{above.name}' but serves no "
                               "concept: put it under the concept it serves, or move it above the first concept with the "
                               "class's identity.") for member, above in self._outside_every_group(node, concepts, context)]
        if len(concepts) != 1:
            return found
        return [Finding(node, f"Class '{node.name}' gathers every member under the one concept '{concepts[0].name}': one heading "
                              "over every member tells a reader nothing. Write no concept line, or gather the members under each "
                              "concept its responsibilities name."), *found]

    def _outside_every_group(self, node: "Node", concepts: list, context: "RuleCheckContext") -> list:
        """Each member of the class a person wrote outside every group, with the concept written above it: the nearest
        member of its part (the class's properties, or its operations) that serves one, else the class's last concept."""
        serves = {id(member): concept for concept in concepts for member in context.targets(concept, GROUPS)}
        found = []
        for part in _MEMBER_PARTS:
            above = None
            for member in context.targets(node, part):
                above = serves.get(id(member), above)
                if member.get_fact("outside_groups") and concepts:
                    found.append((member, above or concepts[-1]))
        return found

    def _check_concept(self, concept: "Node", context: "RuleCheckContext") -> list[Finding]:
        owner = context.graph.edges.direct_parent(concept)
        owner_name = owner.name if owner is not None else ""
        if not context.targets(concept, GROUPS):
            return [Finding(concept, f"Concept '{concept.name}' of '{owner_name}' groups no member: put the members that serve "
                                     "it under it, or take its line out.")]
        found = [Finding(concept, f"Concept '{concept.name}' of '{owner_name}' is also written as "
                                  f"{', '.join(repr(spelling) for spelling in spellings)}: a concept is one group, written once "
                                  f"under one name in title case. Gather its members under one '{concept.name}' line.")
                 for spellings in [concept.get_fact("also_written_as") or []] if spellings]
        titled = self._title_cased(concept.name)
        if concept.name != titled:
            found.append(Finding(concept, f"Concept '{concept.name}' of '{owner_name}' is not named in title case: write it as "
                                          f"'{titled}', in its line and in its responsibility bullet."))
        named = self._responsibilities(owner)
        if not named or concept.name.casefold() in {name.casefold() for name in named}:
            return found
        return [*found, Finding(concept, f"Concept '{concept.name}' of '{owner_name}' is named by none of its class's responsibilities "
                                 f"({', '.join(named)}). Read whether it is one of them under another name; if it is, name it as "
                                 "the bullet does.", candidate=True)]

    def _title_cased(self, name: str) -> str:
        """name in title case: each word starts with a capital, except a short word after the first (`Placing the Order`)."""
        words = name.split(" ")
        return " ".join([word[:1].upper() + word[1:] if at == 0 or word.lower() not in _SMALL_WORDS else word.lower()
                         for at, word in enumerate(words)])

    def _responsibilities(self, owner: "Node | None") -> list[str]:
        """The name of each responsibility the bold bullets of the class's language name, without its closing stop."""
        if owner is None:
            return []
        return [found.rstrip(". ") for found in _RESPONSIBILITY.findall(str(owner.get_fact("description") or ""))]
