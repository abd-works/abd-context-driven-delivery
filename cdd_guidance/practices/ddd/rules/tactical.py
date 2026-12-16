"""DDD tactical rules — read the facts each building block records on its graph node (a *BuildingBlock*, which works
them out from the class it is; a saved graph keeps them)."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model import CONSTRUCTOR_NAMES
from cdd_guidance.practices.ddd.model.stereotypes import BUILDING_BLOCK_KINDS
from harness.graph.practice_rule import PracticeGraphRule
from harness.graph.violation import Finding

if TYPE_CHECKING:
    from harness.graph.edge import EdgeIndex
    from harness.graph.graph import Node
    from harness.graph.rule_context import RuleCheckContext

_TECHNICAL_SUFFIXES = frozenset({"result", "response", "dto", "request"})
_AGENT_NOUNS = frozenset({"manager", "helper", "processor", "handler", "controller"})
_CAMEL = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])")
# DDD's code fidelity: a rule only it holds judges a building block whose class has a body, never one at the model.
_TACTICS = "tactics"
# What a block refers to another by, in the domain model and through the class it is.
_REFERENCES = ("dependsOn", "associates")
# What an operation returns: the class its code's return type names, or the block a model card's return names.
_RETURNS = ("returns", "returnType")


class PrivateMethodNaming(PracticeGraphRule):
    slug = "private-method-naming"
    node_types = BUILDING_BLOCK_KINDS

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if not node.is_read_at(_TACTICS):
            return []
        if node.name.startswith("_"):
            return [Finding(node, f"Domain type name {node.name!r} should not start with '_'.")]
        return [Finding(node, message) for message in [
            f"Operation '{name}' on '{node.name}' reaches into another object's private API."
            for name in node.get_fact("peer_private_operations", [])
        ] + [
            f"Operation '{name}' on '{node.name}' should be private (prefix with '_')."
            for name in node.get_fact("public_derive_operations", [])
        ]]


class FlaccidDataObject(PracticeGraphRule):
    slug = "flaccid-data-object-no-behavior"
    node_types = ("EntityRoot", "Entity")

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if node.type == "ValueObject" or not node.has_fact("operation_shapes"):
            return []
        public_ops = [name for name in node.get_fact("public_operation_names", []) if name not in CONSTRUCTOR_NAMES]
        props = len(node.get_fact("property_names", [])) or len(context.targets(node, "properties"))
        if props and not public_ops:
            return [Finding(node, f"{node.type} '{node.name}' has properties but no public operations.")]
        return []


class EveryClassCarriesDddStereotype(PracticeGraphRule):
    """An aggregate's folder holds its domain classes. The graph makes a building block of each class whose stereotype
    or name says which block it is, and keeps on the aggregate the production classes in its folder it made none of
    (`bare_classes`): each carries neither."""

    slug = "every-class-carries-ddd-stereotype"
    node_types = ("Aggregate",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        return [
            Finding(node, f"Class '{name}' in aggregate '{node.name}' lacks a DDD stereotype "
            f"(<<Entity>>, <<Repository>>, or code @entity / @repository on the class).")
            for name in node.get_fact("bare_classes", [])
        ]


class DomainConceptsNotTechnicalNames(PracticeGraphRule):
    """An aggregate is named for its folder, so a folder named for a manager or a helper names a technical concept."""

    slug = "domain-concepts-not-technical-names"
    requires_judge = True
    node_types = BUILDING_BLOCK_KINDS + ("Aggregate",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        """A name whose last word is a technical one (a result, a response) or that names an agent noun (a manager, a
        helper) names the code, not a domain concept."""
        tokens = [token.lower() for token in _CAMEL.findall(node.name or "") if token]
        if tokens and (tokens[-1] in _TECHNICAL_SUFFIXES or any(token in _AGENT_NOUNS for token in tokens)):
            return [Finding(node, f"Class '{node.name}' uses a technical name instead of a domain concept.")]
        return []


class ServiceIsHomeless(PracticeGraphRule):
    slug = "service-is-homeless"
    node_types = ("DomainService",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if not node.is_read_at(_TACTICS) or not node.get_fact("named_for_its_kind", False):
            return []
        for name in node.get_fact("delegating_operations", []):
            return [Finding(node, f"Domain service '{node.name}' only delegates '{name}' to another type; move it onto that aggregate.")]
        return []


class RepositoryIsCollectionLifecycle(PracticeGraphRule):
    slug = "repository-is-collection-lifecycle"
    requires_judge = True
    node_types = ("Repository",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if not node.get_fact("named_for_its_kind", False) or not node.has_fact("operation_shapes"):
            return []
        if node.get_fact("lifecycle_operations", []):
            return []
        public = node.get_fact("public_operation_names", [])
        if not public:
            return [Finding(node, f"Repository '{node.name}' exposes no collection lifecycle operations (add, find, remove, …).")]
        if len(public) == 1 and public[0].lower() in {"persist", "save", "store"}:
            return [Finding(node, f"Repository '{node.name}' only '{public[0]}'; model find/add/remove for the aggregate collection.")]
        return []


class ExactlyOneRoot(PracticeGraphRule):
    """An aggregate is entered by one root: an aggregate that holds two, or holds building blocks and no root, is
    reported, naming them. One that holds nothing yet, as a bounded-context map draws it, waits for the model."""

    slug = "exactly-one-root"
    node_types = ("Aggregate",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        parts = [each for each in context.held_by(node) if each.type in BUILDING_BLOCK_KINDS and each.type != "DomainEvent"]
        roots = sorted({each.name for each in parts if each.type == "EntityRoot"})
        if len(roots) > 1:
            return [Finding(node, f"Aggregate '{node.name}' has {len(roots)} roots, {', '.join(roots)}; an aggregate is entered by one root, so keep one with aggregate.change_root, which makes the others entities it holds, or make them aggregates of their own.")]
        if parts and not roots:
            held = sorted({each.name for each in parts})
            return [Finding(node, f"Aggregate '{node.name}' holds {', '.join(held)} and no root; make the one they are reached through its <<Aggregate Root>>.")]
        return []


class MembersComposedByRoot(PracticeGraphRule):
    """An aggregate is entered by its root alone: a building block that refers to an entity inside another aggregate, by a member's type, a return, a call or an association, in the domain model or in code, is reported, naming that aggregate's root. A value object is copied, not reached, so naming its type reaches nothing inside."""

    slug: str = "members-composed-by-root"
    node_types: tuple[str, ...] = BUILDING_BLOCK_KINDS

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        """An entity no aggregate holds, such as a block kept with none, has no root to refer to, so it is passed over."""
        edges = context.practice.reading.in_graph.edge_index
        own = edges.direct_parent(node)
        outside = [entity for entity in self._entities_referred(node, context) if edges.direct_parent(entity) not in (None, own)]
        return [self._reached(node, entity, edges) for entity in outside]

    def _entities_referred(self, node: Node, context: RuleCheckContext) -> list[Node]:
        """The entities this block refers to: the targets of its own dependsOn and associates, and of the class it is
        (``isA``), and the classes its operations return, each taken as the building block it is."""
        classes = [node, *context.targets(node, "isA")]
        referred = [target for each in classes for kind in _REFERENCES for target in context.targets(each, kind)]
        operations = [each for holder in classes for each in context.targets(holder, "owns") if each.type == "Operation"]
        returned = [target for operation in operations for kind in _RETURNS for target in context.targets(operation, kind)]
        blocks = [self._block_of(target, context) for target in [*referred, *returned]]
        return list(dict.fromkeys(block for block in blocks if block is not None and block.type == "Entity" and block is not node))

    def _block_of(self, target: Node, context: RuleCheckContext) -> Node | None:
        """A building block is itself; a class is the block that reaches it by ``isA``, or none."""
        if target.type in BUILDING_BLOCK_KINDS:
            return target
        index = context.practice.reading.in_graph.edge_index
        return next((edge.parent for edge in index.reaching(target) if edge.kind == "isA"), None)

    def _reached(self, node: Node, entity: Node, edges: EdgeIndex) -> Finding:
        aggregate = edges.direct_parent(entity)
        root = next((each for each in edges.direct_children(aggregate) if each.type == "EntityRoot"), None)
        through = f"its root, {root.name}" if root is not None else "its root"
        refer_to = root.name if root is not None else "the root"
        return Finding(node, f"'{node.name}' refers to {entity.name}, which is inside aggregate '{aggregate.name}' and reached only through {through}; refer to {refer_to} and hold {entity.name} by its identity, so the root's rules guard every change to it.")


class OneRepositoryPerRoot(PracticeGraphRule):
    """A repository keeps one aggregate root, and a root is kept by one repository: the graph links each repository to
    what its operations load (``accesses``), so a repository that loads an entity inside an aggregate, or two
    repositories that load one root, are reported on the repository and on the root."""

    slug = "one-repository-per-root"
    node_types = ("Repository", "EntityRoot")

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if node.type == "EntityRoot":
            keeping = sorted(edge.parent.name for edge in context.edges("accesses") if edge.child is node)
            if len(keeping) < 2:
                return []
            return [Finding(node, f"Root '{node.name}' is kept by {len(keeping)} repositories, {', '.join(keeping)}; a root has one repository, so keep one and remove the others.")]
        kept = context.targets(node, "accesses")
        inside = [each.name for each in kept if each.type != "EntityRoot"]
        roots = [each.name for each in kept if each.type == "EntityRoot"]
        found = [Finding(node, f"Repository '{node.name}' keeps {name}, which is inside its aggregate; a repository keeps only the aggregate's root, and the root reaches {name}.") for name in inside]
        if len(roots) > 1:
            found.append(Finding(node, f"Repository '{node.name}' keeps {len(roots)} roots, {', '.join(sorted(roots))}; a repository keeps one."))
        return found


class LoadWithIdentityInHand(PracticeGraphRule):
    slug = "load-with-identity-in-hand"
    node_types = ("Repository",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        return [
            Finding(node, f"Repository '{node.name}.{name}' must take the identity already in hand.")
            for name in node.get_fact("identity_free_loads", [])
        ]


class NoOrphanedObjects(PracticeGraphRule):
    slug = "no-orphaned-objects"
    node_types = ("EntityRoot", "Entity", "ValueObject")

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        """A type is related when another class shares its module, or when it depends on another building block or one
        depends on it, as the classes a domain model's cards compose, aggregate, associate with, or type a member by."""
        if not node.has_fact("peer_names"):
            return []
        if len(node.get_fact("peer_names")) > 1 or self._depends_either_way(node, context) or self._extends_either_way(node, context):
            return []
        return [Finding(node, f"Domain type '{node.name}' has no relationship to other concepts in this module.")]

    def _depends_either_way(self, node: Node, context: RuleCheckContext) -> bool:
        return any((edge.parent is node) != (edge.child is node) for edge in context.edges("dependsOn"))

    def _extends_either_way(self, node: Node, context: RuleCheckContext) -> bool:
        """Whether the type, or the class it is (``isA``), extends another class or is extended by one (``baseClass``):
        a generalisation is a relationship, the one shared-identity-is-generalisation asks a kind of another type for.
        A card's base is already among what it depends on (``dependsOn``)."""
        for each in [node, *context.targets(node, "isA")]:
            index = each.practice.reading.in_graph.edge_index
            if context.targets(each, "baseClass") or any(edge.kind == "baseClass" for edge in index.reaching(each)):
                return True
        return False


class ScreenInterfaceNotADomainObject(PracticeGraphRule):
    slug = "screen-interface-not-a-domain-object"
    requires_judge = True
    node_types = ("EntityRoot", "Entity", "ValueObject", "DomainService")

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if not node.has_fact("operation_shapes") or not node.get_fact("drives_a_screen", False):
            return []
        return [Finding(node, f"'{node.name}' behaves like a UI driver (open/isShowing); put the action on the owning aggregate.")]


class DomainOperationsCallNoRepository(PracticeGraphRule):
    """The flow a scenario realizes loads each aggregate from its repository, calls the domain operation, and stores
    the aggregate back. A domain operation that calls a repository, its own aggregate's or another's, hides the storage
    its behaviour depends on, so it cannot run without it: the flow loads the aggregate and hands it to the operation."""

    slug = "domain-operations-call-no-repository"
    node_types = ("EntityRoot", "Entity", "ValueObject")

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        return [
            Finding(node, f"Domain operation '{node.name}.{operation}' calls a repository ({call!r}): call the repository "
            "from the flow that calls the operation, and hand the operation the aggregate the flow loads.")
            for operation, call in node.get_fact("repository_calls", [])
        ]
