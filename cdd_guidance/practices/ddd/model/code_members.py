"""An edit of several members of a building block written in the code that declares it, each on the member's own lines."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, Callable

from cdd_guidance.practices.clean_engineering.model import Operation, Property
from cdd_guidance.practices.clean_engineering.model.member_declaration import DeclaredParameter, MemberDeclaration
from cdd_guidance.practices.clean_engineering.model.member_lines import MemberLines
from cdd_guidance.practices.ddd.model.one_name import is_one_name

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.code_class_model import CodeClass
    from cdd_guidance.practices.clean_engineering.model.code_lines import CodeLines
    from cdd_guidance.practices.clean_engineering.model.type_imports import TypeImports

# The head of a member a class gives a value, `checkOut = (order: Order) => {`, or of a generic operation, `checkOut<T>(`.
_MEMBER_HEAD = re.compile(
    r"(?P<indent>[ \t]*)(?:(?:public|private|protected|static|readonly|override|declare|async)\s+)*(?P<name>#?[A-Za-z_$][\w$]*)[?!]?\s*(?:=(?!=)|:|<.*>\s*\()"
)


class MembersInCode:
    """*MembersInCode* are the members of read, a class as its language reads the lines that declare it, as an edit of
    the whole class changes them (``edited``): each one taken off, declared again or added is written on lines of its own
    (*MemberLines*), so every body and every comment stays as a person wrote it."""

    def __init__(self, read: CodeClass, lines: list[str]) -> None:
        self._read = read
        self._lines = lines

    def edited(self, edit: Callable[[CodeClass], None]) -> list[str]:
        """The class's lines once edit changed the class."""
        before = [(member, self._declared(member)) for member in self._members]
        edit(self._read)
        members = self._members
        for member, was in before:
            if not any(member is held for held in members):
                self._lines = self._as_read.removed(was.name)
            elif self._declared(member) != was:
                self._lines = self._as_read.redeclared(was.name, self._declared(member, was))
        for member in members:
            if not any(member is held for held, _was in before):
                self._lines = self._as_read.added(member)
        return self._first_put_first()

    def written_over(self, lines: CodeLines, edit: Callable[[CodeClass], None], imports: TypeImports, logged: bool = False) -> bool:
        """Write the class's lines once edit changed the class over lines, those that declare it, with the import of each
        type they then name that the file does not have (*TypeImports* ``told``, which logged is for); whether it was
        written."""
        told, needed = imports.told(list(lines.text), self.edited(edit), logged)
        return lines.rendered_over(lines.text, told) and imports.put_in(needed)

    def unread_for(self, edit: Callable[[CodeClass], None], taken_by: str = "") -> tuple[str, int] | None:
        """The operation edit would write, the one called taken_by or one it adds to the class, when the class declares
        it unread (``declared_unread``); none when edit can write it."""
        edited = self._read.span_read(self._lines, type(self._read.declared_in))
        edit(edited)
        added = [each.name for each in edited.operations if not any(each.name == held.name for held in self._read.operations)]
        return next((found for name in (taken_by, *added) if name and (found := self.declared_unread(name))), None)

    def declared_unread(self, name: str) -> tuple[str, int] | None:
        """The member that declares the operation called name in a way its language's adapter reads no operation in, such
        as TypeScript's `checkOut = (order: Order) => {` or `checkOut<T>(order: Order) {`: as the class calls it, with
        its line, counted from the class's first; none when the class has none, or has it as an operation. A name in
        the other case, such as check_out for checkOut, is the same name."""
        if any(is_one_name(each.name, name) for each in self._read.operations):
            return None
        body = self._lines[(self._read.line or 1):-1]
        level = min((len(line) - len(line.lstrip()) for line in body if line.strip()), default=0)
        for at, line in enumerate(self._lines, start=1):
            head = _MEMBER_HEAD.match(line)
            if head is not None and len(head["indent"]) == level and is_one_name(head["name"], name):
                return head["name"], at
        return None

    @property
    def _members(self) -> list[Any]:
        return [member for member in [*self._read.properties, *self._read.operations] if not self._read.is_constructor(member)]

    @property
    def _as_read(self) -> MemberLines:
        """The class's members among its lines as they are now."""
        return MemberLines(self._read.span_read(self._lines, type(self._read.declared_in)), self._lines)

    def _declared(self, member: Property | Operation, was: MemberDeclaration | None = None) -> MemberDeclaration:
        """What member declares; was names each parameter as the lines still call it."""
        if isinstance(member, Property):
            return MemberDeclaration(member.name, False, member.type_hint or "")
        earlier = [each.name for each in was.parameters] if was is not None and len(was.parameters) == len(member.parameters) else []
        parameters = tuple(
            DeclaredParameter.as_it_is(each, each.type_hint or "", was=earlier[at] if earlier else "") for at, each in enumerate(member.parameters)
        )
        return MemberDeclaration(member.name, True, member.return_type or "", parameters)

    def _first_put_first(self) -> list[str]:
        """The class's lines with the property the edit left first, its identity, written before every other."""
        named = [each.name for each in self._read.properties]
        written = sorted(self._as_read.read.properties, key=lambda each: each.line or 0)
        if len(written) < 2 or written[0].name == named[0] or named[0] not in [each.name for each in written]:
            return self._lines
        block = self._as_read.block(named[0])
        self._lines = self._as_read.taken_out(named[0])
        return self._as_read.put_before(block, written[0].name)
