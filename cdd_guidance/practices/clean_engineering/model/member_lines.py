"""MemberLines. The lines a class's declaration spans in a code file, as a person wrote them, with each member's own
lines among them: a member declared again has only its head written, and a member moved is moved as it stands, so its
body, its decorators and the comments above it are never written again by a render that keeps less."""

from __future__ import annotations

import re
from dataclasses import replace
from typing import TYPE_CHECKING, List, Optional

from cdd_guidance.practices.clean_engineering.model.class_parts import is_private_member, members_called
from cdd_guidance.practices.clean_engineering.model.concepts import concept_in
from cdd_guidance.practices.clean_engineering.model.member_declaration import DeclaredParameter, MemberDeclaration
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.clean_engineering.model.property import Property
from cdd_guidance.practices.clean_engineering.model.type_refs import default_apart
from harness.annotations.name import Name

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
    from cdd_guidance.practices.clean_engineering.model.code_class_model import CodeClass

# How a line above a member's declaration starts when it is the member's: a decorator, or a comment.
_OF_THE_MEMBER_BELOW = ("@", "#", "//", "/*", "*")


class MemberNotMovable(ValueError):
    """A member is moved where it cannot stand: before one of another kind, to no class, to a class that already holds one
    of its name, or to one no code of the member's language declares; nothing is written."""

    def __init__(self, member: str, why: str) -> None:
        super().__init__(f"cannot move {member}: {why}")
        self.member = member


class MemberLines:
    """*MemberLines* are the lines of read, a class as its language reads them, each member's own lines found among
    them: its declaration and body, with the decorators and the comments right above it, but for the comment that names
    the concept it and the members after it serve."""

    def __init__(self, read: "CodeClass", lines: List[str]) -> None:
        self.read = read
        self.lines = list(lines)
        # The lines a Python class's last member ends the class on; a brace language's class ends on a line of its own.
        self._closing = 0 if read.language.suffixes[0] == ".py" else 1

    def holds(self, name: str) -> bool:
        return bool(members_called(self.read, name))

    def member(self, name: str) -> "Operation | Property":
        """The member called name."""
        return members_called(self.read, name)[0]

    def unshown_parameters(self, name: str) -> dict[str, int]:
        """Each parameter of the operation called name that a class card does not show, as written
        (``MemberHead.unshown_parameters``), with the line the operation is declared on, counted from the class's first."""
        unshown = {}
        for member in (each for each in members_called(self.read, name) if isinstance(each, Operation)):
            start, end = self._span(member)
            head = self.read.member_head(member, self.lines[start:end], member.line - 1 - start)
            unshown.update(dict.fromkeys(head.unshown_parameters, member.line))
        return unshown

    def renamed(self, name: str, renamed: str) -> List[str]:
        """The class's lines with the member called name called renamed, declared as it is."""
        member = members_called(self.read, name)[0]
        if isinstance(member, Property):
            return self.redeclared(name, MemberDeclaration(renamed, False))
        return self.redeclared(name, MemberDeclaration(renamed, True, parameters=self._as_they_are(member)))

    def redeclared(self, name: str, declared: MemberDeclaration) -> List[str]:
        """The class's lines with the member called name declared as declared says; a getter and setter of one name are
        renamed together, and a constructor's parameter that sets a field follows the field's name and type."""
        members = members_called(self.read, name)
        chosen = next((each for each in members if getattr(each, "is_setter", False) == (declared.kind == "setter")), members[0])
        declared = self._as_code_names(chosen, declared)
        written = list(self.lines)
        for member, said in sorted(self._declarations(members, chosen, declared), key=lambda edit: -(edit[0].line or 0)):
            start, end = self._span(member)
            lines = self.read.member_head(member, self.lines[start:end], member.line - 1 - start).redeclared(said)
            assigned = isinstance(chosen, Property) and member is not chosen
            written[start:end] = self._field_assigned(lines, chosen.name, declared.name) if assigned else lines
        return written

    def _as_code_names(self, chosen: "Operation | Property", declared: MemberDeclaration) -> MemberDeclaration:
        """declared under the name the code gives chosen when chosen is the constructor and declared names it after the
        class, as a class card writes a constructor: the code keeps its language's own name for it (`__init__`)."""
        if declared.name != self.read.name or chosen is not self.read.constructor():
            return declared
        return replace(declared, name=chosen.name)

    def _declarations(self, members: list, chosen: "Operation | Property", declared: MemberDeclaration) -> list:
        """Each member declared writes over, with what it says of it: chosen, the others of its name once it is called
        otherwise, and the constructor whose parameter sets or declares chosen, a field."""
        constructor = self._constructor_setting(chosen)
        edits = [(constructor, self._with_parameter(constructor, chosen, declared))] if constructor is not None and not declared.is_operation else []
        if not self._is_parameter(chosen):
            edits.append((chosen, declared))
        others = [each for each in members if each is not chosen and each.name != declared.name]
        return edits + [(each, MemberDeclaration(declared.name, True, parameters=self._as_they_are(each))) for each in others]

    def _constructor_setting(self, member: "Operation | Property") -> Optional[Operation]:
        """The constructor a parameter of which sets member, a field of its name; none for any other member."""
        constructor = self.read.constructor() if isinstance(member, Property) else None
        is_set = constructor is not None and any(each.name.rstrip("?") == member.name for each in constructor.parameters)
        return constructor if is_set else None

    def _is_parameter(self, member: "Operation | Property") -> bool:
        """Whether the constructor's parameter declares member, as a TypeScript `private readonly page: Page` does, so
        it has no line of its own."""
        constructor = self.read.constructor() if isinstance(member, Property) else None
        return constructor is not None and constructor.line <= (member.line or 0) <= (constructor.end_line or 0)

    def removed(self, name: str) -> List[str]:
        """The class's lines without the member called name, nor the constructor's parameter that sets it when it is a
        field, nor the statement assigning it, so the code sets no field the class does not declare."""
        members = members_called(self.read, name)
        constructor = self._constructor_setting(members[0])
        if constructor is None:
            return self.taken_out(name)
        start, end = self._span(constructor)
        kept = tuple(each for each in self._as_they_are(constructor) if each.name != members[0].name)
        lines = self.read.member_head(constructor, self.lines[start:end], constructor.line - 1 - start).redeclared(MemberDeclaration(constructor.name, True, parameters=kept))
        assigned = self.read.language.assignment(members[0].name)
        lines = self._without(lines, assigned)
        without = [*self.lines[:start], *lines, *self.lines[end:]]
        return without if self._is_parameter(members[0]) else self._again(without).taken_out(name)

    def _without(self, lines: List[str], statement: str) -> List[str]:
        """lines, an operation's, without each that says statement and no more, with `pass` in its place where it was
        all a Python block, such as an `if`, ran."""
        kept: List[str] = []
        for at, line in enumerate(lines):
            if line.strip() != statement:
                kept.append(line)
            elif not self._closing and _runs_alone(line, kept, [each for each in lines[at + 1:] if each.strip() != statement]):
                kept.append(f"{line[:len(line) - len(line.lstrip())]}pass")
        return kept

    def _again(self, lines: List[str]) -> "MemberLines":
        """The members of the class as its language reads lines."""
        return MemberLines(self.read.span_read(lines, type(self.read.declared_in)), lines)

    @staticmethod
    def _as_they_are(operation: Operation) -> tuple[DeclaredParameter, ...]:
        return tuple(DeclaredParameter.as_it_is(each) for each in operation.parameters)

    def _with_parameter(self, constructor: Operation, field: Property, declared: MemberDeclaration) -> MemberDeclaration:
        """constructor as it is, but for its parameter that sets field, of the name and type declared gives the field."""
        return MemberDeclaration(constructor.name, True, parameters=tuple(
            DeclaredParameter(declared.name, declared.type_hint, was=each.name) if each.name == field.name else each for each in self._as_they_are(constructor)))

    def _field_assigned(self, lines: List[str], name: str, renamed: str) -> List[str]:
        """lines with the statement that assigns the parameter called name to its field assigning renamed."""
        was, now = (self.read.language.assignment(each) for each in (name, renamed))
        return [line.replace(was, now) if line.strip() == was else line for line in lines]

    def moved_before(self, name: str, other: str) -> List[str]:
        """The class's lines with the member called name just before the one called other."""
        return self._again(self.taken_out(name)).put_before(self.block(name), other)

    def put_before(self, block: List[str], other: str) -> List[str]:
        """The class's lines with block, the lines of a member taken out of them, just before the member called other, a
        blank line between the two unless both are fields."""
        member = members_called(self.read, other)[0]
        start, _ = self._span(member)
        return [*self.lines[:start], *block, *([""] if isinstance(member, Operation) else []), *self.lines[start:]]

    def block(self, name: str) -> List[str]:
        """The lines of the member called name, a getter with its setter, as they stand; refused for a field the
        constructor's parameter declares, which has no line of its own to move (*MemberNotMovable*)."""
        if any(self._is_parameter(each) for each in members_called(self.read, name)):
            raise MemberNotMovable(name, "a parameter of the constructor declares it, so it is moved by declaring the constructor again")
        spans = [self._span(each) for each in members_called(self.read, name)]
        return [line for at, (start, end) in enumerate(spans) for line in [*([""] if at else []), *self.lines[start:end]]]

    def taken_out(self, name: str) -> List[str]:
        """The class's lines without the member called name, one blank line left where it stood between two others, and
        `pass` where a Python class is left with no member."""
        lines, members = list(self.lines), members_called(self.read, name)
        for start, end in sorted((self._span(each) for each in members), reverse=True):
            opens = start and lines[start - 1].rstrip().endswith((":", "{"))
            while opens and end < len(lines) - self._closing and not lines[end].strip():
                end += 1
            if start and not lines[start - 1].strip():
                while end < len(lines) and not lines[end].strip():
                    end += 1
                start -= end >= len(lines) - self._closing
            lines[start:end] = []
        is_left_empty = len(members) == len([*self.read.properties, *self.read.operations])
        return [*lines, "    pass"] if is_left_empty and not self._closing else lines

    def assigns(self, name: str) -> bool:
        """Whether the constructor assigns a field called name on the object (`self.root = ""`), a field the class's
        read declares on no line of its own."""
        return bool(self._assigning(name))

    def assigned_at(self, name: str) -> int:
        """The line, counted from the class's first, the constructor assigns the field called name on."""
        return min(self._assigning(name))

    def assignment_taken_out(self, name: str) -> List[str]:
        """The class's lines without each statement of the constructor assigning the field called name, every other
        statement as it was, and `pass` where a Python constructor is left with none."""
        taken = self._assigning(name)
        lines = [line for at, line in enumerate(self.lines) if at not in taken]
        start, end = self._span(self.read.constructor())
        end -= len(taken)
        opened = next(at for at in range(start, end) if lines[at].rstrip().endswith((":", "{")))
        if self._closing or any(line.strip() for line in lines[opened + 1:end]):
            return lines
        first = self.lines[min(taken)]
        return [*lines[:opened + 1], f"{first[:len(first) - len(first.lstrip())]}pass", *lines[opened + 1:]]

    def _assigning(self, name: str) -> set[int]:
        """The lines, counted from the class's first, of each statement of the constructor assigning the field called
        name, a statement over several lines with each of its lines; none when the class has no constructor."""
        constructor = self.read.constructor()
        if constructor is None:
            return set()
        assigning = re.compile(rf"^\s*(?:self|this)\.{re.escape(name)}\s*(?::[^=]*)?=(?!=)")
        start, end = self._span(constructor)
        taken: set[int] = set()
        at = start
        while at < end:
            if not assigning.match(self.lines[at]):
                at += 1
                continue
            opened = 0
            while at < end:
                taken.add(at)
                opened += sum(self.lines[at].count(mark) for mark in "([{") - sum(self.lines[at].count(mark) for mark in ")]}")
                at += 1
                if opened <= 0:
                    break
        return taken

    def stands_before(self, name: str, other: str) -> bool:
        """Whether the member called name is written just before the one called other, as a move of it leaves them."""
        ordered = sorted([*self.read.properties, *self.read.operations], key=lambda each: each.line or 0)
        after = [ordered[at + 1] for at, each in enumerate(ordered[:-1]) if each is members_called(self.read, name)[-1]]
        return after[:1] == members_called(self.read, other)[:1]

    def added(self, member: "Operation | Property", kind: str = "", inherited: "List[Operation] | None" = None) -> List[str]:
        """The class's lines with member, a new one of kind, one of ``MEMBER_KINDS`` or none, as its language renders it,
        put in among them (``put_in``); as they are when the class holds a member of its name, or its constructor
        assigns a field of that name. A property of no kind goes in as the class writes its properties: a getter whose
        body is still to write in a class that writes them so. inherited are the getters and setters of the classes it
        extends, so a constructor added sets the field behind a read-only property it inherits (``field_behind``)."""
        if self.holds(member.name) or self.assigns(member.name):
            return self.lines
        if not kind and isinstance(member, Property) and self.read.writes_properties_as_getters():
            kind = "property"
        alone = self._again(self.lines).read
        # Its getters and setters stay, so a constructor added sets the field behind a read-only property (field_behind).
        alone.properties, alone.operations = [], alone.accessors()
        alone.inherited_accessors = list(inherited or [])
        alone.member_put_on(self._of_no_kind(alone, member, kind))
        rendered = self._again(alone.span_render(alone))
        if not rendered.holds(member.name):
            rendered = self._again(rendered.declaring_alone(member.name))
        if kind:
            written = rendered.member(member.name)
            parameters = self._as_they_are(written) if isinstance(written, Operation) else ()
            rendered = self._again(rendered.redeclared(member.name, MemberDeclaration(member.name, isinstance(written, Operation), parameters=parameters, kind=kind)))
        return self.put_in(rendered.block(member.name), rendered.member(member.name))

    def declaring_alone(self, field: str) -> List[str]:
        """The class's lines with field declared on a line of its own in place of the constructor that assigns it, as
        `total;` in JavaScript, whose render of a new class has the constructor assign each field and declares none."""
        start, end = self._span(self.read.constructor())
        return [*self.lines[:start], f"  {self.read.language.identifier(field)};", *self.lines[end:]]

    @staticmethod
    def _of_no_kind(alone: "CodeClass", member: "Operation | Property", kind: str) -> "Operation | Property":
        """member as a member of alone's language, the class read again without its members, before its declaration says
        its kind: the operation a getter is, for a property."""
        if isinstance(member, Property) and kind != "property":
            return alone.load_property(member)
        if isinstance(member, Operation):
            plain = alone.load_operation(member)
            plain.is_static = False
            return plain
        returned, _default = default_apart(member.type_hint)
        getter = alone.operation_type(member.name, return_type=returned)
        getter.description, getter.is_private = member.description, member.is_private
        return getter

    def put_in(self, block: List[str], member: "Operation | Property") -> List[str]:
        """The class's lines with block, the lines of member, a member of another class of its language, after its last
        member of the same kind: a field after its fields, a constructor before its operations, and a public operation
        before its private ones."""
        members = [*self.read.operations, *self.read.properties]
        lines = self.lines if members else [line for line in self.lines if line.strip() != "pass"]
        if not members:
            end = len(lines) - self._closing
            return [*lines[:end], *block, *lines[end:]]
        before = self._followed_by(member)
        if before is None:
            end = max(self._end(each) for each in self.read.operations or self.read.properties)
            parted = isinstance(member, Operation)
            return [*lines[:end], *([""] if parted else []), *block, *lines[end:]]
        start = self._span(before)[0]
        if isinstance(member, Operation):
            return [*lines[:start], *block, "", *lines[start:]]
        fields = [self._span(each)[1] for each in self.read.properties if not self._is_parameter(each)]
        return [*lines[:max(fields)], *block, *lines[max(fields):]] if fields else [*lines[:start], *block, "", *lines[start:]]

    def _followed_by(self, member: "Operation | Property") -> Optional[Operation]:
        """The first operation of the class member goes before; none when it goes after them all. A Python class marks its
        private operations by name alone, so a public one goes before the first `_` one (card dea1ebf31dac)."""
        operations = sorted(self.read.operations, key=lambda each: each.line or 0)
        if isinstance(member, Property) or self.read.is_constructor(member):
            return next(iter(operations), None)
        private = [each for each in operations if is_private_member(each) and not self.read.is_constructor(each)]
        return private[0] if private and not is_private_member(member) else None

    def _span(self, member: "Operation | Property") -> tuple[int, int]:
        """The first line of member's own lines and the line after the last, counted from the class's first."""
        start = min(member.line, getattr(member, "decorated_from", None) or member.line) - 1
        while start > 0 and self._is_above(self.lines[start - 1]):
            start -= 1
        return start, self._end(member)

    @staticmethod
    def _is_above(line: str) -> bool:
        said = line.strip()
        return said.startswith(_OF_THE_MEMBER_BELOW) and concept_in(said.lstrip("#/ ")) is None

    def _end(self, member: "Operation | Property") -> int:
        if isinstance(member, Operation):
            return member.end_line or member.line
        depth = 0
        for at in range(member.line - 1, len(self.lines)):
            depth += sum(self.lines[at].count(opening) - self.lines[at].count(closing) for opening, closing in ("()", "[]", "{}"))
            if depth <= 0:
                return at + 1
        return member.line

    def moved_after(self, name: str, other: str) -> List[str]:
        """The class's lines with the member called name just after the one called other, as ``moved_before`` puts it
        just before."""
        return self._again(self.taken_out(name)).put_after(self.block(name), other)

    def put_after(self, block: List[str], other: str) -> List[str]:
        """The class's lines with block, the lines of a member taken out of them, just after the member called other, a
        blank line between the two unless both are fields."""
        written = members_called(self.read, other)
        end = max(self._end(each) for each in written)
        return [*self.lines[:end], *([""] if isinstance(written[0], Operation) else []), *block, *self.lines[end:]]


def _runs_alone(line: str, above: List[str], below: List[str]) -> bool:
    """Whether line, a Python statement between above and below, is all the block it is in runs."""
    opens = next((each for each in reversed(above) if each.strip() and not each.strip().startswith("#")), "")
    after = next((each for each in below if each.strip()), "")
    return opens.rstrip().endswith(":") and not after.startswith(line[:len(line) - len(line.lstrip())])
