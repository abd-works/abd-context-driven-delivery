"""MemberPlace. Where a member of a class goes in the code that declares the class, once the class's card groups the
member under a concept: after the last member of the same kind that its group holds and the code declares."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.class_parts import is_private_member, members_called
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.clean_engineering.model.property import Property

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
    from cdd_guidance.practices.clean_engineering.model.member_lines import MemberLines


class MemberPlace:
    """Where a member of a class goes in its code once the class's card groups it under a concept
    (`ooad-class.group_member`): after the last member of the same kind in its concept group that the code already
    declares, so each language keeps its order, fields together, the constructor first, public operations before private
    ones. None when the code declares no other member of the group of its kind, and the code is then left as it is
    (member_place.py)."""

    def __init__(self, card: OoadClass, code: MemberLines) -> None:
        self.card = card
        self.code = code

    def after(self, name: str) -> Operation | Property | None:
        """The member of the code the member called name goes after: of the members its card groups it with, the one of
        its kind the code declares last on lines of its own; none when the card groups it with none, or the code declares
        none of them of its kind, or declares no member called name on lines of its own, as a field its constructor's
        parameter declares has none to move."""
        grouped, declared = members_called(self.card, name), members_called(self.code.read, name)
        concept = grouped[0].concept if grouped else None
        if concept is None or not declared or not self._has_own_lines(declared[0]):
            return None
        moved, kind = declared[0], self._kind(declared[0])
        held = [written for each in concept.members if each is not grouped[0]
                for written in members_called(self.code.read, each.name)[:1]
                if written is not moved and self._kind(written) == kind and self._has_own_lines(written)]
        return max(held, key=lambda each: each.line or 0) if held else None

    def _has_own_lines(self, member: Operation | Property) -> bool:
        """Whether the code declares member on lines of its own, not in its constructor's parameters."""
        constructor = self.code.read.constructor() if isinstance(member, Property) else None
        return constructor is None or not constructor.line <= (member.line or 0) <= (constructor.end_line or 0)

    def _kind(self, member: Operation | Property) -> str:
        """The kind of member that keeps its own place in code: a field, the constructor, a public or a private operation."""
        if isinstance(member, Property):
            return "field"
        if self.code.read.is_constructor(member):
            return "constructor"
        return "private" if is_private_member(member) else "public"
