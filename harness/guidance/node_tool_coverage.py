"""What a practice's schema says a person edits of its nodes, set against the node tools the practice has: each edit no
tool makes (*NodeToolCoverage*), as each node class answers for the types it edits (*KindTools*)."""
from __future__ import annotations

import copy
import re
from collections import ChainMap
from collections.abc import Iterable, Iterator, Mapping
from functools import cached_property
from typing import TYPE_CHECKING

from harness.annotations.name import Name

if TYPE_CHECKING:
    from harness.guidance.guidance import PracticeGuidance
    from harness.guidance.node_tools import PracticeNodeTools
    from harness.guidance.schema import SchemaRelationship, SchemaType

# The edits of a fact, of a link to another node, and of a child under its parent.
CHANGED, ADDED, MOVED, REMOVED = "changed", "added", "moved", "removed"
# A node's identity is its path, kept through every rename, so no tool edits it.
_IDENTITY_FACTS = frozenset({"identity", "id"})
# The fields of a schema type that describe the type itself rather than hold a fact of its nodes.
_TYPE_FIELDS = frozenset({"is", "fidelity", "path", "named_by"})
# The tool that edits each of these facts on any kind of node that has the tool.
_CONVENTIONAL_TOOLS = {"name": "rename", "description": "edit_description", "description_text": "edit_description", "sequential_order": "move_before"}
# The back-edge to the node a child is under.
_PARENT = "belongsTo"
# How a tool that sets one fact is named: ``set_bases``, ``edit_keyword``, ``change_actor``.
_SETTING_VERBS = ("set_", "edit_", "change_")
# How a tool that adds a node, or a link, is named: ``new_scenario``, ``add_story``.
_ADDING_VERBS = ("new_", "add_")
# The tool that edits any fact of a kind's ``editable_fields``.
_EDIT_FIELD = "edit_field"
# The field a ``written:`` line names, alone or in the brackets of its writer.
_WRITTEN_FIELD = re.compile(r"^(?:[A-Z]\w*\()?(\w*)\)?$")
# The tool that makes each edit of a link of a kind's ``editable_links``.
_LINK_TOOLS = {ADDED: "link", CHANGED: "relink", REMOVED: "unlink"}


class KindTools:
    """The edits one node class's tools make, of the types it edits as its own (``edited_types``) and those it edits as
    parts of its own nodes through named tools (``part_types``), as ``OoadClass`` edits an operation through
    ``rename_member``. Its marks, ``fact_tools`` and ``facts_not_edited``, are read with its base classes' under them."""

    def __init__(self, tools: PracticeNodeTools, node_class: type) -> None:
        self.name = node_class.__name__
        self.own_types = tools.edited_types(node_class)
        self.part_types = tuple(getattr(node_class, "part_types", ()))
        self._tools = frozenset(tools.tools_of(node_class))
        self._fields = getattr(node_class, "editable_fields", {})
        self._links = {**_written_facts(tools.schema.types, self.own_types), **{links.relation: links.fact for links in getattr(node_class, "editable_links", {}).values()}}
        self._named: ChainMap[str, str] = self._marks_of(node_class, "fact_tools")
        self._left: ChainMap[str, str] = self._marks_of(node_class, "facts_not_edited")

    @staticmethod
    def _marks_of(node_class: type, marks: str) -> ChainMap[str, str]:
        return ChainMap(*(vars(base)[marks] for base in node_class.__mro__ if marks in vars(base)))

    def taking(self, key: str) -> KindTools:
        """This class as it edits its nodes as the type key too, one its types take from an extended practice."""
        taking = copy.copy(self)
        taking.own_types = (*self.own_types, key)
        return taking

    def edits(self, key: str) -> bool:
        return key in self.own_types or key in self.part_types

    def leaves(self, key: str, fact: str) -> bool:
        """Whether the class says no tool edits this fact, with why."""
        return any(mark in self._left for mark in self._marks(key, fact))

    def tool_named(self, key: str, fact: str) -> str:
        """The tool the class names for this fact; empty when it names none."""
        return next((self._named[mark] for mark in self._marks(key, fact) if mark in self._named), "")

    def _marks(self, key: str, fact: str) -> tuple[str, ...]:
        return (f"{key}.{fact}", fact) if key in self.own_types else (f"{key}.{fact}",)

    def _has(self, tool: str) -> bool:
        """Whether tool is one of the class's own, or another toolset's published tool (``screen.link``)."""
        return tool in self._tools or "." in tool

    def changes(self, key: str, fact: str) -> bool:
        """Whether a tool changes this fact (``tool_changing``); the tools that edit a relation's links change the fact that
        holds them too."""
        if self.tool_changing(key, fact):
            return True
        holds_links = key in self.own_types and not self.tool_named(key, fact) and fact in self._links.values()
        return holds_links and self._tools.issuperset(_LINK_TOOLS.values())

    def tool_changing(self, key: str, fact: str) -> str:
        """The tool that gives this fact another value: the one the class names, else the one the convention gives it;
        empty when none does."""
        named = self.tool_named(key, fact)
        if named:
            return named if self._has(named) else ""
        if key not in self.own_types:
            return ""
        conventional = _CONVENTIONAL_TOOLS.get(fact, "")
        if conventional in self._tools:
            return conventional
        if fact in self._fields and _EDIT_FIELD in self._tools:
            return _EDIT_FIELD
        return self._setting(fact)

    def _setting(self, fact: str) -> str:
        names = dict.fromkeys((Name(fact).snake, Name(fact).snake.removesuffix("s")))
        return next((f"{verb}{name}" for verb in _SETTING_VERBS for name in names if f"{verb}{name}" in self._tools), "")

    def link_edits_lacking(self, key: str, relation: str) -> list[str]:
        """Which of adding, changing and removing a link of relation no tool makes."""
        named = self.tool_named(key, relation)
        if not named:
            if key in self.own_types and relation in self._links:
                return [edit for edit, tool in _LINK_TOOLS.items() if tool not in self._tools]
            return [] if self.changes(key, relation) else list(_LINK_TOOLS)
        if not self._has(named):
            return list(_LINK_TOOLS)
        added = _added_by(named)
        if not added or "." in named:
            return []
        pairs = {CHANGED: f"change_{added}", REMOVED: f"remove_{added}"}
        return [edit for edit, tool in pairs.items() if tool not in self._tools]

    def adds(self, names: Iterable[str]) -> bool:
        """Whether a tool adds a child called one of names, a type's or its node class's: ``new_scenario``."""
        return any(f"new_{Name(name).snake}" in self._tools for name in names)

    def moves(self, key: str, names: Iterable[str]) -> bool:
        """Whether a tool moves a node of the type key under another parent: the one the class names for its
        ``belongsTo``, such as a class's ``move_to`` another file, else ``move_under``, or ``move_member_to`` for a part
        called a member; one that only moves it before another under the same parent does not."""
        if key in self.own_types:
            return (self.tool_named(key, _PARENT) or "move_under") in self._tools
        return any(f"move_{name}{place}" in self._tools for name in names for place in ("", "_to", "_under"))

    def removes(self, key: str, names: Iterable[str]) -> bool:
        """Whether a tool removes a node of the type key: ``remove``, or ``remove_member`` for a part called a member."""
        return "remove" in self._tools if key in self.own_types else any(f"remove_{name}" in self._tools for name in names)


def _written_facts(types: Mapping[str, SchemaType], keys: Iterable[str]) -> dict[str, str]:
    """Each relationship the ``written:`` blocks of the types keys name, and of each type their ``is:`` chains reach,
    say how the files write as links, with the fact that holds them: the field a line names, alone or in its writer's
    brackets (``DomainTermLinks(domain_terms)``)."""
    found: dict[str, str] = {}
    for key in keys:
        seen: set[str] = set()
        while key in types and key not in seen:
            seen.add(key)
            for relation, written in types[key].written.items():
                found.setdefault(relation, _WRITTEN_FIELD.match(written).group(1))
            key = types[key].supertype
    return found


class NodeToolCoverage:
    """Which edits of the nodes a practice's schema names no node tool makes: the rule ``node-tools-cover-the-schema``
    of the CDD architecture pattern, checked by code. Every edit that applies is asked for:

    - a fact, such as a label, is changed;
    - a link to a node held elsewhere, such as the stories a screen shows, is added, changed and removed;
    - a child is added under each type it belongs to, moved under another parent, and removed. They are asked for on the
      child's ``belongsTo``, or, for a child whose type names no parent, on the list that holds it.

    A node class makes an edit (*KindTools*) when it names the tool (``fact_tools``), one of its own or another toolset's
    published one (``screen.link``); or when it has the tool the convention gives the edit: ``rename``,
    ``edit_description`` and ``move_before``; ``edit_field`` for its ``editable_fields``; ``set_``, ``edit_`` or
    ``change_`` and the fact; ``link``, ``relink`` and ``unlink`` for its ``editable_links``; ``new_`` and the child's
    type or class, ``move_under`` and ``remove`` for a child. A tool named to add one, ``new_member``, is paired with
    ``move_member_to`` and ``remove_member``, while one that sets the whole, ``set_bases``, makes every edit of a link.

    A fact the class says no tool edits (``facts_not_edited``), with why, is left out: derived from the source, such as a
    story's ``invokes``, or not held by that kind; on ``belongsTo`` that says a node of the kind is never moved. Both marks
    are keyed by the fact, or by ``type.fact`` for a type the class edits beside its own.

    A practice that extends another is asked for the facts its types take from that practice's too, where its own class
    makes fewer edits of one than the extended practice's class does: an edit neither makes is the extended practice's."""

    def __init__(self, practice: PracticeGuidance) -> None:
        self._practice = practice
        self._types = practice.schema.types
        tools = practice.node_tools
        self._classes = [KindTools(tools, node_class) for node_class in tools.toolset_classes()]

    def missing(self) -> list[str]:
        """Each edit no node tool makes, in schema order, as ``type.fact edit on Class, Class`` naming the classes it is
        missing on, and each type no class edits once, as ``type (no node toolset): its facts``; none when every edit has
        a tool or a mark."""
        found: list[str] = []
        for key, kind in self._types.items():
            facts = facts_of(kind)
            if facts and not self._editing(key):
                found.append(f"{key} (no node toolset): {', '.join(facts)}")
                continue
            for fact in facts:
                found.extend(f"{edit} on {', '.join(lacking)}" for edit, lacking in self._lacking(key, fact).items())
        return [*found, *self._missing_of_extended()]

    def _editing(self, key: str) -> list[KindTools]:
        return [each for each in self._classes if each.edits(key)]

    def _lacking(self, key: str, fact: str) -> dict[str, list[str]]:
        """Each edit of one fact, as ``type.fact edit``, with the classes whose tools do not make it."""
        relationship = next((each for each in self._types[key].relationships if each.name == fact), None)
        led_to = relationship.references if relationship is not None else ()
        if fact == _PARENT:
            asked = self._child_edits(key, led_to)
        elif led_to:
            asked = self._relation_edits(key, relationship)
        else:
            asked = ((f"{key}.{fact} {CHANGED}", each) for each in self._editing(key) if not each.leaves(key, fact) and not each.changes(key, fact))
        return _by_edit(asked)

    def _child_edits(self, key: str, parents: Iterable[str]) -> Iterator[tuple[str, KindTools]]:
        """Each edit of a node of the type key as a child of parents, with each class that lacks it."""
        for parent in parents:
            yield from ((f"{key}.{_PARENT} {ADDED}", each) for each in self._editing(parent) if not self._adds(each, parent, key))
        yield from self._moves_and_removals(key, _PARENT, key)

    def _moves_and_removals(self, holder: str, relation: str, child: str) -> Iterator[tuple[str, KindTools]]:
        names = self._part_names(child)
        for each in self._editing(child):
            if not each.leaves(child, _PARENT) and not each.moves(child, names):
                yield f"{holder}.{relation} {MOVED}", each
            if not each.removes(child, names):
                yield f"{holder}.{relation} {REMOVED}", each

    def _relation_edits(self, key: str, relationship: SchemaRelationship) -> Iterator[tuple[str, KindTools]]:
        """Each edit of a relation other than the one to a node's parent, with each class that lacks it: those of a
        child under key for each type it holds there, else those of a link."""
        relation, children = relationship.name, self._children_listed(key, relationship)
        editing = [each for each in self._editing(key) if not each.leaves(key, relation)]
        if not children:
            yield from ((f"{key}.{relation} {edit}", each) for each in editing for edit in each.link_edits_lacking(key, relation))
            return
        if not relationship.written.strip().startswith("["):
            yield from ((f"{key}.{relation} {CHANGED}", each) for each in editing if not each.changes(key, relation))
        for child in children:
            parents = self._parents_of(child)
            if key in parents:
                continue
            called = f"{relation} {child}" if len(children) > 1 else relation
            yield from ((f"{key}.{called} {ADDED}", each) for each in editing if not self._adds(each, key, child))
            if not parents and not any(self._parents_of(own) for each in self._editing(child) for own in each.own_types):
                yield from self._moves_and_removals(key, called, child)

    def _children_listed(self, key: str, relationship: SchemaRelationship) -> tuple[str, ...]:
        """The types relationship holds as children of key: every one it leads to, when one of them belongs to key or
        names no parent, which its list then holds; none when each has a parent elsewhere, when it leads only to key
        itself, which names no parent, as a module depends on modules, or out of this practice: each is a link then. One
        whose class names a tool that makes a new node for it, as a step's ``new_continuation``, holds children."""
        led_to = relationship.references
        if any(each.tool_named(key, relationship.name).startswith("new_") for each in self._editing(key)):
            return led_to
        if any(each not in self._types for each in led_to) or (led_to == (key,) and not self._parents_of(key)):
            return ()
        held = any(key in self._parents_of(each) or not self._parents_of(each) for each in led_to)
        return led_to if held else ()

    def _parents_of(self, key: str) -> tuple[str, ...]:
        """The types a node of the type key belongs to, as it or the nearest type it is says."""
        kind = self._types.get(key)
        while kind is not None:
            named = next((each.references for each in kind.relationships if each.name == _PARENT), ())
            if named:
                return named
            kind = self._types.get(kind.supertype)
        return ()

    def _adds(self, holder: KindTools, parent: str, child: str) -> bool:
        """Whether holder, which edits the type parent, has a tool that adds a child under it, or says none does."""
        lists = [each.name for each in self._types[parent].relationships if child in each.references and each.name != _PARENT]
        if any(holder.leaves(parent, each) or _added_by(holder.tool_named(parent, each)) for each in lists) or holder.adds(self._names_of(child)):
            return True
        return any(_added_by(each.tool_named(child, _PARENT)) for each in self._editing(child))

    def _names_of(self, key: str) -> list[str]:
        """What a tool may call a node of the type key: its type, and each node class that edits it as its own."""
        return [key, *(each.name for each in self._editing(key) if key in each.own_types)]

    def _part_names(self, key: str) -> set[str]:
        """What a tool may call a node of the type key edited as a part: its type, and what the tool that adds one calls it,
        ``member`` for ``new_member``."""
        lists = ((parent, each.name) for parent, kind in self._types.items() for each in kind.relationships if key in each.references and each.name != _PARENT)
        named = [each.tool_named(parent, relation) for parent, relation in lists for each in self._editing(parent)]
        named += [each.tool_named(key, _PARENT) for each in self._editing(key)]
        return {Name(key).snake, *filter(None, map(_added_by, named))}

    @cached_property
    def _extended(self) -> NodeToolCoverage | None:
        """The coverage of the practice this one extends; none for a practice that extends none."""
        return NodeToolCoverage(self._practice.working_set.extended) if self._practice.extends else None

    def _missing_of_extended(self) -> list[str]:
        """Each edit of a fact this practice's types take from the extended practice's that its own classes do not make,
        and the extended practice's classes do."""
        base = self._extended
        if base is None:
            return []
        asked: list[tuple[str, KindTools]] = []
        for each in self._classes:
            for key in dict.fromkeys(filter(None, map(self._extended_key, each.own_types))):
                asked.extend((edit, each) for edit in base._made_here_alone(key, each.taking(key), self._facts_declared(each)))
        return [f"{edit} on {', '.join(lacking)}" for edit, lacking in _by_edit(asked).items()]

    def _extended_key(self, key: str) -> str:
        """The extended practice's type the type key is, through this practice's own; empty when it is none of them."""
        kind = self._types.get(key)
        while kind is not None:
            if kind.supertype in self._extended._types:
                return kind.supertype
            kind = self._types.get(kind.supertype)
        return ""

    def _facts_declared(self, node_class: KindTools) -> set[str]:
        """Each fact this practice's schema gives the types node_class edits, which is asked for there."""
        return {fact for key in node_class.own_types if key in self._types for fact in facts_of(self._types[key])}

    def _made_here_alone(self, key: str, other: KindTools, apart_from: set[str]) -> Iterator[str]:
        """Each edit of a fact or a link of the type key, but those of apart_from, that this practice's classes make and
        other, a class of a practice that extends it, does not."""
        for relationship in self._types[key].relationships:
            fact = relationship.name
            if fact in apart_from or fact in _IDENTITY_FACTS or self._children_listed(key, relationship) or other.leaves(key, fact):
                continue
            lacking = other.link_edits_lacking(key, fact) if relationship.references else [CHANGED] * (not other.changes(key, fact))
            lacking_here = self._lacking(key, fact)
            yield from (edit for edit in (f"{key}.{fact} {each}" for each in lacking) if edit not in lacking_here)

    def formats_of(self, key: str) -> list[str]:
        """The formats that hold a node of the type key: those the fidelity creating it declares in its outputs, and
        each fidelity after it, which builds it out. A format is asked to write only the nodes it holds: Stories' drawing
        holds the story map and the thin slice, so it holds a story but no scenario, step or example."""
        kind = self._types.get(key)
        while kind is not None and not kind.fidelity and kind.supertype in self._types:
            kind = self._types[kind.supertype]
        names = [fidelity.name for fidelity in self._practice.fidelities]
        if kind is None or kind.fidelity not in names:
            return []
        held = (self._formats_declared(fidelity) for fidelity in self._practice.fidelities if fidelity.name in names[names.index(kind.fidelity):])
        return list(dict.fromkeys(format for formats in held for format in formats))

    def _formats_declared(self, fidelity) -> list[str]:
        """Each format fidelity declares an output in: the output's own name when it names a format, else the format of
        each file it declares, as the story map's ``thin_slice`` is markdown, a drawing and a whiteboard."""
        offered = {str(format) for format in fidelity.formats}
        found: list[str] = []
        for label in fidelity.outputs:
            found.extend([label] if label in offered else [str(format) for format in fidelity.declared.formats_written_in(label)])
        return found


def facts_of(kind: SchemaType) -> list[str]:
    """The facts and relations a node of kind holds: every field but those describing the type and the identity."""
    return list(dict.fromkeys(name for name, _ in kind.fields if name not in _TYPE_FIELDS and name not in _IDENTITY_FACTS))


def _added_by(tool: str) -> str:
    """What tool calls the node or link it adds: ``member`` for ``new_member``; empty for a tool that adds none."""
    verb = next((each for each in _ADDING_VERBS if tool.startswith(each)), "")
    return tool.removeprefix(verb) if verb else ""


def _by_edit(asked: Iterable[tuple[str, KindTools]]) -> dict[str, list[str]]:
    """Each edit asked for, with the name of each class that lacks it, once."""
    found: dict[str, list[str]] = {}
    for edit, lacking in asked:
        classes = found.setdefault(edit, [])
        if lacking.name not in classes:
            classes.append(lacking.name)
    return found
