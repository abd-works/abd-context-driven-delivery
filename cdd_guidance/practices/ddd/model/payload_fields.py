"""The fields the class of a domain event declares in code, and the constructor that gives them, as an edit of the
event's payload leaves them: what a person wrote beside them stays as it was (card 593fe059c14b)."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.base_class_model import Module, OoadClass
from cdd_guidance.practices.clean_engineering.model.member_declaration import MemberDeclaration
from cdd_guidance.practices.clean_engineering.model.member_lines import MemberLines
from cdd_guidance.practices.clean_engineering.model.property import Property
from harness.annotations.name import Name

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.code_class_model import CodeClass
    from cdd_guidance.practices.ddd.model.building_blocks import DomainClass

# A constructor that declares each field by a parameter and does nothing else.
_DECLARES_FIELDS = re.compile(r"(?P<opens>\s*constructor\()(?P<given>\s*(?P<modifiers>(?:(?:public|protected|private|readonly)\s+)+).*)(?P<closes>\)\s*\{\s*\}\s*)", re.DOTALL)


class PayloadFields:
    """*PayloadFields* are the fields of an event's class on lines, those that declare it; written is the class as its
    language writes it, and adapter the language's model, which reads lines."""

    def __init__(self, written: CodeClass, adapter: type, lines: list[str]) -> None:
        self._written = written
        self._adapter = adapter
        self._members = self._read(lines)

    def carrying(self, card: DomainClass) -> list[str]:
        """The class's lines declaring the properties of card and no other field. The constructor that only stores each
        field stores these, and one that declares each declares these; one a person wrote more in keeps what it does,
        but for the fields taken off."""
        constructor = self._members.read.constructor()
        stores_each = constructor is not None and _as_text(self._members.block(constructor.name)) == _as_text(self._storing())
        if stores_each:
            self._members = self._read(self._members.taken_out(constructor.name))
        self._declare({Name(each.name).kebab: each for each in card.properties})
        storing = self._storing() if stores_each else []
        return self._members.put_in(storing, constructor) if storing else self._members.lines

    def _declare(self, carried: dict[str, Property]) -> None:
        """Declare each property of carried, by its name in kebab case, and no other. A field whose name begins with an
        underscore is the class's own, which its card does not show."""
        held = {Name(each.name).kebab: each.name for each in self._members.read.properties if not each.name.startswith("_")}
        for name in [each for each in carried if each not in held]:
            self._members = self._read(self._with(carried[name]))
        for name, field in held.items():
            self._members = self._read(self._redeclared(field, carried.get(name)))

    def _with(self, field: Property) -> list[str]:
        """The class's lines with field, a new one, declared as the class declares the others: by its constructor, such
        as `constructor(readonly orderId: OrderId) {}`, where that does no more, else on a line of its own."""
        constructor = self._members.read.constructor()
        block = "\n".join(self._members.block(constructor.name)) if constructor is not None else ""
        declares = _DECLARES_FIELDS.fullmatch(block)
        if declares is None:
            return self._members.added(field)
        given = f"{declares['given'].rstrip().rstrip(',')}, {' '.join(declares['modifiers'].split())} {field.name}: {field.type_hint or 'unknown'}"
        return "\n".join(self._members.lines).replace(block, f"{declares['opens']}{given}{declares['closes']}", 1).split("\n")

    def _redeclared(self, field: str, carried: Property | None) -> list[str]:
        """The class's lines with the field called field of the type carried gives it, or without it when carried is
        none."""
        if carried is None:
            return self._members.removed(field)
        return self._members.redeclared(field, MemberDeclaration(field, False, carried.type_hint)) if carried.type_hint else self._members.lines

    def _read(self, lines: list[str]) -> MemberLines:
        return MemberLines(self._written.span_read(lines, self._adapter), lines)

    def _storing(self) -> list[str]:
        """The lines of the constructor the language writes for a class of the fields as they are now, which stores
        each; none for no field."""
        model = self._adapter()
        declared = model.load_module(Module("", 1)).load_class(OoadClass(self._written.name, 1))
        declared.properties = [declared.load_property(Property(each.name, at, each.type_hint)) for at, each in enumerate(self._members.read.properties)]
        written = self._read(model.render_class(declared, [], model))
        constructor = written.read.constructor()
        return written.block(constructor.name) if constructor is not None else []


def _as_text(lines: list[str]) -> str:
    """What lines say, however they are laid out."""
    return re.sub(r",(?=\))", "", re.sub(r"\s+", "", "".join(lines)))
