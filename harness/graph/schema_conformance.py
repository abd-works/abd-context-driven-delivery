"""ConformsToSchema. The framework's own graph rule, which every practice checks on every graph build: content conforms
to its schema, so every node has each relationship its schema type requires, up to the fidelity being worked, and leads to
one node by each relationship the schema lets lead to one.

A practice's schema, with the schemas of the patterns its graph applies, says which relationships each of its types
requires (*RequiredRelationship*, made by ``PracticeSchema.requirements``), and which lead to one node at most
(*SingleRelationship*, made by ``PracticeSchema.limits``). The rule is on for every practice without a
schema naming it in a ``rules:`` block: the graph's pattern overlays add it to the checks of every practice
(``PatternOverlays.checks_of``), and the practice's schema gives it to every node type and gives it its prose.
"""

from __future__ import annotations

import weakref
from dataclasses import dataclass
from typing import TYPE_CHECKING

from harness.graph.earlier_reads import EarlierReads
from harness.graph.practice_rule import PracticeGraphRule
from harness.graph.practice_node_types import NODE_TYPE_TABLES
from harness.graph.schema_edges import SchemaKey
from harness.graph.violation import Finding
from harness.guidance.rule import Rule

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_context import RuleCheckContext
    from harness.graph.rule_reach import ChangeSoFar
    from harness.guidance.guidance import PracticeGuidance


EXEMPT_FACT = "exempt_relationships"
"""The fact in which a practice's reader names the relationships one node is not held to, such as an abstract member's
``invokes``: the reader knows what the node is; the schema only says what its type requires."""

UNREAD_FACT = "unread_relationships"
"""The fact in which a reader or overlay names the relationships of one node whose far end may be in files the graph has
not read, such as a domain class's ``testedBy`` while story tests are still unread: one it lacks is reported as not read,
a candidate for the AI judge, never as missing."""


@dataclass(frozen=True)
class JudgedRelationship:
    """One relationship a schema type gives its nodes, as the rule judges it: the owner type, the field naming the
    relationship, the node types it may lead to, and the schema that writes it (``clean_engineering practice``,
    ``lern_domain_driven pattern``)."""

    owner: SchemaKey
    field: str
    targets: tuple[str, ...]
    source: str

    def findings(self, context: RuleCheckContext) -> list[Finding]:
        """Each node of the owner type that breaks it (``fault_of``), with what it breaks; none when the graph cannot
        judge it."""
        if not self.judged_in(context):
            return []
        faults = ((node, self.fault_of(node, context)) for node in self.owners(context))
        return [Finding(node, fault) for node, fault in faults if fault]

    def judged_in(self, context: RuleCheckContext) -> bool:
        """Whether the graph can judge it: some practice open in the graph names one of its target types. A link into a
        practice the graph does not read, such as a step's invokes while the session has Clean Engineering off, has no
        node to lead to, so it is left to the AI judge, as on a load of named files."""
        return not context.read_node_types.isdisjoint(self.targets)

    def owners(self, context: RuleCheckContext) -> list[Node]:
        """The checked practice's nodes of the owner type, read as either of its node types; a step's phase key
        (``when``) holds a ``Step`` only when the step is of that phase."""
        return [node for node_type in self.owner.node_types for node in context.nodes(node_type) if self.owns(node)]

    def owns(self, node: Node) -> bool:
        """Whether node is of the owner type (``owners``)."""
        phase = self.owner.phase
        if node.type not in self.owner.node_types:
            return False
        return not phase or node.type != self.owner.node_type or node.get_fact("phase", "") == phase

    def led_to(self, node: Node, context: RuleCheckContext) -> list[Node]:
        """Each node of a target type an edge of the field leads node to, or, for a child list, node holds under any kind
        its practice records it."""
        linked = context.held_by(node) if NODE_TYPE_TABLES.is_child_list(self.field) else context.targets(node, self.field)
        return [target for target in linked if target.type in self.targets]

    def fault_of(self, node: Node, context: RuleCheckContext) -> str:
        """What node breaks of this relationship, as a finding says it; empty when it breaks nothing."""
        raise NotImplementedError


@dataclass(frozen=True)
class SingleRelationship(JudgedRelationship):
    """One relationship a schema lets lead a node to one node at most."""

    def fault_of(self, node: Node, context: RuleCheckContext) -> str:
        """The nodes node leads to by this relationship when they are more than one; none otherwise."""
        names = [target.name for target in {target.node_id: target for target in self.led_to(node, context)}.values()]
        if len(names) < 2:
            return ""
        return (
            f"{node.type} '{node.name}' leads by {self.field} to {len(names)} nodes, {', '.join(names[:-1])} and {names[-1]}, "
            f"and the {self.source} schema lets it lead to one."
        )


@dataclass(frozen=True)
class CountedRelationship(JudgedRelationship):
    """One relationship a schema writes a cardinality for (``operations: cddAgenticOperation [1..*]``), with the count
    it allows, the types as the schema writes them, and whether it narrows an attribute of the base type (its comment
    starts ``from``). A node breaks it by leading to a node of a type it does not name, or, once it leads to one of
    them, by leading to fewer or more than the count: no node at all is *RequiredRelationship*'s finding, and more than
    one where the count allows one is *SingleRelationship*'s."""

    at_least: int
    at_most: int | None
    written: str
    narrowed: bool

    def judged_in(self, context: RuleCheckContext) -> bool:
        """Always: a node it leads to is in the graph, whatever practices are open."""
        return True

    def findings(self, context: RuleCheckContext) -> list[Finding]:
        """For each node of the owner type, its count outside the cardinality, then each node it leads to of a type the
        relationship does not name."""
        found: list[Finding] = []
        for node in self.owners(context):
            counted = self.fault_of(node, context)
            found.extend([Finding(node, counted)] if counted else [])
            found.extend(Finding(node, self._type_fault(node, target)) for target in self._untyped(node, context))
        return found

    def fault_of(self, node: Node, context: RuleCheckContext) -> str:
        """How many nodes node leads to when that is outside the cardinality and not another check's finding (the class
        docstring); empty otherwise."""
        names = [target.name for target in {target.node_id: target for target in self.led_to(node, context)}.values()]
        count = len(names)
        too_few = 0 < count < self.at_least
        too_many = self.at_most is not None and self.at_most > 1 and count > self.at_most
        if not (too_few or too_many):
            return ""
        led = names[0] if count == 1 else f"{', '.join(names[:-1])} and {names[-1]}"
        return f"{node.type} '{node.name}' leads by {self.field} to {count} {'node' if count == 1 else 'nodes'}, {led}, and the {self.source} schema asks for {self._count_said}."

    @property
    def _count_said(self) -> str:
        if self.at_most == self.at_least:
            return str(self.at_least)
        if self.at_most is None:
            return f"{self.at_least} or more"
        return f"{self.at_least} to {self.at_most}"

    def _untyped(self, node: Node, context: RuleCheckContext) -> list[Node]:
        """Each node an edge of the field leads node to that is of none of the types the relationship names."""
        return [target for target in context.targets(node, self.field) if target.type not in self.targets]

    def _type_fault(self, node: Node, target: Node) -> str:
        allowed = f"narrows {self.field} from the base type to" if self.narrowed else f"lets {self.field} lead only to"
        return f"{node.type} '{node.name}' leads by {self.field} to {target.type} '{target.name}', and the {self.source} schema {allowed} {self.written}."


@dataclass(frozen=True)
class RequiredRelationship(JudgedRelationship):
    """One relationship a schema type requires of its nodes, with the stage of the fidelity that creates the owner and
    the earliest target; a stage is none when no schema says which fidelity creates the type."""

    owner_stage: int | None
    target_stage: int | None

    def required_at(self, current_stage: int | None) -> bool:
        """Whether a node must have it while its practice works at current_stage: when its target is created by then;
        with no current fidelity, only when the target is created at the owner's own fidelity. A target no schema gives
        a fidelity is always required."""
        if self.target_stage is None:
            return True
        if current_stage is None:
            return self.target_stage == self.owner_stage
        return self.target_stage <= current_stage

    def is_asked_of(self, node: Node) -> bool:
        """Whether node, one of the owner type, is held to it: its practice's reader names it on none that is not
        (``EXEMPT_FACT``), such as an example in an area of the story map no model is written for."""
        return self.field not in (node.get_fact(EXEMPT_FACT) or [])

    def findings(self, context: RuleCheckContext) -> list[Finding]:
        """Each node of the owner type that lacks it; one whose far end may be in files the graph has not read
        (``is_unread``) is a candidate, said as not read."""
        if not self.judged_in(context):
            return []
        faults = ((node, self.fault_of(node, context)) for node in self.owners(context))
        return [Finding(node, fault, candidate=self.is_unread(node)) for node, fault in faults if fault]

    def is_unread(self, node: Node) -> bool:
        """Whether what could hold this relationship of node is in files the graph has not read (``UNREAD_FACT``)."""
        return self.field in (node.get_fact(UNREAD_FACT) or [])

    def fault_of(self, node: Node, context: RuleCheckContext) -> str:
        """What node lacks of this relationship: none when it is not held to it (``is_asked_of``), or leads to a node of a
        target type (``led_to``); not read, rather than missing, when what could hold it is unread (``is_unread``)."""
        if not self.is_asked_of(node) or self.led_to(node, context):
            return ""
        if self.is_unread(node):
            return (
                f"{node.type} '{node.name}' has no {self.field} relationship to {' | '.join(self.targets)} among the files the graph "
                f"has read, which the {self.source} schema requires; the files that could hold one are not read."
            )
        return (
            f"{node.type} '{node.name}' has no {self.field} relationship to {' | '.join(self.targets)}, "
            f"which the {self.source} schema requires."
        )


class ConformsToSchema(PracticeGraphRule):
    """Every node has each relationship its schema type requires, up to the fidelity its practice works at now, and leads
    to one node by each its schema lets lead to one."""

    slug = "conforms-to-schema"
    rule = Rule(
        slug=slug,
        body=(
            "Content conforms to its schema: every node has each relationship its schema type requires, up to the "
            "fidelity being worked. It checks only what the schema requires (a field written `name?:` is optional) and "
            "only for the fidelities worked so far: a relationship whose target a later fidelity creates is not "
            "required yet. A relationship the schema writes alone, such as `root: entityRoot`, leads to one node, so a "
            "node that leads to two by it is reported at every fidelity; one written as a list, such as "
            "`consumers: [aggregate]`, leads to any number. Validate keeps only the findings inside the work's scope: the session's stories and "
            "everything under them, and the files the call names. It runs only on a graph that holds the session's whole "
            "working copy across its practices, so links across practices are judged; on a load of named files alone, "
            "or for a link into a practice the graph does not read (a step's invokes while Clean Engineering is off), "
            "the AI judge weighs them."
        ),
    )
    # It reads the phase and exempt relationships of its practice's nodes and the ends of every edge they keep: an edge
    # is kept on its parent's practice, so the edges leaving them are the practice's own.
    reads = EarlierReads(frozenset({"phase", EXEMPT_FACT}), edge_kinds=None)

    def __init__(self) -> None:
        # What each practice was last checked against (``_checked_against``), by the practice, so a refresh after its
        # fidelity, or the practices the graph holds, changed checks it again though no node did.
        self._checked: weakref.WeakKeyDictionary[PracticeGuidance, tuple] = weakref.WeakKeyDictionary()

    def changed_by(self, change: ChangeSoFar, practice: PracticeGuidance) -> bool:
        """Whether a refresh changed what the check reads (``reads``), or what it last checked practice against."""
        return self._checked.get(practice) != self._checked_against(practice) or super().changed_by(change, practice)

    def applies_to(self, node_type: str) -> bool:
        """Every node type: every type a schema names may require a relationship."""
        return True

    def check_practice(self, context: RuleCheckContext) -> list[Finding]:
        """Each node missing a relationship its schema requires at the practice's current fidelity, with what it lacks,
        and each that leads to more nodes than the one its schema lets it."""
        self._checked[context.practice] = self._checked_against(context.practice)
        if self._reads_only_named_files(context):
            return []
        schema = context.practice.reading.in_graph.rule_run.schema
        return [finding for relationship in (*schema.requirements_due, *schema.limits, *schema.counts) for finding in relationship.findings(context)]

    def _checked_against(self, practice: PracticeGuidance) -> tuple:
        """What the check judges practice against beside its nodes and edges: the stage of the fidelity it works at, which
        relationships are due, whether the graph holds the whole working copy, and the practices it holds, whose types a
        relationship can lead to."""
        graph = practice.reading.graph
        opened = frozenset(graph.practices.opened) if graph is not None else frozenset()
        over_whole = graph is not None and graph.scope.over_whole
        return practice.reading.in_graph.rule_run.schema.current_stage, over_whole, opened

    def _reads_only_named_files(self, context: RuleCheckContext) -> bool:
        """Whether the graph holds only the files a load named (`graph.load_files`), not the session's whole working
        copy: links across practices cannot be judged there, so the AI judge weighs them instead. A refresh of a
        session's graph names files too, but stands on the whole working copy, so it is judged."""
        return not context.graph.scope.over_whole


FRAMEWORK_RULES: dict[str, ConformsToSchema] = {ConformsToSchema.slug: ConformsToSchema()}
"""The graph rules every practice checks, by slug, whatever its schema lists."""
