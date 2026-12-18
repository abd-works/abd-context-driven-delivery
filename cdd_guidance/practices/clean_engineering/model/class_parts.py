"""ClassParts. What a class says of its members besides declaring them: the relationship each property is, the concept
each member serves, and the rules each member keeps, and the other classes it depends on as it runs. Each is edited on
the class as a format read it, so one edit is written on the card and in the code alike."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, Optional

from cdd_guidance.practices.clean_engineering.model.concepts import serves_several_concepts
from cdd_guidance.practices.clean_engineering.model.field_types import Relationship
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.clean_engineering.model.property import Invariant, Property
from cdd_guidance.practices.clean_engineering.model.source_facts import CONSTRUCTOR_NAMES
from harness.annotations.name import Name
from harness.graph.node_links import LinkText, WrittenLinks

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
    from cdd_guidance.practices.clean_engineering.model.concept import Concept
    from harness.graph.graph import Node
    from harness.graph.moved_in_graph import MovedInGraph
    from harness.graph.persistent_node import PersistentNode

RELATIONSHIP_KINDS = ("composition", "aggregation", "association")
RELATIONSHIP_EDITS = ("new_relationship", "edit_relationship", "remove_relationship")
CONCEPT_EDITS = ("new_concept", "rename_concept", "group_member", "remove_concept")
INVARIANT_EDITS = ("new_invariant", "edit_invariant", "remove_invariant")
PART_EDITS = (*RELATIONSHIP_EDITS, *CONCEPT_EDITS, *INVARIANT_EDITS)
# What a dependency arrow says when the link that adds it names the class alone.
_DEPENDENCY_LABEL = "uses"
# What stands between the names of the members a new concept groups, as a change keeps them.
_BETWEEN_NAMES = ","


def members_called(oclass: "OoadClass", name: str) -> list:
    """Each member of oclass, as a format reads it, called name: by that very name, else as its format spells it,
    `lastEntry` for `last_entry`; the constructor by the class's name or a code language's."""
    members = [*oclass.properties, *oclass.operations]
    constructors = {oclass.name, *CONSTRUCTOR_NAMES}
    if name in constructors:
        return [each for each in members if each.name in constructors]
    exact = [each for each in members if each.name == name]
    return exact or [each for each in members if Name(each.name).kebab == Name(name).kebab]


def is_private_member(member: "Property | Operation") -> bool:
    """Whether member is private: named with a leading `_`, as Python marks it, or declared private by its language,
    as TypeScript's `private` and a card's `-` do. A Python read marks no member private, so the name alone says it; a
    name both opened and closed by `__`, such as `__eq__`, is Python's own and public."""
    return (member.name.startswith("_") and not member.name.endswith("__")) or member.is_private


class ClassPartNotEditable(ValueError):
    """A relationship, a concept or an invariant is edited where the class cannot write it: one it does not hold, one it
    holds already, or one its formats would read as something else; the refusal says which, and what it holds."""

    def __init__(self, oclass: "OoadClass", operation: str, why: str) -> None:
        super().__init__(f"{operation} cannot be made on {oclass.name}: {why}")
        self.oclass = oclass
        self.operation = operation


class ClassParts:
    """*ClassParts* is what oclass, a class as a format read it, says of its members, edited there. An edit it cannot
    take is refused (*ClassPartNotEditable*)."""

    def __init__(self, oclass: "OoadClass") -> None:
        self._class = oclass

    def made(self, operation: str, arguments: dict[str, Any]) -> None:
        """Make operation, one of ``PART_EDITS``; a member this format does not write, as a card writes no private one,
        has nothing to change there."""
        if operation in CONCEPT_EDITS:
            self._concept_edited(operation, arguments)
            return
        member = self._member(arguments["named_before"]["member"])
        if member is None:
            return
        if operation in RELATIONSHIP_EDITS:
            self._relationship_edited(member, operation, arguments)
        else:
            self._invariant_edited(member, operation, arguments)

    def _member(self, name: str) -> "Optional[Property | Operation]":
        return next(iter(members_called(self._class, name)), None)

    @property
    def _members(self) -> "list[Property | Operation]":
        return [*self._class.properties, *self._class.operations]

    ## relationships

    def holds_relationship_edit(self, arguments: dict[str, Any]) -> bool:
        """Whether the class leaves an edit of a relationship to its card: code writes a property's relationship as a
        comment above the field that declares it, and a property its code shows by a getter has no such field, so the
        card alone keeps the relationship there."""
        member = self._member(arguments["named_before"]["member"])
        return member is None or (_is_getter(member) and not self._class.span_is_card)

    def _relationship_edited(self, member: "Property | Operation", operation: str, arguments: dict[str, Any]) -> None:
        if _is_getter(member):
            raise ClassPartNotEditable(self._class, operation, f"its code shows {member.name} by a getter, which keeps no relationship: list {member.name} on the class's card first")
        if not isinstance(member, Property):
            raise ClassPartNotEditable(self._class, operation, f"{member.name} is an operation, and a relationship is a property's")
        if (operation == "new_relationship") == bool(member.stereotype):
            raise ClassPartNotEditable(self._class, operation, f"{member.name} {'is already marked ' + member.stereotype if member.stereotype else 'is marked no relationship'}")
        kind = arguments.get("kind", "").strip().lower()
        if kind not in RELATIONSHIP_KINDS and not (operation != "new_relationship" and not kind):
            raise ClassPartNotEditable(self._class, operation, f"a relationship is {', '.join(RELATIONSHIP_KINDS)}, not {kind!r}")
        if operation == "remove_relationship":
            member.stereotype = member.cardinality = ""
        else:
            member.stereotype = kind or member.stereotype
            member.cardinality = self._cardinality(operation, arguments.get("cardinality", "").strip()) or member.cardinality
        member.arrow.derive()

    def _cardinality(self, operation: str, written: str) -> str:
        """written as a property's card line reads its cardinality; refused when it reads as something else."""
        read = Property("read")
        read.take_note(written)
        if written and not read.cardinality:
            raise ClassPartNotEditable(self._class, operation, f"{written!r} is no cardinality, such as 1, 0..1 or 1..*")
        return written

    ## invariants

    def _invariant_edited(self, member: "Property | Operation", operation: str, arguments: dict[str, Any]) -> None:
        texts = member.invariant_lines()
        # The mark of each `//` line its card writes under the member, in the order they stand among its calls.
        marks = [at for at, mark in enumerate(member.marks_under) if mark == "//"]
        if operation == "new_invariant":
            texts.append(self._rule(operation, member, texts, arguments["text"]))
            member.marks_under.insert(marks[-1] + 1 if marks else 0, "//")
        else:
            named = arguments["invariant"].strip()
            if named not in texts:
                raise ClassPartNotEditable(self._class, operation, f"{member.name} keeps no invariant {named!r}; it keeps {texts or 'none'}")
            at = texts.index(named)
            texts[at:at + 1] = [self._rule(operation, member, texts, arguments["text"])] if operation == "edit_invariant" else []
            if isinstance(member, Operation):
                # Code writes it as a comment in the body; a card's operation has no body.
                member.body = member.body.with_comment(named, texts[at] if operation == "edit_invariant" else None)
            if operation == "remove_invariant" and marks:
                # A property's cardinality and origin are written before its rules.
                del member.marks_under[marks[at + len(marks) - len(texts) - 1]]
        member.invariants = [Invariant(text, order) for order, text in enumerate(texts, start=1)]
        member.description = "\n".join(texts)

    def holds_invariant_edit(self, operation: str, arguments: dict[str, Any]) -> bool:
        """Whether the class is already as an edit of an invariant leaves it. Code keeps a rule as a comment only where
        somebody wrote it as one, since the code itself keeps it: of the 928 rules the cards of this repository write of
        operations code declares, its bodies hold none. So code with no such comment has none to change, and a new
        rule of an operation is written on the card alone."""
        member = self._member(arguments["named_before"]["member"])
        if member is None:
            return True
        texts, is_card = member.invariant_lines(), self._class.span_is_card
        if operation == "new_invariant":
            return " ".join(arguments["text"].split()) in texts or (isinstance(member, Operation) and not is_card)
        is_left = operation == "remove_invariant" or not is_card or " ".join(arguments["text"].split()) in texts
        return arguments["invariant"].strip() not in texts and is_left

    def _rule(self, operation: str, member: "Property | Operation", held: list[str], text: str) -> str:
        """text as one line a member's card writes under it; refused when it is none, held already, or read as a
        property's cardinality, relationship or origin."""
        written = " ".join(text.split())
        read = Property("read")
        read.take_note(written)
        if not written or written in held or (isinstance(member, Property) and not read.invariants):
            why = "it keeps it already" if written in held else "it is empty" if not written else "a property's card reads it as its relationship"
            raise ClassPartNotEditable(self._class, operation, f"{written!r} is no new invariant of {member.name}: {why}")
        return written

    ## concepts

    def _concept_edited(self, operation: str, arguments: dict[str, Any]) -> None:
        if operation == "new_concept":
            self._concept_added(arguments)
            return
        concept = self._concept(operation, arguments["concept"])
        if operation == "rename_concept":
            self._refused_when_held(operation, arguments["name"])
            self._responsibility_renamed(concept.name, arguments["name"].strip())
            concept.name = arguments["name"].strip()
        elif operation == "group_member":
            member = self._member(arguments["named_before"]["member"])
            if member is not None:
                concept.group(member)
        else:
            # The members of the first concept then stand above every other, under no line: outside no group.
            is_first = concept is self._class.concepts[0]
            for member in list(concept.members):
                concept.release(member)
                member.outside_groups = not is_first

    def _concept_added(self, arguments: dict[str, Any]) -> None:
        """Group the members named under a new concept, and, when rest names one, every other member that serves none
        under that."""
        operation = "new_concept"
        self._refused_when_held(operation, arguments["name"])
        named = [self._member(name) for name in arguments["named_before"]["members"].split(_BETWEEN_NAMES)]
        rest = arguments.get("rest", "").strip()
        # Each concept is made as its first member comes, the order a card writes them in.
        for member in self._members:
            if any(member is each for each in named):
                self._class.concept_named(arguments["name"].strip()).group(member)
            elif rest and member.concept is None and not self._class.is_constructor(member):
                self._class.concept_named(rest).group(member)
        if not serves_several_concepts(self._members):
            raise ClassPartNotEditable(self._class, operation, "a class writes its concepts once its members serve two: name in rest the concept the other members serve")

    def takes_first_concepts(self, arguments: dict[str, Any]) -> bool:
        """Whether the class, naming no concept yet, can write the first concepts new_concept names: it declares one of
        the members named and another that rest then gathers. Code that sets every property named in its constructor
        alone declares none of them, so its card alone keeps the concepts."""
        named = [self._member(name) for name in arguments["named_before"]["members"].split(_BETWEEN_NAMES)]
        others = [member for member in self._members if not any(member is each for each in named) and not self._class.is_constructor(member)]
        return any(each is not None for each in named) and bool(arguments.get("rest", "").strip()) and bool(others)

    def _responsibility_renamed(self, old: str, new: str) -> None:
        """Name the responsibility bullet that opens with old, `- **Lines.** The Cart adds...`, new: a concept is named
        as its bullet names the responsibility, so one renamed alone would leave the class saying two names for it."""
        bullet = re.compile(rf"^(\s*- \*\*){re.escape(old)}(?=[.:]?\*\*)", re.IGNORECASE | re.MULTILINE)
        self._class.intent = bullet.sub(lambda opened: opened.group(1) + new, self._class.intent)

    def _concept(self, operation: str, path: str) -> "Concept":
        """The concept at path, the graph's path of it or its name."""
        called = Name(path.rsplit("/", 1)[-1]).kebab
        held = next((each for each in self._class.concepts if Name(each.name).kebab == called), None)
        if held is None:
            raise ClassPartNotEditable(self._class, operation, f"it has no concept {path!r}; it has {', '.join(each.name for each in self._class.concepts) or 'none'}")
        return held

    def _refused_when_held(self, operation: str, name: str) -> None:
        if not name.strip() or any(each.names(name.strip()) for each in self._class.concepts):
            raise ClassPartNotEditable(self._class, operation, f"it already has the concept {name!r}" if name.strip() else "a concept needs a name")


class DependencyLinks(WrittenLinks):
    """*DependencyLinks* are the arrows a class writes to each class it acts on as it runs, `---<<runs>>--> Git`, as
    links: a link's words are what the arrow says, and a link that names the class alone says it uses it. The file names
    the class and not its path, so a link is held, and found, by the class's name."""

    are_told_by_words = True

    def held_named(self, node: "PersistentNode", written: str) -> list[str]:
        """The arrows node's card writes to the class written names, the one of its words alone when it gives any; an
        arrow written under two operations, as `raises` can be, is one."""
        words, held = self._words_of(node, written), list(dict.fromkeys(super().held_named(node, written)))
        return [link for link in held if not words or LinkText(link).words == words]

    def _words_of(self, node: "PersistentNode", written: str) -> str:
        """What a caller's link to a class has its arrow say; empty for one that only names the class."""
        link = LinkText(written)
        return "" if link.words == self.named_by(node, written) else link.words

    def held_by(self, node: "PersistentNode") -> list[str]:
        """The arrows node's card writes; none for a class with no card, whose code shows each as the call that makes it."""
        card = node.on_its_card()
        return self.written_in(card.as_written()) if card is not None else []

    def refused(self, node: "PersistentNode", path: str) -> str:
        if node.on_its_card() is None:
            return f"{node.name} has no card, and its code shows what it acts on as the call it makes"
        return super().refused(node, path)

    def written_in(self, read: Any) -> list[str]:
        return [f"[{each.label}](#{each.target})" for each in read.dependencies]

    def write_in(self, read: Any, links: list[str]) -> None:
        """Have read write links: an arrow it has as it is, with its details, and one that says something else of a class
        an arrow of it leads to, with that arrow's details. A class may write two arrows to one class, as 15 of this
        repository's do, so an arrow is found by what it says and the class it leads to."""
        held = {(each.target, each.label): each for each in read.dependencies}
        details = {each.target: each.details for each in read.dependencies}
        named = [LinkText(link) for link in links]
        read.dependencies = [
            held.get((link.path, link.words)) or Relationship(target=link.path, kind="dependency", label=link.words, details=dict(details.get(link.path, {})))
            for link in named
        ]

    def named_by(self, node: "PersistentNode", written: str) -> str:
        path = LinkText(written).path
        target = self.target_of(node, path)
        return target.name if target is not None else path.rsplit("/", 1)[-1]

    def target_of(self, node: "PersistentNode", path: str) -> "Optional[Node]":
        """The class at path, or the one of that name alone, as a link the file writes names it."""
        named = [each for each in node._graph_node.practice.reading.in_graph.nodes() if each.name == path and node.loads_type(each.type)]
        return super().target_of(node, path) or (named[0] if len(named) == 1 else None)

    def by_name(self, node: "PersistentNode", written: str) -> str:
        """written, a caller's link to a class, as the arrow to it holds it: with the class's name, and what the arrow
        says: its words, else those of the arrow the class has to it already, else that it uses it."""
        words, held = self._words_of(node, written), self.held_named(node, written)
        return held[0] if held and not words else f"[{words or _DEPENDENCY_LABEL}](#{self.named_by(node, written)})"

    def taken(self, moved: "MovedInGraph", node: "PersistentNode", links: list[str]) -> None:
        """Nothing here: the graph reads the class's file again, which gives its node each arrow it now writes."""


def _is_getter(member: "Property | Operation") -> bool:
    """Whether member is a property code shows by a getter, `@property def count(self)`."""
    return isinstance(member, Operation) and member.is_property


def members_named(names: list[str]) -> str:
    """names as one change keeps the members a new concept groups."""
    return _BETWEEN_NAMES.join(names)
