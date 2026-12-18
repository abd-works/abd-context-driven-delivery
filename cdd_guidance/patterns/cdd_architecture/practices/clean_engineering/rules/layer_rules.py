"""The CDD architecture's layer rules: each reads the facts recorded on the node of a file's layer (a generated file, a
base component, a practice presentation, an app) and reports what it holds that belongs to another layer."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.practice_rule import PracticeGraphRule
from harness.graph.violation import Finding
from cdd_guidance.patterns.cdd_architecture import fact_names

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_context import RuleCheckContext


class GeneratedIsNeverEdited(PracticeGraphRule):
    """A file written by hand among the generated files is lost at the next install, which writes the folder again."""

    slug = "generated-is-never-edited"
    node_types = ("ArchGeneratedFile",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if not node.get_fact(fact_names.WRITTEN_BY_HAND, False):
            return []
        return [Finding(node, f"{node.source.file}: sits among the generated files without the installer's header; put it in the practice's web package, or change the Python and install again.")]


class BaseComponentsOwnNodeBehaviour(PracticeGraphRule):
    """A base component built on an app or a presentation behaves as that one app does, not the same for every app."""

    slug = "base-components-own-node-behaviour"
    node_types = ("ArchBaseComponent",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        return [
            Finding(node, f"{node.source.file}:{line}: `{code}` builds a base component on an app or a presentation; the apps and presentations are built on it.")
            for line, code in node.get_fact(fact_names.IMPORTS_ABOVE, [])
        ]


class PresentationHoldsNoLogic(PracticeGraphRule):
    """A presentation that reads or reads again does what every other app showing the node does differently."""

    slug = "presentation-holds-no-logic"
    node_types = ("ArchPracticePresentation",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        return [
            Finding(node, f"{node.source.file}:{line}: `{code}` reads a node, names a tool or reads again in a presentation; move it to the practice's base component.")
            for line, code in node.get_fact(fact_names.NODE_LOGIC, [])
        ]


class AppHoldsPageAndLayoutOnly(PracticeGraphRule):
    """A read of a node written in an app behaves differently from the same read in every other app."""

    slug = "app-holds-page-and-layout-only"
    node_types = ("ArchApp",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        return [
            Finding(node, f"{node.source.file}:{line}: `{code}` reads a node or names a tool in an app; the base components read nodes, and a generated client calls each tool.")
            for line, code in node.get_fact(fact_names.NODE_LOGIC, [])
        ]


class AppImportsThePresentation(PracticeGraphRule):
    """An app that imports a practice's generated file ties itself to the generated layer, so a change is made twice."""

    slug = "app-imports-the-presentation"
    node_types = ("ArchApp",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        return [
            Finding(node, f"{node.source.file}:{line}: `{code}` imports a practice's generated file; import the practice's presentation, or a generated client or view through @cdd/.")
            for line, code in node.get_fact(fact_names.GENERATED_IMPORTS, [])
        ]
