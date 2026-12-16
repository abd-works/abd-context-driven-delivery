"""ClassCard and SketchFence. The one class-card notation Clean Engineering and DDD both read and write: a class's
members under its heading, read onto a class and written from one.

    + Cart(customer: Customer)          the constructor line, which a card that writes none leaves out
    ------                              properties below
    + << composition >> lines: Line[]   a property, with the relationship its mark names
    	// a note on the property
    ----                                operations below
    + addLine(book: Book): Line
    	// an invariant the operation keeps
    	-> Line.create                  a call the operation makes
    - recalculate()                     a private operation, read as `_recalculate`
    	---<<raises>>--> NoStock        a dependency on another class, written under the member that has it
    ---<<runs>>--> Git                  a dependency of the whole class, below its members

A card may instead gather its members into one section for each concept they serve: a `// Lines` comment at the start
of a line, then that concept's properties and its operations, with no ``----`` between them.

A sketch writes a class's members more loosely, in a fence under its heading (*SketchFence*).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, List, Optional, Sequence, Tuple

from cdd_guidance.practices.clean_engineering.model.base_class_model import is_interface_name
from cdd_guidance.practices.clean_engineering.model.class_stereotypes import marks_in, without_marks
from cdd_guidance.practices.clean_engineering.model.concepts import concept_sections, serves_several_concepts
from cdd_guidance.practices.clean_engineering.model.field_types import Relationship
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.clean_engineering.model.property import Property
from cdd_guidance.practices.source_code import parse_arrow_line
from harness.graph.heading_node_lines import HeadingNodeLines, without_blank_end

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass

PROPERTIES = "------"
OPERATIONS = "----"
CALL = "->"
NOTE = "//"
_RELATIONSHIP_KINDS = {"composition", "aggregation", "association"}
# A member line that declares an operation: its name, after any mark, is followed by its parameters.
_OPERATION_LINE = re.compile(r"^[+\-#~]?\s*(?:\{static\}\s*)?(?:<<[^>]*>>\s*)?[A-Za-z_]\w*\s*\(")
# The ``----`` that divides a card's properties from its operations.
_DIVIDER = re.compile(r"-{4}\s*")


def _property_in(line: str) -> Optional[Property]:
    """The property a member line of a class card writes; none for an operation, or for a mark that names no
    relationship. An optional property may be written `name?: Type` or `name: Type | null`."""
    bare, kind = _without_access(line)
    if ("<<" in line and kind is None) or not bare or re.match(r"^_?\w+\s*\(", bare):
        return None
    prop = Property.from_signature(bare)
    if prop is None:
        return Property(name=bare) if re.match(r"^\w+$", bare) else None
    if kind:
        prop.stereotype = kind
    return prop


def _operation_in(line: str) -> Optional[Operation]:
    """The operation a member line of a class card writes; a `- ` line is private, so its name gets a leading
    underscore."""
    private = line.startswith("- ")
    body, _kind = _without_access(line[2:].strip() if private else line)
    static = _STATIC_MARK.match(body)
    operation = Operation.from_signature(body[static.end():] if static else body)
    if operation is None:
        return None
    operation.is_static = static is not None
    if private and not operation.name.startswith("_"):
        operation.name = f"_{operation.name}"
    return operation


def _operation_listed(line: str) -> Optional[Operation]:
    """The operation a line of a card writes, as ``_operation_in`` reads it, which is written again without an
    underscore when the card marks it private by its `- ` alone."""
    operation = _operation_in(line)
    if operation is not None:
        operation.is_private_by_mark = operation.name.startswith("_") and re.search(rf"(?<!\w){re.escape(operation.name)}\s*\(", line) is None
    return operation


# The kinds of member a declaration names in braces, such as `{static} create(): Cart` or `count: int {property}`:
# answered by the class, handed the class, shown as a property, setting one, or none of them.
MEMBER_KINDS = ("static", "classmethod", "property", "setter", "instance")
_KIND = re.compile(rf"\{{({'|'.join(MEMBER_KINDS)})\}}\s*")


def kind_apart(declaration: str) -> tuple[str, str]:
    """The kind declaration names in braces, wherever it writes it, and the declaration without it; no kind when it
    names none."""
    kinds = _KIND.findall(declaration)
    return (kinds[0] if kinds else ""), _KIND.sub("", declaration).strip()


def member_declared(declaration: str) -> "Property | Operation":
    """The member declaration writes as a member line of a class card, such as `position: int` or `- _write(change:
    NodeChange): None`, `+ ` before it unless it marks its access: an operation when its name is followed by its
    parameters, else a property. A kind it names in braces (``MEMBER_KINDS``) is the member's: `{property}` makes it a
    property, whether or not it writes brackets, and `{static}` or `{classmethod}` an operation the class answers. A
    declaration that writes no member, or one of a kind it cannot be, is refused (*NoMemberWritten*)."""
    kind, written = kind_apart(declaration)
    private = written.startswith("private ")
    if private:
        written = written[len("private "):].strip()
    line = written if written[:1] in ("+", "-", "#", "~") else f"{'-' if private else '+'} {written}"
    member = _operation_in(line) if _OPERATION_LINE.match(line) else _property_in(line)
    if member is None:
        raise NoMemberWritten(declaration)
    why = _not_of_kind(member, kind)
    if why:
        raise NoMemberWritten(declaration, why)
    if kind == "property" and isinstance(member, Operation):
        member = Property(member.name, type_hint=member.return_type)
    member.is_static = kind in ("static", "classmethod")
    member.is_private = private or line.startswith("- ")
    return member


def _not_of_kind(member: "Property | Operation", kind: str) -> str:
    """Why member cannot be of kind; nothing when it can."""
    if kind == "setter":
        return "a setter is written by hand, beside the property it sets: add the property first, with {property}"
    if kind == "classmethod" and isinstance(member, Property):
        return "a class method is an operation, so write its parameters in brackets, as in `{classmethod} empty(): Cart`"
    if kind == "property" and isinstance(member, Operation) and member.parameters:
        return "a property takes no parameters, so write it as `name: type {property}`"
    return ""


class NoMemberWritten(ValueError):
    """A declaration handed to a class's new member writes no member line a card reads, or a member of a kind it cannot
    be (why), so nothing is put in."""

    def __init__(self, declaration: str, why: str = "") -> None:
        said = why or "such as `position: int` or `append(change: NodeChange): NodeChange`"
        super().__init__(f"{declaration!r} declares no property or operation a class card reads{':' if why else ','} {said}")
        self.declaration = declaration


# The mark a card writes before an operation its class answers rather than its instances: `+ {static} create(...)`.
_STATIC_MARK = re.compile(r"^\{static\}\s*")


# The bold line a card lists the invariants no single member governs under, one `- ` bullet each.
INVARIANTS_LIST = "**Invariants**"
# The line that opens a repository written inside its root's card, below the root's own lines, with the repository's
# members after it: `**CartRepository** «Repository»`.
REPOSITORY_IN_ROOT = re.compile(r"^\*\*([A-Za-z_]\w*)\*\*[ \t]*(?:«|<<)[ \t]*Repository[ \t]*(?:»|>>)[ \t]*$", re.MULTILINE)


class ClassCard:
    """The members of one class card in the class-card notation: its intent and constructor above ``------``, its
    properties between ``------`` and ``----``, its operations below, each with the calls and notes written under it,
    the dependencies it names, and, under **Invariants**, the invariants no single member governs. A card that writes no constructor line (``writes_constructor``), as a DDD building
    block's, starts at ``------``. A card that divides only operations it has (``divides_no_operations`` false), as a
    DDD building block's, writes no ``----`` under the properties of a class with none, as a value object is written. One
    written for an edit of the card (``keeps_order``) writes the notes and calls under a member in the order they stand.
    One that lists no invariants (``lists_invariants`` false), as a DDD building block's, whose summary states them,
    writes no **Invariants** list, while it still reads one a card wrote before."""

    def __init__(self, body_lines: List[str], writes_constructor: bool = True, divides_no_operations: bool = True, keeps_order: bool = False, lists_invariants: bool = True) -> None:
        self._lines = list(body_lines)
        self._lists_invariants = lists_invariants
        self._writes_constructor = writes_constructor
        self._divides_no_operations = divides_no_operations
        self._keeps_order = keeps_order
        # The arrows of the class it writes that stand under a member, each as its line.
        self._arrows_under: set[str] = set()

    ## reading

    @property
    def description_length(self) -> int:
        """How many of the card's first lines its description is written on, as ``read_into`` reads its intent: every
        line, paragraphs and `- ` bullets with the lines under them, up to the first that writes anything else, a
        member's signature, a note, a ``------`` or ``----``, the **Invariants** list or a dependency; the blank lines
        before that line counted, so what follows starts on it."""
        for index, line in enumerate(self._lines):
            if self._ends_description(line.strip()):
                return index
        return len(self._lines)

    def _ends_description(self, stripped: str) -> bool:
        """Whether a card's line, stripped, writes something other than its description."""
        return bool(_SIGNATURE.match(stripped) or stripped.startswith(NOTE) or re.fullmatch(r"-{4,}", stripped)
                    or stripped.lower().startswith(INVARIANTS_LIST.lower()) or Relationship.read_line(stripped))

    def read_into(self, oclass: OoadClass) -> None:
        """Read the card onto oclass: its intent, its constructor, its properties and operations, the dependencies it
        names, and the invariants its **Invariants** list names."""
        at = next((index for index, line in enumerate(self._lines) if line.strip().lower().startswith(INVARIANTS_LIST.lower())), len(self._lines))
        # A card that writes the list above its members ends it where they begin; one that writes it below ends with it.
        is_above = not any(line.strip() == PROPERTIES for line in self._lines[:at])
        ends = next((index for index in range(at, len(self._lines)) if is_above and _opens_members(self._lines[index])), len(self._lines))
        oclass.invariants = [line.strip()[2:].strip() for line in self._lines[at + 1:ends] if line.strip().startswith("- ")]
        written = [*self._lines[:at], *self._lines[ends:]]
        # An arrow with members below it keeps its place under the member above it, set in or not; the first one at the
        # start of a line with none below it opens the dependencies that end the card.
        members_end = max((index for index, line in enumerate(written) if line.startswith(("+ ", "- "))), default=-1)
        last = next((index for index, line in enumerate(written) if index > members_end and Relationship.read_line(line) and not line[:1].isspace()), len(written))
        text_lines = written[:last]
        dependencies = Relationship.read_lines([*filter(Relationship.read_line, text_lines), *written[last:]])
        head, members = _split_once(r"(?m)^-{6}\s*$", "\n".join(text_lines))
        intent, constructor_line, constructor_notes, above_divider = self._read_head(head, oclass.name)
        oclass.intent = intent
        oclass.members_above_divider = above_divider
        # A card that writes no `----` may list its operations among its properties: each line says which it is.
        if _concept_lines(members.splitlines()) or not re.search(r"(?m)^\s*-{4}\s*$", members):
            properties, operations = self._read_sections(oclass, members)
        else:
            props_text, ops_text = _split_once(r"(?m)^-{4}\s*$", members)
            properties, operations = self._read_properties(props_text), self._read_operations(ops_text)
        oclass.properties = properties
        for prop in oclass.properties:
            prop.arrow.derive()
        oclass.operations = self._constructors(constructor_line, constructor_notes) + operations
        for relationship in dependencies:
            oclass.arrows.place(relationship)

    def _read_head(self, head: str, class_name: str) -> Tuple[str, str, List[str], List[str]]:
        """The card's intent, its constructor line, the notes under the constructor, and every other member line,
        from the part above ``------``. The intent is the class's language: its definition and the bullets of the terms
        it owns, which a model card writes above the constructor, so a ``-`` bullet there is language, not a private
        member. Only a signature named after the class is its constructor; any other member line there, such as an
        operation or a property of a card that writes no ``------``, or a factory beside the constructor, is no member,
        and is kept to be reported, with the notes under it, since the card's members stand below ``------``."""
        intent_lines: List[str] = []
        notes: List[str] = []
        above_divider: List[str] = []
        constructor_line = ""
        under_constructor = seen_signature = False
        for line in head.splitlines():
            stripped = line.strip()
            if stripped.startswith(NOTE) and under_constructor:
                notes.append(stripped[2:].strip())
            if not stripped and not seen_signature:
                intent_lines.append("")
            if not stripped or stripped.startswith(NOTE):
                continue
            if _SIGNATURE.match(stripped):
                seen_signature = True
                under_constructor = not constructor_line and _signature_name(stripped) == _class_word(class_name)
                if under_constructor:
                    constructor_line = stripped
                else:
                    above_divider.append(stripped)
            elif not seen_signature:
                intent_lines.append(line.rstrip() if _continues_bullet(line, intent_lines) else stripped)
        return _paragraphs(intent_lines), constructor_line, notes, above_divider

    def _constructors(self, constructor_line: str, notes: List[str]) -> List[Operation]:
        constructors = self._read_operations(constructor_line) if constructor_line else []
        for constructor in constructors:
            for note in notes:
                constructor.add_invariant(note)
        return constructors

    def _read_sections(self, oclass: OoadClass, text: str) -> Tuple[List[Property], List[Operation]]:
        """The properties and operations of members gathered into one section for each concept: each `// concept` line
        opens a section, which makes oclass's concept of that name even when no member follows it, and each member line
        in it is an operation when its name is followed by its parameters, else a property, grouped under the concept;
        the notes and calls under a member are its own."""
        props: List[Property] = []
        ops: List[Operation] = []
        concept, last, outside = None, None, False
        lines = text.splitlines()
        names_concepts = _concept_lines(lines)
        for index, line in enumerate(lines):
            stripped = line.strip()
            if index in names_concepts:
                # An empty `//` ends the concept above it: the members under it serve none.
                named = stripped[len(NOTE):].strip()
                outside = not named and (outside or concept is not None)
                concept, last = (oclass.concept_named(named) if named else None), None
                continue
            if _DIVIDER.fullmatch(stripped):
                # A `----` between sections ends the concept above it, as an empty `//` does: the members under it serve
                # none, and stand outside every group.
                outside = outside or concept is not None
                concept, last = None, None
                continue
            if not stripped or stripped.startswith("#"):
                continue
            if _takes_arrow(last, line):
                continue
            if stripped.startswith((NOTE, CALL, "→")):
                (_note_on_operation if isinstance(last, Operation) else _note_on_property)(last, stripped)
                continue
            last = _operation_listed(stripped) if _OPERATION_LINE.match(stripped) else _property_in(stripped)
            if last is None:
                continue
            if concept is not None:
                concept.group(last)
            last.outside_groups = concept is None and outside
            (ops if isinstance(last, Operation) else props).append(last)
        return props, ops

    def _read_properties(self, text: str) -> List[Property]:
        """The properties written between ``------`` and ``----``, each with the notes and calls under it. A member line
        read as no property, such as a private `- _file: Path`, ends the property above it, so the notes under that
        line are never that property's."""
        props: List[Property] = []
        last: Optional[Property] = None
        for line in text.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if _takes_arrow(last, line):
                continue
            if stripped.startswith((NOTE, CALL)):
                _note_on_property(last, stripped)
                continue
            prop = _property_in(stripped)
            if prop is not None:
                props.append(prop)
            if prop is not None or _is_member_line(stripped):
                last = prop
        return props

    def _read_operations(self, text: str) -> List[Operation]:
        """The operations written under ``----``, each with the notes and calls under it. A member line read as no
        operation, such as a property written among them, ends the operation above it, so the notes and calls under
        that line are never that operation's."""
        ops: List[Operation] = []
        last: Optional[Operation] = None
        for line in text.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if _takes_arrow(last, line):
                continue
            if stripped.startswith((NOTE, CALL, "→")):
                _note_on_operation(last, stripped)
                continue
            operation = _operation_listed(stripped)
            if operation is not None:
                ops.append(operation)
            if operation is not None or _is_member_line(stripped):
                last = operation
        return ops

    def lines_of(self, oclass: OoadClass, properties: Optional[List[Property]] = None) -> List[str]:
        """oclass's members as the card writes them: properties, every one of oclass's when none are given."""
        constructors = [operation for operation in oclass.operations if _builds(oclass, operation)]
        members = [*oclass.properties, *oclass.operations] if self._keeps_order else []
        held = {item.line() for item in oclass.dependencies}
        self._arrows_under = {mark for member in members for mark in member.marks_under if mark in held}
        lines: List[str] = []
        if self._writes_constructor:
            lines.append(public_line(_constructor_line(oclass, constructors)))
            for operation in constructors:
                lines.extend(self._lines_under(operation))
        lines.append(PROPERTIES)
        properties = oclass.properties if properties is None else properties
        if serves_several_concepts([*properties, *self._operations_of(oclass)]):
            lines.extend(self.section_lines(oclass, properties))
        else:
            lines.extend(self.property_lines(properties))
            operations = self.operation_lines(oclass)
            if operations or self._divides_no_operations:
                lines.append(OPERATIONS)
            lines.extend(operations)
        lines.extend(line for item in oclass.dependencies if item.line() not in self._arrows_under for line in item.lines())
        if oclass.invariants and self._lists_invariants:
            lines.extend(["", INVARIANTS_LIST, ""])
            lines.extend(f"- {item}" for item in oclass.invariants)
        return lines

    def property_lines(self, properties: List[Property]) -> List[str]:
        """Each property's line, with the calls and notes under it."""
        return [line for prop in properties for line in (property_line(prop), *self._lines_under(prop))]

    def operation_lines(self, oclass: OoadClass) -> List[str]:
        """Each of oclass's operations but its constructor, with the calls and invariants under it; an interface's
        private operations are no part of it."""
        return [line for operation in self._operations_of(oclass) for line in (operation_line(operation), *self._lines_under(operation))]

    def _lines_under(self, member: "Property | Operation") -> List[str]:
        if not self._keeps_order:
            return member.card_notes
        return [line for line in member_lines_under(member) if line.strip() in self._arrows_under or Relationship.read_line(line) is None]

    def section_lines(self, oclass: OoadClass, properties: List[Property]) -> List[str]:
        """The members gathered into one section for each concept, in the order the concepts first come: a `// concept`
        line, then the concept's properties and its operations; the class's identity comes first, under no line, and the
        members under no concept a person wrote after a concept follow its section under an empty `//`, which keeps them
        out of it. A blank line stands before every concept's line, so each section reads apart."""
        lines: List[str] = []
        for index, (concept, members) in enumerate(concept_sections(properties, self._operations_of(oclass))):
            if concept is not None or index:
                lines.extend(["", NOTE if concept is None else f"{NOTE} {concept.name}"])
            lines.extend(self.property_lines([member for member in members if isinstance(member, Property)]))
            lines.extend(line for member in members if isinstance(member, Operation) for line in (operation_line(member), *self._lines_under(member)))
        return lines

    def _operations_of(self, oclass: OoadClass) -> List[Operation]:
        """oclass's operations a card lists below its properties: all but its constructor, and none of an interface's
        private ones."""
        return [operation for operation in oclass.operations
                if not (_builds(oclass, operation) or (is_interface_name(oclass.name) and operation.name.startswith("_")))]


class ClassCardLines(HeadingNodeLines):
    """The lines a class card is written on in a model document: its heading and the lines under it, as
    *HeadingNodeLines* takes them, whose description is the whole part of the card its read takes as the class's
    description (``ClassCard.description_length``), paragraphs and `- ` bullets with the lines under them, so an edit
    of the description writes over every line a read gives it from, never only the paragraphs before the first bullet."""

    def described(self, description: str) -> None:
        """Write description in place of the card's description, every line after it as it was, such as the card's
        members; no paragraph for an empty description."""
        heading, *under = self.text
        rest = under[ClassCard(under).description_length:]
        paragraph = ["", *description.strip().splitlines()] if description.strip() else []
        ending = [""] * (len(under) - len(without_blank_end(under)))
        self._written_over([heading, *paragraph, *(["", *rest] if rest else ending)])

    def _written_over(self, lines: List[str]) -> None:
        """Write lines in place of the card's own, moving each member of the card by the lines put in or taken out above
        it: its lines written over as one block would leave every member where it was (card e8ba6f4fecb3)."""
        start, end = self._span
        held, ending = self._file_lines, self._texts.new_line(self._path)
        self.rewrite_file("".join([*held[: start - 1], *(f"{line}{ending}" for line in lines), *held[end:]]))


def _continues_bullet(line: str, above: List[str]) -> bool:
    """Whether line, set in, goes on the bullet written just above it, as a business rule on the next line of a
    responsibility bullet does: it keeps how far it is set in, so it stays part of that bullet when written again."""
    if not line[:1].isspace() or not above or not above[-1]:
        return False
    return above[-1].lstrip().startswith(("- ", "* ")) or above[-1][:1].isspace()


def _paragraphs(lines: List[str]) -> str:
    """lines as one text, each run of blank lines between them kept as one paragraph break, none at either end."""
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return text.strip("\n")


def property_line(prop: Property) -> str:
    """A property as a card writes it, with the << composition|aggregation|association >> written or drawn on it; a
    property nobody marked is written plain."""
    kind = (prop.stereotype or "").lower()
    mark = f"<< {kind} >> " if kind in _RELATIONSHIP_KINDS else ""
    return public_line(f"{mark}{prop.save()}")


def operation_line(operation: Operation) -> str:
    """An operation as a card writes it, with `{static}` before the name of one its class answers rather than its
    instances; one read from a card that marks it private by its `-` alone is written so again (`- words(): int`)."""
    written = operation.save()
    if operation.is_private_by_mark:
        written = written.replace("- _", "- ", 1)
    if not operation.is_static:
        return public_line(written)
    return f"- {{static}} {written[2:]}" if written.startswith("- ") else f"+ {{static}} {written}"


def _builds(oclass: OoadClass, operation: Operation) -> bool:
    """Whether operation is the class's constructor, named after the class or as a code language names one."""
    return operation.name == oclass.name or operation.is_constructor


def _constructor_line(oclass: OoadClass, constructors: List[Operation]) -> str:
    """Markdown names the constructor after the class, with its parameters and no return type; a class with none is
    built from its properties."""
    if constructors:
        operation = constructors[0]
        if not operation.is_constructor:
            return operation.save()
        return f"{oclass.name}({', '.join(parameter.save() for parameter in operation.parameters)})"
    params = ", ".join(f"{prop.name}: {prop.type_hint}" if prop.type_hint else prop.name for prop in oclass.properties)
    return f"{oclass.name}({params})"


def lines_under(callees: List[str], notes: List[str], order: Sequence[str] = ()) -> List[str]:
    """The notes and calls written under a member, indented, notes first as the model files hold them; or in order, the
    mark of each line a person wrote there, an arrow's being its whole line, with any more after them."""
    left = {NOTE: list(notes), CALL: list(callees)}
    written = [f"\t{mark} {left[mark].pop(0)}" if mark in left else f"\t{mark}" for mark in order if left.get(mark, True)]
    return [*written, *(f"\t{mark} {each}" for mark, rest in left.items() for each in rest)]


def member_lines_under(member: "Property | Operation") -> List[str]:
    """The notes and calls under member, in the order its card writes them (``marks_under``), as an edit of the card
    keeps them."""
    notes = member.invariant_lines() if isinstance(member, Operation) else member.notes()
    return lines_under(member.callees, notes, member.marks_under)


def public_line(body: str) -> str:
    """Public members lead with +. A leading - is already the private mark."""
    return body if body.startswith(("+", "-")) else f"+ {body}"


def _without_access(line: str) -> Tuple[str, Optional[str]]:
    """A member line without its leading `+` and its `<< composition >>` mark, and the relationship kind that mark
    names: composition, aggregation, association, or none."""
    if line.startswith("+"):
        line = line[1:].strip()
    marked = re.match(r"^<<\s*(\w+)\s*>>\s*", line)
    if marked is None:
        return line, None
    kind = marked.group(1).lower()
    return line[marked.end():].strip(), kind if kind in _RELATIONSHIP_KINDS else None


def _concept_lines(lines: List[str]) -> set:
    """The index of each line under ``------`` that names the concept the members below it serve (``// Lines``): a `//`
    comment at the start of the line with a blank line, a ``----``, or nothing above it, as a blank line stands before
    every concept line. A card of concept sections writes no ``----`` between its properties and its operations, so on
    one that does, a `//` written directly under a member is a note on that member, set in or not, and a card written
    before concepts existed reads its notes as notes."""
    divided = any(_DIVIDER.fullmatch(line) for line in lines)
    return {
        index for index, line in enumerate(lines)
        if line.startswith(NOTE) and (not divided or index == 0 or not lines[index - 1].strip() or _DIVIDER.fullmatch(lines[index - 1]))
    }


def _is_member_line(stripped: str) -> bool:
    """Whether a card's line, stripped, declares a member: it leads with the `+` of a public member or the `- ` of a
    private one."""
    return stripped.startswith(("+", "- "))


def _opens_members(line: str) -> bool:
    """Whether line opens the part of a card that lists its members: its constructor's line, or the ``------``."""
    return line.startswith("+ ") or line.strip() == PROPERTIES


def _takes_arrow(member: "Property | Operation | None", line: str) -> bool:
    """Whether line is an arrow to another class, which member, the one above it, keeps the place of among its notes and
    calls; the class holds what it says (``ClassCard.read_into``)."""
    arrow = Relationship.read_line(line)
    if arrow is not None and member is not None:
        member.marks_under.append(arrow.line())
    return arrow is not None


def _note_on_property(prop: Optional[Property], stripped: str) -> None:
    """A `//` note or `->` call written under the property above it."""
    if prop is None:
        return
    if stripped.startswith(NOTE):
        prop.take_note(stripped[2:])
        prop.marks_under.append(NOTE)
    else:
        prop.callees.append(stripped[2:].strip())
        prop.marks_under.append(CALL)


def _note_on_operation(operation: Optional[Operation], stripped: str) -> None:
    """A `//` invariant or `->` call written under the operation above it."""
    if operation is None:
        return
    if stripped.startswith(NOTE):
        operation.add_invariant(stripped[2:])
        operation.marks_under.append(NOTE)
        return
    arrow = parse_arrow_line(stripped)
    callee = arrow[1] if arrow else stripped[2:].strip()
    if callee and callee not in operation.callees:
        operation.callees.append(callee)
        operation.marks_under.append(CALL)


def _split_once(separator: str, text: str) -> Tuple[str, str]:
    """The text before the first separator line and the text after it; all of it before when there is none."""
    parts = re.split(separator, text, maxsplit=1)
    return parts[0], parts[1] if len(parts) > 1 else ""


# A constructor or member signature above ``------``: a ``+`` line, a ``-`` private member named straight before its
# parentheses (``- _build(…)``), or a bare call ``Name(…)`` / ``new Name(…)``. A ``- `` bullet of prose, such as a
# term's language, is none of these.
_SIGNATURE = re.compile(r"^(?:\+|-\s*_?\w+\(|(?:new\s+)?\w+\()")
# The name a signature above ``------`` declares, after its access mark, ``new``, a ``{static}`` mark and any
# ``<< >>`` mark: ``Cart`` in ``+ Cart(customer: Customer)`` and ``new Cart(…)``, ``load`` in ``+ load(id: str)``.
_SIGNATURE_NAME = re.compile(r"^[+\-]?\s*(?:new\s+)?(?:\{static\}\s*)?(?:<<[^>]*>>\s*)?(_?\w+)")


# A class named in a heading with the file it is written in, in brackets after it: `AdoptedCode (code_story_map.py)`.
_BRACKETED_FILE = re.compile(r"\s+\([^)]*\)\s*$")


def _class_word(heading_name: str) -> str:
    """The class a heading names, without a trailing bracketed file, which the constructor is named after."""
    return _BRACKETED_FILE.sub("", heading_name)


def _signature_name(signature: str) -> str:
    """The name the signature declares; empty when it names none."""
    named = _SIGNATURE_NAME.match(signature)
    return named.group(1) if named else ""
_REFERENCE = re.compile(r"^-?\s*(?:→|->)?\s*([A-Za-z][\w ·]*?)\s*\(by\s+([A-Za-z_]\w*)\s*\)")
_IDENT = re.compile(r"^[A-Za-z_]\w*$")
_REPOSITORY_OPERATIONS = re.compile(r"[/,]")
# Lines in a fence that belong to a map, not to the class: integration arcs and event lists.
_MAP_LINES = ("- ", "→", "pattern:", "crosses:", "integrat", "direction:")
_INVARIANT = "invariant:"


@dataclass
class FenceRead:
    """What a sketch fence says beyond the class's members: the invariants it lists, and each repository it names
    with the collection operations the line below lists."""

    invariants: List[str] = field(default_factory=list)
    repositories: List[Tuple[str, List[str]]] = field(default_factory=list)


class SketchFence:
    """The sketch fence under a class's heading, read line by line onto the class: `invariant:` lines are its
    invariants; `refs:` entries other classes it holds by identity; `repo:` a repository that keeps it, with the
    collection operations the line below lists; a `-> call` under an operation one of its calls; a member line in the
    class-card notation a member as on a card; anything else a sketch member: `Name <<Stereotype>>` an owned member, a
    line with calls under it or with parameters an operation, a single word a property."""

    def __init__(self, lines: List[str]) -> None:
        self._lines = [self._without_note(raw) for raw in lines]
        self._index = 0
        self._last: Property | Operation | None = None

    def read_into(self, oclass: OoadClass) -> FenceRead:
        """Read every line onto oclass; answer the invariants and repositories the fence names."""
        read = FenceRead()
        while self._index < len(self._lines):
            line = self._lines[self._index]
            self._index += 1
            if line and not line.startswith("```"):
                self._read_line(oclass, line, read)
        return read

    def _read_line(self, oclass: OoadClass, line: str, read: FenceRead) -> None:
        lower = line.lower()
        if lower.startswith(_INVARIANT):
            read.invariants.append(line.split(":", 1)[1].strip())
            return
        if lower.startswith("refs:"):
            self._read_references(oclass)
            return
        if lower.startswith("repo:"):
            read.repositories.append(self._repository(line.split(":", 1)[1].strip()))
            return
        if line.startswith(CALL) and isinstance(self._last, Operation):
            self._last.callees.append(line[len(CALL):].strip())
            return
        if line.endswith(":") or line.startswith(_MAP_LINES):
            return
        if line.startswith(("+", "-")):
            self._last = self._member(oclass, line)
            return
        self._last = None
        self._add_sketch_member(oclass, line, self._calls_below())

    def _member(self, oclass: OoadClass, line: str) -> Property | Operation | None:
        """A member line in the class-card notation, added to oclass: an operation when it has parameters."""
        if "(" in line:
            operation = _operation_in(line)
            if operation is not None:
                operation.sequential_order = len(oclass.operations) + 1
                oclass.operations.append(operation)
            return operation
        prop = _property_in(line)
        if prop is not None:
            prop.sequential_order = len(oclass.properties) + 1
            oclass.properties.append(prop)
        return prop

    def _add_sketch_member(self, oclass: OoadClass, line: str, calls: List[str]) -> None:
        tokens = without_marks(line.replace("**", "").replace("`", "")).replace("()", " ").split()
        if not tokens:
            return
        if marks_in(line):
            owned = Property(tokens[0][0].lower() + tokens[0][1:], len(oclass.properties) + 1, tokens[0])
            owned.stereotype = "composition"
            oclass.properties.append(owned)
            return
        if calls or len(tokens) > 1 or "(" in line:
            operation = Operation(tokens[0].split("(", 1)[0], len(oclass.operations) + 1)
            operation.take_parameters([token for token in tokens[1:] if _IDENT.match(token)])
            operation.callees.extend(calls)
            oclass.operations.append(operation)
            return
        oclass.properties.append(Property(tokens[0], len(oclass.properties) + 1))

    def _read_references(self, oclass: OoadClass) -> None:
        """The `refs:` entries below: each another class oclass holds by its identity."""
        while self._index < len(self._lines) and _REFERENCE.match(self._lines[self._index]):
            target, identity = _REFERENCE.match(self._lines[self._index]).groups()
            held = Property(identity, len(oclass.properties) + 1, target.split("·")[-1].strip())
            held.stereotype = "association"
            oclass.properties.append(held)
            self._index += 1

    def _repository(self, named: str) -> Tuple[str, List[str]]:
        """The repository a `repo:` line names, with the collection operations the line below lists."""
        following = self._lines[self._index] if self._index < len(self._lines) else ""
        if not following or following.endswith(":"):
            return named, []
        self._index += 1
        names = (part.strip().rstrip("()") for part in _REPOSITORY_OPERATIONS.split(following))
        return named, [name for name in names if _IDENT.match(name)]

    def _calls_below(self) -> List[str]:
        calls: List[str] = []
        while self._index < len(self._lines) and self._lines[self._index].startswith(CALL):
            calls.append(self._lines[self._index][len(CALL):].strip())
            self._index += 1
        return calls

    def _without_note(self, raw: str) -> str:
        stripped = raw.strip()
        return "" if stripped.startswith(NOTE) else stripped.split(NOTE, 1)[0].strip()
