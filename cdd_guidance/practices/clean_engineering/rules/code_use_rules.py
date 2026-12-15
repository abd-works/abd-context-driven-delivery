"""The rules about unused and disconnected code: a class or an operation nothing uses, one only a call the read could
not join may use, a public operation only its own folder calls, a class joined to others only by inheritance, and a
package of one class. Each asks how files use one another, so each runs over the whole working copy (scope ``all``)
and reads *CodeUse* once for the practice it checks. Each judges a class at the model fidelity as one at the code
fidelity, as the practice states them at the model fidelity."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.earlier_reads import EarlierReads
from harness.graph.practice_rule import SCOPE_ALL
from harness.graph.violation import Finding

from cdd_guidance.practices.clean_engineering.reading.code_read import OTHER_FILES_FACT
from cdd_guidance.practices.clean_engineering.reading.receiver_causes import ON_UNTYPED_VALUES, OTHERWISE, UNRESOLVED_CALLS_FACTS
from cdd_guidance.practices.clean_engineering.rules.code_use import CLASS_EDGES, CodeUse
from cdd_guidance.practices.clean_engineering.rules.production_code_rule import ProductionCodeRule
from cdd_guidance.practices.source_code.code_reach import CodeReach

if TYPE_CHECKING:
    from harness.graph.rule_context import RuleCheckContext
    from harness.graph.rule_reach import ChangeSoFar
    from harness.guidance.guidance import PracticeGuidance

# What each kind of node a rule reports is called in its message.
_KIND = {"OoadClass": "Class", "Operation": "Operation", "Property": "Property"}
# Where a project names the ways it reaches code besides calls and imports, which every message points the reader to.
_WAYS = "the `code_reach` ways its `.context/config.json` names"


class _CodeUseRule(ProductionCodeRule):
    """A rule of how code is used, which checks the whole working copy. It reads which classes, members and folders
    there are, with their names and files, the facts below, the edges below, and what the project's ways reach
    (*CodeReach*), which reads the decorators above each node in its file; no line of a node, and no fact of an edge. A
    refresh runs it again only when one of those changed, or the ways may reach something else
    (``CodeReach.reaches_as_before``); a statement or a comment added to a file changes none of them (card 2f5349326f11).
    ``code_use_reads_heavy_spec`` records what each reads and fails on anything this leaves out."""

    scope = SCOPE_ALL
    reads = EarlierReads(
        facts=frozenset({
            "is_setter", "is_property", "is_private", "bases", "public_classes", "imported_classes_by_file", "imported_classes_outside",
            OTHER_FILES_FACT, UNRESOLVED_CALLS_FACTS[ON_UNTYPED_VALUES], UNRESOLVED_CALLS_FACTS[OTHERWISE],
        }),
        edge_kinds=frozenset({*CLASS_EDGES, "realizes", "invokes", "properties", "owns", "relative"}),
        edge_fact_kinds=frozenset(),
        lines_in=frozenset(),
    )

    def changed_by(self, change: ChangeSoFar, practice: PracticeGuidance) -> bool:
        return super().changed_by(change, practice) or not CodeReach.of(practice.reading.graph).reaches_as_before(practice.reading.in_graph)


class DeleteUnusedClasses(_CodeUseRule):
    """A production class no other class uses, which uses no other class, which no member of another class or module
    function calls into, and which no way the project reaches code reaches: no use, delete it with its specs."""

    slug = "delete-unused-classes"
    node_types = ("OoadClass",)

    def check_practice(self, context: RuleCheckContext) -> list[Finding]:
        return [
            Finding(node, f"Class '{node.name}': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of {_WAYS} reaches it.")
            for node in context.worked_out(CodeUse).unused_classes()
        ]


class DeleteUnusedOperations(_CodeUseRule):
    """A public production operation of a used class that nothing calls, through its class or its family, and that no
    way the project reaches code reaches: no use, delete it with its specs."""

    slug = "delete-unused-operations"
    node_types = ("Operation", "Property")

    def check_practice(self, context: RuleCheckContext) -> list[Finding]:
        return [
            Finding(node, f"{_KIND[node.type]} '{node.name}': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of {_WAYS} reaches it.")
            for node in context.worked_out(CodeUse).unused_operations()
        ]


class CheckUseTheGraphCannotSee(_CodeUseRule):
    """A class or a public operation nothing the graph sees uses, which a call the read could not join may reach: a
    call on a value no type says, near it. The graph cannot tell whether that call reaches it, so it requires a judge:
    whoever reads the calls deletes it when none does."""

    slug = "check-use-the-graph-cannot-see"
    requires_judge = True
    node_types = ("OoadClass", "Operation", "Property")

    def check_practice(self, context: RuleCheckContext) -> list[Finding]:
        use = context.worked_out(CodeUse)
        listed = [*use.classes_unseen_calls_may_use(), *use.operations_unseen_calls_may_reach()]
        return [Finding(node, self._said(node, use)) for node in listed]

    def _said(self, node, use: CodeUse) -> str:
        kind = _KIND[node.type]
        unseen = use.unseen_calls_reaching(node)
        why = (f"{unseen} calls in the files that could reach it are made on values no type says, and one may reach it"
            if unseen else "another file imports its name, but the read joined no call to it")
        return f"{kind} '{node.name}': no use the graph can see, but {why}. Read them, and delete it with its specs if none reaches it."


class MakeModuleOnlyOperationsPrivate(_CodeUseRule):
    """A public operation of a class on its module's seam that only code inside the module calls, which no way the
    project reaches code reaches, and which overrides nothing: the module's seam is wider than its use. Whether to make it private, or whether another
    module should call it, is a reading, so it requires a judge."""

    slug = "make-module-only-operations-private"
    requires_judge = True
    node_types = ("Operation",)

    def check_practice(self, context: RuleCheckContext) -> list[Finding]:
        return [
            Finding(node, f"Operation '{node.name}': public on a class its module shows other modules, but only code inside the module calls it. "
                "Make it private to the module, or say which other module should call it.")
            for node in context.worked_out(CodeUse).operations_called_only_in_their_module()
        ]


class ConnectDisconnectedClasses(_CodeUseRule):
    """A used class joined to other classes only by inheritance, or by nothing: no class of its family holds, is
    handed, creates, calls or reads another, or is held or reached by one. Either the model misses a relationship, or
    the class is a helper callers hand data to instead of an object its owner holds; which, needs a reading."""

    slug = "connect-disconnected-classes"
    requires_judge = True
    node_types = ("OoadClass",)

    def check_practice(self, context: RuleCheckContext) -> list[Finding]:
        return [Finding(node, self._said(node.name, family)) for node, family in context.worked_out(CodeUse).disconnected_classes()]

    def _said(self, name: str, family: list) -> str:
        joined = f"joined to other classes only by inheritance ({', '.join(sorted(member.name for member in family))})" if family else "joined to no other class"
        return (f"Class '{name}': {joined}. Name the class that owns it, and make it a part (composition) or a held collaborator "
            "(association) of that class, or say why it stands alone.")


class MergeOneClassPackages(_CodeUseRule):
    """A package, a folder with no module card of its own, that holds one class, no folder, and no file beside its
    source but a README; a folder that keeps a document or template beside its class is more than the class. A package groups
    cohesive classes; one class alone is unused (delete), part of a bigger package (merge), or not fully modelled,
    which needs a reading."""

    slug = "merge-one-class-packages"
    requires_judge = True
    node_types = ("Package",)

    def check_practice(self, context: RuleCheckContext) -> list[Finding]:
        return [
            Finding(package, f"Package '{package.name}': holds only the class {held.name}. Merge it into the package or module it belongs "
                "with, delete it if nothing uses it, or model the classes it is missing.")
            for package, held in context.worked_out(CodeUse).one_class_packages()
        ]


CODE_USE_RULES: tuple = (
    DeleteUnusedClasses(),
    DeleteUnusedOperations(),
    CheckUseTheGraphCannotSee(),
    MakeModuleOnlyOperationsPrivate(),
    ConnectDisconnectedClasses(),
    MergeOneClassPackages(),
)
