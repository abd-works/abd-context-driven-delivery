"""PracticeSchema. The rule slugs, types, and fidelities one practice's ``model/schema.yaml`` declares, with what each
applied pattern's schema adds.

A type also carries the rules of each type its schema says it is (``is:``), in every practice, and the checks naming
those types run on it: UX's story demo control is a control, so the control's rules run on it. A practice that extends another, such as
DDD building on Clean Engineering, anchors its types to that practice's types with the ``is:`` words the other practice
declares (``class`` is a Clean Engineering class), and its types carry the anchored type's rules too. Each practice
declares what it extends on its *PracticeGuidance* class and its anchor words on its reading part, so the schema reader names no practice.
"""

from __future__ import annotations

from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.pattern_overlays import GraphOverlay
from harness.graph.practice_node_types import NODE_TYPE_TABLES
from harness.graph.schema_conformance import FRAMEWORK_RULES, CountedRelationship, RequiredRelationship, SingleRelationship
from harness.graph.schema_edges import SchemaKey
from harness.guidance.guidance import PracticeGuidance
from harness.guidance.rule import RulesCollection
from harness.guidance.schema import Schema, SchemaRelationship, SchemaType
from harness.guidance.written_blocks import WrittenBlocks

if TYPE_CHECKING:
    from harness.graph.graph import Node

# The field a schema type names the types it hangs under by.
_BACK_EDGE = "belongsTo"


class PracticeSchema:
    """One practice's schema with the applied patterns' schemas on top: which rules each node type carries, which type
    of the extended practice it is, and the fidelities that create it. A practice's part of a graph makes one for each
    set of overlays and keeps it (``practice.reading.in_graph.rule_run.schema_with(overlays)``), so a schema reads only the practice it
    was made for, never another session's practice of the same class."""

    def __init__(self, practice: PracticeGuidance, overlays: tuple[GraphOverlay, ...] = ()) -> None:
        self.practice = practice
        self.key = practice.key
        self.overlays = tuple(overlays)
        # What the applied patterns' schemas add to this practice's.
        self._added = SchemaOverlays(self.key, self.overlays)
        # The schema type that writes each field for each node type, worked out once (``declaring``).
        self._declaring: dict[tuple[str, str], SchemaType | None] = {}
        # The types a node of each node type is, worked out once (``types_it_is``).
        self._types_it_is: dict[str, tuple[str, ...]] = {}

    @cached_property
    def types(self) -> frozenset[str]:
        """Every node type the practice's schema and the patterns' schemas name."""
        found = _type_names(self._base) | self._added.types
        found.update(self._direct_rules)
        return frozenset(found)

    @cached_property
    def _rules(self) -> dict[str, tuple[str, ...]]:
        """Each node type with the rule slugs it carries: its own, those of each type its ``is:`` chain names in this
        practice, and, in a practice that extends another, its anchored type's. Every practice carries them, so a
        subtype such as UX's story demo control runs the rules of the control it is without listing them again."""
        return {node_type: self._carried_rules(node_type) for node_type in sorted(self.types)}

    def types_it_is(self, node_type: str) -> tuple[str, ...]:
        """node_type, then the node type of each type its ``is:`` chain names in this practice, then the extended
        practice's type it is anchored to: every type whose checks run on a node of node_type, so a check naming
        ``Control`` runs on a ``StoryDemoControl``. Each rule of every node asks it, so each answer is kept."""
        if node_type not in self._types_it_is:
            found = [node_type, *(SchemaKey(key).node_type for key in self._supertype_keys(node_type))]
            anchor = self.anchor_type(node_type)
            self._types_it_is[node_type] = tuple(dict.fromkeys([*found, anchor] if anchor else found))
        return self._types_it_is[node_type]

    @cached_property
    def _extended_schema(self) -> PracticeSchema:
        return self._schema_of(self.practice.working_set.extended, self.overlays)

    @cached_property
    def _without_overlays(self) -> PracticeSchema:
        return self if not self.overlays else self._schema_of(self.practice, ())

    def _schema_of(self, practice: PracticeGuidance, overlays: tuple[GraphOverlay, ...]) -> PracticeSchema:
        """practice's schema with overlays, as its part of the graph keeps it; one of its own for a practice no graph
        holds."""
        part = practice.reading.in_graph
        return part.rule_run.schema_with(overlays) if part is not None else PracticeSchema(practice, overlays)

    def for_node(self, node: Node) -> PracticeSchema:
        """This schema with only the overlays that add their rules to node, as its practice's part of the graph keeps it:
        a Python class carries none of the rules of LERN, which is constrained to TypeScript."""
        kept = tuple(overlay for overlay in self.overlays if overlay.adds_rules_to(node))
        return self if kept == self.overlays else self._schema_of(self.practice, kept)

    def slugs_for(self, node_type: str) -> tuple[str, ...]:
        """The rule slugs a node of this type carries, with those of each type its practice says it also carries."""
        table = self._rules
        listed = self.practice.reading.rule_types.get(node_type, ())
        return _merged(table.get(node_type, ()), *(table.get(other, ()) for other in listed), tuple(FRAMEWORK_RULES))

    def anchor_type(self, node_type: str) -> str | None:
        """The extended practice's type this node type is, such as ``OoadClass`` for a DDD entity; a practice's own
        anchor type is itself."""
        own = self.practice.reading.anchor_types
        if own:
            return node_type if node_type in own.values() else None
        anchors = self._anchor_words
        words = (self._local_supertypes.get(key, "") for key in (*self._keys_of(node_type), *self._supertype_keys(node_type)))
        return next((anchors[word] for word in words if word in anchors), None)

    def declaring(self, node_type: str, field: str) -> SchemaType | None:
        """The schema type that writes field for a node of node_type: its own type, else the nearest type its ``is:``
        chain in this practice reaches, in the practice's schema or a pattern's; none when none writes it. A step is
        named by its place because ``step`` says so, and a Given is a step. Every level of every node's path asks it, so
        each answer is worked out once and kept, as the schema's other tables are (card 2f5349326f11)."""
        asked = (node_type, field)
        if asked not in self._declaring:
            self._declaring[asked] = self._found_declaring(node_type, field)
        return self._declaring[asked]

    def _found_declaring(self, node_type: str, field: str) -> SchemaType | None:
        key, seen = SchemaKey.from_node_type(node_type).key, set()
        while key and key not in seen:
            kind = next((schema.types[key] for schema in (self._base, *self._added.schemas) if key in schema.types and schema.types[key].field(field)), None)
            if kind is not None:
                return kind
            seen.add(key)
            key = self._local_supertypes.get(key, "")
        return None

    def written_links(self, node_type: str) -> dict[str, str]:
        """How the files of a node of node_type write each relationship as links, as the ``written:`` blocks of its
        type and of each type its ``is:`` chain reaches say (``SchemaType.written``), its own type's first: a Story Demo
        control writes what a control writes, and its bound property besides. The patterns applied to it are read with
        the practice's own schema (*WrittenBlocks*), and a type of the practice this one extends that it is writes what
        that practice's schema says of it besides, as a DDD entity writes the dependencies a Clean Engineering class does."""
        return self._written_blocks.of(SchemaKey.from_node_type(node_type).key)

    @cached_property
    def _written_blocks(self) -> WrittenBlocks:
        extended = self._extended_schema._written_blocks if self.practice.extends and self.practice.working_set.extended is not None else None
        return WrittenBlocks(self.key, (self._base, *self._added.schemas), extended)

    def holders_of(self, node_type: str) -> tuple[str, ...]:
        """The node types whose nodes hold a node of node_type under them: those its type, or the nearest type its
        ``is:`` chain reaches, says it ``belongsTo``; for a type that says none, as a module, those whose child list
        names it. A type that only lists a node another type holds, as an increment lists the stories it delivers,
        holds it nowhere."""
        declared = self.declaring(node_type, _BACK_EDGE)
        if declared is not None:
            keys = [key for relationship in declared.relationships if relationship.name == _BACK_EDGE for key in relationship.targets]
        else:
            keys = [key for schema in (self._base, *self._added.schemas) for key, kind in schema.types.items() if _lists_child(kind, node_type)]
        return tuple(dict.fromkeys(SchemaKey(key).node_type for key in keys))

    def holds_under(self, parent_type: str, node_type: str) -> bool:
        """Whether the schema puts a node of node_type under a node of parent_type (``holders_of``), itself or a type
        its ``is:`` chain names, as a story demo control is a control."""
        named = (*self.types_it_is(parent_type), SchemaKey.from_node_type(parent_type).node_type)
        return any(holder in named for holder in self.holders_of(node_type))

    def linked_types(self, node_type: str, relation: str) -> tuple[str, ...]:
        """The node types relation may lead to from a node of node_type, in any practice, as the schema type that writes
        relation for it names them (``declaring``), the extended practice's for a type anchored there; none when none
        writes it. A node of a type that is one of them (``types_it_is``) may be led to as well."""
        relationship = self._relationship(node_type, relation)
        references = relationship.references if relationship is not None else ()
        return tuple(dict.fromkeys(named for reference in references for named in SchemaKey(reference.rpartition(".")[2]).node_types))

    def leads_to_one(self, node_type: str, relation: str) -> bool:
        """Whether relation leads a node of node_type to one node at most (``SchemaRelationship.leads_to_one``)."""
        relationship = self._relationship(node_type, relation)
        return relationship is not None and relationship.leads_to_one

    def _relationship(self, node_type: str, relation: str) -> SchemaRelationship | None:
        """relation as the schema type that writes it for a node of node_type does (``declaring``), the extended
        practice's for a type anchored there; none when none writes it."""
        declared = self.declaring(node_type, relation)
        if declared is None:
            anchor = self.anchor_type(node_type) if self._anchor_words else None
            return self._extended_schema._relationship(anchor, relation) if anchor else None
        return next((each for each in declared.relationships if each.name == relation), None)

    def fidelities_for(self, node_type: str) -> list[str]:
        """The fidelity that creates this node type and every higher one; empty when the schema gives none."""
        return list(self._fidelities.get(SchemaKey.from_node_type(node_type).key, []))

    @cached_property
    def applicable(self) -> dict[str, list[str]]:
        """Each rule slug with the node types it applies to: the types that carry it, and those the practice says also
        carry it."""
        found: dict[str, list[str]] = {}
        carried = [(node_type, slugs) for node_type, slugs in self._rules.items()]
        carried.extend((node_type, self.slugs_for(node_type)) for node_type in self.practice.reading.rule_types)
        carried.extend((node_type, tuple(FRAMEWORK_RULES)) for node_type in sorted(self.types))
        for node_type, slugs in carried:
            for slug in slugs:
                types = found.setdefault(slug, [])
                if node_type not in types:
                    types.append(node_type)
        return found

    def rule_label(self, node_type: str, slug: str) -> str:
        """``practice.node.rule``, or ``lern.domain.driven.practice.node.rule`` for a rule a pattern adds."""
        body = f"{self.key}.{node_type}.{slug}"
        owner = self.pattern_adding(node_type, slug)
        return body if owner is None else f"{owner.replace('_', '.')}.{body}"

    def pattern_adding(self, node_type: str, slug: str = "") -> str | None:
        """The name of the applied pattern that adds the rule slug to node_type, or that adds node_type itself, which
        the practice's own schema lacks; None for the practice's own rule and type. A view of a session that did not
        choose that pattern leaves out what it adds (*Filter* ``overlays_left_out``)."""
        return self._added.pattern_adding(node_type, slug, self._without_overlays.types)

    def rule_labels(self, types_by_rule: dict[str, list[str]]) -> list[str]:
        return sorted({self.rule_label(node_type, slug) for slug, types in types_by_rule.items() for node_type in types})

    @property
    def overlay_relationship_kinds(self) -> frozenset[str]:
        """The relationship fields the applied patterns' schemas give this practice's types, such as ``route``."""
        return self._added.relationship_kinds

    @cached_property
    def rule_prose(self) -> dict[str, str]:
        """Each rule slug with its prose from the practice's guidance (shared and per fidelity) and the patterns'."""
        guidances = [self.practice]
        guidances.extend(overlay.pattern for overlay in self.overlays)
        merged = {slug: check.rule.body for slug, check in FRAMEWORK_RULES.items()}
        for guidance in guidances:
            for collection in self._prose_collections(guidance):
                merged.update(self._longest_prose(collection))
        return merged

    def _prose_collections(self, guidance: PracticeGuidance) -> list[RulesCollection | None]:
        """The rule collections guidance gives prose from: a practice's or pattern's shared rules and each fidelity's;
        a supplement's sections, each named for the fidelities it applies to (it has no shared rules)."""
        if getattr(guidance, "supplemented_fidelities", None) is not None:
            return guidance.checked_rule_collections
        fidelities = getattr(getattr(guidance, "fidelities", None), "entries", None) or {}
        return [getattr(guidance, "rules", None), *(getattr(fidelity, "rules", None) for fidelity in fidelities.values())]

    @cached_property
    def requirements(self) -> list[RequiredRelationship]:
        """Every relationship the practice's schema and each applied pattern's schema for it require of a node of one
        of their types, with the stage of the fidelity that creates the owner and the earliest target."""
        return [
            RequiredRelationship(
                SchemaKey(key), field, self._node_types_named(references),
                source, self._stage_of(key), self._earliest_stage(references),
            )
            for source, schema in self._sources
            for key, kind in schema.types.items()
            for field, references in kind.required_relationships.items()
        ]

    @property
    def requirements_due(self) -> list[RequiredRelationship]:
        """Those of ``requirements`` a node must have while the practice works at the fidelity it does now."""
        stage = self.current_stage
        return [requirement for requirement in self.requirements if requirement.required_at(stage)]

    def requires(self, node: Node, relation: str) -> bool:
        """Whether node, one of the practice's, must lead to another by relation now, as the rule conforms-to-schema asks it
        of every node: a schema requires it of node's type, it is due at this fidelity, and node is held to it. An edit that
        would leave node without it asks here, so no edit writes what the rule then reports."""
        return any(each.field == relation and each.owns(node) and each.is_asked_of(node) for each in self.requirements_due)

    def leads(self, node_type: str, relation: str, target: Node) -> bool:
        """Whether relation may lead a node of node_type to target: target is of one of its types (``linked_types``), or of
        one that is one of them."""
        return target.is_one_of(self.linked_types(node_type, relation))

    @cached_property
    def limits(self) -> list[SingleRelationship]:
        """Every relationship the practice's schema and each applied pattern's schema for it let lead a node of one of
        their types to one node. The owner a node hangs under is left out: the graph holds it in one place."""
        return [
            SingleRelationship(SchemaKey(key), relationship.name, self._node_types_named(relationship.references or relationship.targets), source)
            for source, schema in self._sources
            for key, kind in schema.types.items()
            for relationship in kind.relationships
            if relationship.leads_to_one and relationship.name != _BACK_EDGE
        ]

    @cached_property
    def counts(self) -> list[CountedRelationship]:
        """Every relationship the practice's schema and each applied pattern's schema for it write a cardinality for,
        naming other types (``baseClass: cddSharedBase [0..*]``), with the count it allows and whether it narrows the
        base type's attribute of the same name (its comment starts ``from``)."""
        return [
            CountedRelationship(
                SchemaKey(key), relationship.name, self._node_types_named(relationship.references), source,
                relationship.at_least, relationship.at_most, relationship.written, relationship.meaning.startswith("from"),
            )
            for source, schema in self._sources
            for key, kind in schema.types.items()
            for relationship in kind.relationships
            if relationship.cardinality and relationship.references
        ]

    @property
    def _sources(self) -> list[tuple[str, Schema]]:
        """The practice's schema and each applied pattern's for it, each with how a finding names it."""
        return [(f"{self.key} practice", self._base), *((f"{name} pattern", schema) for name, schema in self._added.named_schemas)]

    @property
    def current_stage(self) -> int | None:
        """The place of the fidelity the practice works at now among its fidelities; none when it works at none."""
        current = self.practice.fidelities.current
        order = list(self.practice.fidelities.entries.values())
        return next((index for index, fidelity in enumerate(order) if fidelity is current), None)

    def _stage_of(self, reference: str) -> int | None:
        """The place among its practice's fidelities of the fidelity that creates the type reference names: a key of
        this practice's schemas (``route``) or ``practice.type`` (``ddd.entityRoot``), read from that practice's schema
        when another practice of the graph holds it. None when no schema says which fidelity creates it."""
        practice_key, _, key = reference.rpartition(".")
        if practice_key and practice_key != self.key:
            graph = self.practice.reading.graph
            other = graph.practices.held.get(practice_key) if graph is not None else None
            return self._schema_of(other, self.overlays)._stage_of(key) if other is not None else None
        fidelity = self._fidelity_named(key, frozenset())
        order = list(self.practice.fidelities.entries)
        return order.index(fidelity) if fidelity in order else None

    def _earliest_stage(self, references: tuple[str, ...]) -> int | None:
        """The earliest stage among the types references names; none when any of them has none, so it is always due."""
        stages = [self._stage_of(reference) for reference in references]
        return None if None in stages else min(stages)

    def _node_types_named(self, references: tuple[str, ...]) -> tuple[str, ...]:
        """Every node type a node of the types references names may be read as, with those of their subtypes (a
        scenario's ``steps`` hold ``Given``, ``When``, and ``Then`` steps), once each."""
        keys = [key for reference in references for key in self._with_subtypes(reference.rpartition(".")[2])]
        return tuple(dict.fromkeys(node_type for key in keys for node_type in SchemaKey(key).node_types))

    def _with_subtypes(self, key: str) -> list[str]:
        """key, then each type of the practice's or the patterns' schemas whose ``is:`` chain in this practice reaches it."""
        found = [key]
        for known in found:
            found.extend(sub for sub, supertype in self._local_supertypes.items() if supertype == known and sub not in found)
        return found

    @cached_property
    def _local_supertypes(self) -> dict[str, str]:
        """Each schema key with the key of the supertype its ``is:`` names in this practice (``when`` is a ``step``)."""
        found: dict[str, str] = {}
        for schema in (self._base, *self._added.schemas):
            for key, kind in schema.types.items():
                prefix, _, supertype = kind.supertype.rpartition(".")
                if supertype and prefix in ("", self.key):
                    found.setdefault(key, supertype)
        return found

    def _fidelity_named(self, key: str, seen: frozenset[str]) -> str:
        """The fidelity the practice's or the patterns' schemas give the type key, else the one its ``is:`` supertype in
        this practice has; empty when none says."""
        kinds = [schema.types[key] for schema in (self._base, *self._added.schemas) if key in schema.types]
        fidelity = next((kind.fidelity for kind in kinds if kind.fidelity), "")
        supertype = self._local_supertypes.get(key, "")
        if fidelity or not supertype or supertype in seen:
            return fidelity
        return self._fidelity_named(supertype, seen | {key})

    @cached_property
    def _base(self) -> Schema:
        """The practice's own schema, as the practice reads it."""
        return self.practice.schema

    @cached_property
    def _key_rules(self) -> dict[str, tuple[str, ...]]:
        """Rule slugs each schema key's ``rules:`` block lists, in the practice's schema and the patterns' schemas."""
        found = dict(self._base.rules())
        for key, slugs in self._added.rules_by_key.items():
            found[key] = _merged(found.get(key, ()), slugs)
        return found

    @cached_property
    def _direct_rules(self) -> dict[str, tuple[str, ...]]:
        """Rule slugs each node type's own schema types list; ``given``, ``when``, and ``then`` are each a Step."""
        return _by_node_type(self._key_rules)

    @cached_property
    def _anchor_words(self) -> dict[str, str]:
        """The ``is:`` words of the practice this one extends, each with the type it names there; none when it extends
        none."""
        extended = self.practice.working_set.extended
        return extended.reading.anchor_types if extended is not None else {}

    @cached_property
    def _fidelities(self) -> dict[str, list[str]]:
        return self.practice.schema.node_fidelities(list(self.practice.fidelities.entries))

    def _carried_rules(self, node_type: str) -> tuple[str, ...]:
        """node_type's own rules, those of each schema type its ``is:`` chain names (a background takes a given's and
        a step's, not a then's, though every step is read as a Step), and its anchored type's in the extended practice."""
        inherited = [self._key_rules.get(key, ()) for key in self._supertype_keys(node_type)]
        anchor = self.anchor_type(node_type) if self._anchor_words else None
        if anchor:
            inherited.append(self._extended_schema._direct_rules.get(anchor, ()))
        return _merged(self._direct_rules.get(node_type, ()), *inherited)

    def _supertype_keys(self, node_type: str) -> tuple[str, ...]:
        """The schema key of each type the ``is:`` chains of node_type's own keys name in this practice, nearest first,
        up to the first anchor word of the extended practice."""
        own = self._keys_of(node_type)
        chain = list(own)
        for key in chain:
            supertype = self._local_supertypes.get(key, "")
            if supertype and supertype not in self._anchor_words and supertype not in chain:
                chain.append(supertype)
        return tuple(chain[len(own):])

    def _keys_of(self, node_type: str) -> tuple[str, ...]:
        """The schema keys of the practice's and the patterns' schemas that name node_type, such as ``nodeRoot`` for a
        ``NodeRoot`` and ``given``, ``when``, ``then`` and ``step`` for a ``Step``."""
        return self._keys_by_node_type.get(node_type, ())

    @cached_property
    def _keys_by_node_type(self) -> dict[str, tuple[str, ...]]:
        found: dict[str, tuple[str, ...]] = {}
        for schema in (self._base, *self._added.schemas):
            for key in schema.types:
                named = SchemaKey(key).node_type
                found[named] = _merged(found.get(named, ()), (key,))
        return found

    def _longest_prose(self, collection: RulesCollection | None) -> dict[str, str]:
        """Each rule slug in one rules collection with its longest prose body; a later collection's prose wins."""
        found: dict[str, str] = {}
        for rule in (getattr(collection, "entries", None) or {}).values():
            slug, body = str(getattr(rule, "slug", "") or "").strip(), str(getattr(rule, "body", "") or "").strip()
            if slug and (slug not in found or len(body) > len(found[slug])):
                found[slug] = body
        return found


class SchemaOverlays:
    """What the applied patterns' schemas add to one practice's schema: the types they name, the rules they give its
    types, the relationship fields they add, and which pattern adds each rule. The practice's schema holds one for its
    overlays."""

    def __init__(self, key: str, overlays: tuple[GraphOverlay, ...]) -> None:
        self._key = key
        self._overlays = overlays

    @cached_property
    def schemas(self) -> list[Schema]:
        """Each pattern's schema for the practice."""
        return [Schema.load(path) for path in self._files("schema.yaml")]

    @cached_property
    def named_schemas(self) -> list[tuple[str, Schema]]:
        """Each applied pattern's name with its schema for the practice, for the patterns that keep one."""
        return [(overlay.name, schema) for overlay, added in self._each for schema in added.schemas]

    @cached_property
    def types(self) -> set[str]:
        """Every node type the patterns' schemas name."""
        return {node_type for schema in self.schemas for node_type in _type_names(schema)}

    @cached_property
    def rules_by_key(self) -> dict[str, tuple[str, ...]]:
        """The rules the patterns' schemas and rule files declare, by schema key, without the practice's own."""
        found: dict[str, tuple[str, ...]] = {}
        for schema in [*self.schemas, *(Schema.load(path) for path in self._files("rules.yaml"))]:
            for key, slugs in schema.rules().items():
                found[key] = _merged(found.get(key, ()), slugs)
        return found

    @cached_property
    def rules(self) -> dict[str, tuple[str, ...]]:
        """The rules the patterns' schemas and rule files declare, by node type, without the practice's own."""
        return _by_node_type(self.rules_by_key)

    @cached_property
    def relationship_kinds(self) -> frozenset[str]:
        """The relationship fields the patterns' schemas give the practice's types, such as ``route``."""
        return frozenset(relationship.name for schema in self.schemas for kind in schema.types.values() for relationship in kind.relationships)

    def node_types_shown_with(self, base: Schema, shown_keys: set[str]) -> set[str]:
        """The node types the patterns' schemas add that a view shows beside the practice's own types of shown_keys, the
        practice's schema keys shown, base being its schema: each whose ``is:`` chain, through the patterns' schemas and
        base, reaches a key shown, as a domain module is a module and shows where modules do; and each that refines no
        type and that no fidelity creates, such as a published MCP tool, which shows with any of its practice's types,
        as a type of the practice's own that no fidelity creates does. A view keeps its nodes to the types shown by
        name, so a type left out of them hides its nodes and everything below them."""
        added = {key: kind for schema in self.schemas for key, kind in schema.types.items() if key not in base.types}
        known = {**base.types, **added}
        found: set[str] = set()
        for key, kind in added.items():
            if not kind.supertype:
                if not kind.fidelity:
                    found.update(SchemaKey(key).node_types)
                continue
            if self._reaches(key, known, shown_keys):
                found.update(SchemaKey(key).node_types)
        return found

    def _reaches(self, key: str, known: dict[str, SchemaType], shown_keys: set[str]) -> bool:
        """Whether the ``is:`` chain of key, each link of which may name several types (``class | operation``), reaches
        one of shown_keys."""
        waiting, seen = [key], {key}
        while waiting:
            kind = known.get(waiting.pop())
            for named in (part.strip() for part in (kind.supertype if kind is not None else "").split("|")):
                prefix, _, supertype = named.rpartition(".")
                if not supertype or prefix not in ("", self._key) or supertype in seen:
                    continue
                if supertype in shown_keys:
                    return True
                seen.add(supertype)
                waiting.append(supertype)
        return False

    def pattern_adding(self, node_type: str, slug: str, base_types: frozenset[str]) -> str | None:
        """The name of the applied pattern whose schema declares the rule on this type, or declares a type the
        practice's own schema, whose types are base_types, lacks."""
        for overlay, added in self._each:
            if slug in added.rules.get(node_type, ()) or (node_type in added.types and node_type not in base_types):
                return overlay.name
        return None

    @cached_property
    def _each(self) -> list[tuple[GraphOverlay, SchemaOverlays]]:
        """Each overlay with what it alone adds."""
        return [(overlay, SchemaOverlays(self._key, (overlay,))) for overlay in self._overlays]

    def _files(self, name: str) -> list[Path]:
        found = (overlay.practice_file(self._key, name) for overlay in self._overlays)
        return sorted(path for path in found if path.is_file())


def _by_node_type(rules_by_key: dict[str, tuple[str, ...]]) -> dict[str, tuple[str, ...]]:
    """Node type with the rule slugs its schema keys list; ``given``, ``when``, and ``then`` are each a Step."""
    found: dict[str, tuple[str, ...]] = {}
    for key, slugs in rules_by_key.items():
        node_type = SchemaKey(key).node_type
        found[node_type] = _merged(found.get(node_type, ()), slugs)
    return found


def _lists_child(kind: SchemaType, node_type: str) -> bool:
    """Whether one of kind's child lists names node_type; the type kind belongs to is its holder, no child of it."""
    listed = (relationship for relationship in kind.relationships if relationship.name != _BACK_EDGE and NODE_TYPE_TABLES.is_child_list(relationship.name))
    return any(node_type in SchemaKey(key).node_types for relationship in listed for key in relationship.targets)


def _type_names(schema: Schema) -> set[str]:
    """Every node type a schema names."""
    return {SchemaKey(key).node_type for key in schema.types}


def _merged(*slug_lists: tuple[str, ...]) -> tuple[str, ...]:
    """The slugs of each list in order, each once."""
    return tuple(dict.fromkeys(slug for slugs in slug_lists for slug in slugs))
