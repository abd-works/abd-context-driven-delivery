"""An edit of several members of a building block written in the code that declares it, each on the member's own lines."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable

from cdd_guidance.practices.clean_engineering.model import Operation, Property
from cdd_guidance.practices.clean_engineering.model.member_declaration import DeclaredParameter, MemberDeclaration
from cdd_guidance.practices.clean_engineering.model.member_lines import MemberLines

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.code_class_model import CodeClass
    from cdd_guidance.practices.clean_engineering.model.code_lines import CodeLines
    from cdd_guidance.practices.clean_engineering.model.type_imports import TypeImports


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
