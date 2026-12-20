"""The CDD architecture's layer rules: each reads the facts recorded on the node of a file's layer (a generated file, a
base component, a practice presentation, an app) and reports what it holds that belongs to another layer."""

from __future__ import annotations

from pathlib import PurePosixPath
from typing import TYPE_CHECKING

from harness.graph.earlier_reads import EarlierReads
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


class LogicIsSubTypedOnce(PracticeGraphRule):
    """Two hand-written sub-types of one generated class in a practice are two copies of the logic the generator cannot
    make, and a fix made in one is missing from the other; every presentation builds on the one sub-type."""

    slug = "logic-is-sub-typed-once"
    node_types = ("ArchBaseComponent",)
    reads = EarlierReads(frozenset({fact_names.GENERATED_SUB_TYPES}))

    def check_practice(self, context: RuleCheckContext) -> list[Finding]:
        first: dict[tuple[str, str], str] = {}
        found: list[Finding] = []
        for node in sorted(context.nodes("ArchBaseComponent"), key=lambda each: each.source.file):
            practice = PurePosixPath(node.source.file).parts[:3]
            for line, generated in node.get_fact(fact_names.GENERATED_SUB_TYPES, []):
                held = first.setdefault(("/".join(practice), generated), f"{node.source.file}:{line}")
                if held != f"{node.source.file}:{line}":
                    found.append(Finding(node, f"{node.source.file}:{line}: sub-types {generated}, which {held.rsplit(':', 1)[0]} sub-types already; build on that one sub-type."))
        return found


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
    """A read of a node written in an app behaves differently from the same read in every other app: an app reads no
    node, through the session or a node's generated client, keeps no nodes, reads nothing again on a timer or on the
    window's return, and posts no route by hand.

    Allowed, and so not reported: an app may import a generated client or view through ``@cdd/`` to make it and hand it
    to a base component or place it on the page (cdd_architecture.md, 2026-12-18); it may call the generated client of
    an object that is no practice's node, such as the session's show, a pane's turn_on or a fix's sending, since the
    guidance panel reaches each of its own functions that way (cdd-architecture-exceptions.md, 2026-12-18); a timer
    that only takes a toast away or counts the seconds shown is the page's own; and an app's server serves routes
    (``app.post``) without posting one."""

    slug = "app-holds-page-and-layout-only"
    node_types = ("ArchApp",)
    _SAID = (
        (fact_names.NODE_LOGIC, "reads a node or names a tool in an app; the base components read nodes, and a generated client calls each tool."),
        (fact_names.NODE_CLIENT_CALLS, "calls a node's generated client in an app; the base components read and edit nodes, the app only makes the client and hands it to them."),
        (fact_names.NODE_STORES, "keeps nodes in an app; the base components hold what the graph answered, and an app holds none of it."),
        (fact_names.READS_AGAIN, "reads again on a timer or on window focus in an app; the base components read again only when the graph changed."),
        (fact_names.ROUTES_POSTED, "posts a route by hand in an app; a generated client's operation posts each route."),
    )

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        return [
            Finding(node, f"{node.source.file}:{line}: `{code}` {said}")
            for fact, said in self._SAID
            for line, code in node.get_fact(fact, [])
        ]

    def check_practice(self, context: RuleCheckContext) -> list[Finding]:
        """Once, on the first app, when the working copy has no generated model: without them the check knows fewer node
        types and reads, and an answer smaller for that reason would pass for a clean one (judge theme 6)."""
        for node in sorted(context.nodes("ArchApp"), key=lambda each: each.source.file):
            missing = node.get_fact(fact_names.MODELS_MISSING, "")
            if missing:
                return [Finding(node, f"{node.source.file}: {missing}")]
        return []


class AppImportsThePresentation(PracticeGraphRule):
    """An app that imports a practice's generated file ties itself to the generated layer, so a change is made twice."""

    slug = "app-imports-the-presentation"
    node_types = ("ArchApp",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        return [
            Finding(node, f"{node.source.file}:{line}: `{code}` imports a practice's generated file; import the practice's presentation, or a generated client or view through @cdd/.")
            for line, code in node.get_fact(fact_names.GENERATED_IMPORTS, [])
        ]


class TypeScriptInItsWebPackage(PracticeGraphRule):
    """Domain-oriented packaging: a package's TypeScript sits in the web package beside its Python, ``<package>/web/``,
    with what the install generates in its ``generated/`` folder and each app's presentation in ``web/<app>/``, so the
    knowledge graph, the Files app and the person find a class's code in one place. TypeScript elsewhere in the package,
    or a generated file outside a web package, is code nobody finds beside the Python it belongs to."""

    slug = "typescript-in-its-web-package"
    node_types = ("ArchMisplacedScript",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        return [Finding(node, f"{node.source.file}: {node.get_fact(fact_names.MISPLACED)}.")]
