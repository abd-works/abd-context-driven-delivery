"""The CDD architecture's rules on a practice and on the code that reads its model: each reads the facts recorded on an
architecture node."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.practice_rule import PracticeGraphRule
from harness.graph.violation import Finding
from cdd_guidance.patterns.cdd_architecture import fact_names

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_context import RuleCheckContext

# The sections every practice document holds, in order; PracticeGuidance reads each of them by its heading.
_PRACTICE_SECTIONS = ("Overview", "Guidance", "Shared rules", "Fidelities")


class PracticeHasItsDocument(PracticeGraphRule):
    """A practice whose document is missing, or lacks a section, gives its fidelities and rules nothing to read. A
    practice that builds on another, whose class subclasses that practice's class, reads a section its own document
    lacks from that practice's document, as Agent BDD reads BDD's fidelities, so the section only has to be in one."""

    slug = "practice-has-its-document"
    node_types = ("ArchPractice",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        document = node.get_fact(fact_names.DOCUMENT, "")
        sections = node.get_fact(fact_names.DOCUMENT_SECTIONS, None)
        if sections is None:
            return [Finding(node, f"{node.source.file}: has no document; write {document} with the sections {', '.join(_PRACTICE_SECTIONS)}.")]
        base_document = node.get_fact(fact_names.BASE_DOCUMENT, "")
        base_sections = node.get_fact(fact_names.BASE_DOCUMENT_SECTIONS, None) or []
        missing = [section for section in _PRACTICE_SECTIONS if section not in sections and section not in base_sections]
        if not missing:
            return []
        if base_document:
            return [Finding(node, f"{document}: has no section {', '.join(missing)}, nor does {base_document}, the document of the practice it builds on; add each as a `## ` heading to one of them.")]
        return [Finding(node, f"{document}: has no section {', '.join(missing)}; add each as a `## ` heading.")]


class ModelComesFromTheReading(PracticeGraphRule):
    """A model parsed outside the practice's reading is a second read of a file the knowledge graph already holds, and
    it goes stale the moment the graph refreshes."""

    slug = "model-comes-from-the-reading"
    node_types = ("ArchModelParse",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        return [
            Finding(node, f"{node.source.file}:{line}: `{code}` reads the model's text itself; ask the practice's reading of the session's knowledge graph for it.")
            for line, code in node.get_fact(fact_names.PARSER_CALLS, [])
        ]
