"""The fields the class of a domain event declares in code, and the constructor that gives them, as an edit of the
event's payload leaves them: what a person wrote beside them stays as it was (card 593fe059c14b)."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.base_class_model import Module, OoadClass
from cdd_guidance.practices.clean_engineering.model.member_declaration import MemberDeclaration
from cdd_guidance.practices.clean_engineering.model.member_lines import MemberLines
from cdd_guidance.practices.clean_engineering.model.property import Property
from cdd_guidance.practices.ddd.model.payload_constructor import PayloadConstructor
from cdd_guidance.practices.source_code import split_top_level
from harness.annotations.name import Name

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.code_class_model import CodeClass
    from cdd_guidance.practices.ddd.model.building_blocks import DomainClass

class PayloadFields:
    """*PayloadFields* are the fields of an event's class on lines, those that declare it; written is the class as its
    language writes it, and adapter the language's model, which reads lines."""

    def __init__(self, written: CodeClass, adapter: type, lines: list[str]) -> None:
        self._written = written
        self._adapter = adapter
        self._members = self._read(lines)
        # The fields the constructor a person wrote more in neither takes nor sets, and those taken off the class.
        self._set_nowhere: list[str] = []
        self._taken_off: list[str] = []

    def carrying(self, card: DomainClass) -> list[str]:
        """The class's lines declaring the properties of card and no other field. The constructor that only stores each
        field stores these, and one that declares each declares these; one a person wrote more in keeps what it does,
        but takes and sets these beside each other (*PayloadConstructor*), where that can be done (``left_alone_in``)."""
        constructor = self._members.read.constructor()
        stores_each = constructor is not None and _as_text(self._members.block(constructor.name)) == _as_text(self._storing(self._members.read.properties))
        if stores_each:
            self._members = self._read(self._members.taken_out(constructor.name))
        self._declare({Name(each.name).kebab: each for each in card.properties})
        storing = self._storing(self._members.read.properties) if stores_each else []
        return self._members.put_in(storing, constructor) if storing else self._members.lines

    def left_alone_in(self, lines: list[str]) -> list[int]:
        """The place, among lines, the class's lines once written, of each a person is to look at: the constructor when
        it sets a field it carries from now on nowhere, and each line that still names one taken off."""
        constructor = self._members.read.constructor()
        unset = rf"^[^#/*]*\b{re.escape(constructor.name)}\s*\(" if self._set_nowhere else None
        patterns = [*([unset] if unset else []), *(rf"(?<![\w$]){re.escape(each)}(?![\w$])" for each in self._taken_off)]
        return [at for at, line in enumerate(lines) if any(re.search(pattern, line) for pattern in patterns)]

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
        as `constructor(readonly orderId: OrderId) {}`, else on a line of its own, which its constructor sets."""
        constructor = self._members.read.constructor()
        declared = self._members.added(field)
        if constructor is None or self._members.assigns(field.name):
            return declared
        name = self._members.read.language.identifier(field.name)
        written = PayloadConstructor(self._members)
        taking = written.taking(name, self._parameter(field))
        if taking is None:
            self._set_nowhere.append(field.name)
            return declared
        taken, taken_and_declared = ("\n".join(lines).replace(written.text, taking, 1).split("\n") for lines in (self._members.lines, declared))
        # Its constructor's parameter declares it, where the constructor declares the others so.
        return taken if self._read(taken).holds(name) else taken_and_declared

    def _parameter(self, field: Property) -> str:
        """The parameter the language writes for field in the constructor of a class."""
        constructor = "\n".join(self._storing([field]))
        return split_top_level(constructor[constructor.index("(") + 1:constructor.rindex(")")])[-1]

    def _redeclared(self, field: str, carried: Property | None) -> list[str]:
        """The class's lines with the field called field of the type carried gives it, or without it when carried is
        none."""
        if carried is None:
            self._taken_off.append(field)
            return self._members.removed(field)
        if carried.type_hint in ("", self._members.member(field).type_hint):
            return self._members.lines
        return self._members.redeclared(field, MemberDeclaration(field, False, carried.type_hint))

    def _read(self, lines: list[str]) -> MemberLines:
        return MemberLines(self._written.span_read(lines, self._adapter), lines)

    def _storing(self, fields: list[Property]) -> list[str]:
        """The lines of the constructor the language writes for a class of fields, which stores each; none for no
        field."""
        model = self._adapter()
        declared = model.load_module(Module("", 1)).load_class(OoadClass(self._written.name, 1))
        declared.properties = [declared.load_property(Property(each.name, at, each.type_hint)) for at, each in enumerate(fields)]
        written = self._read(model.render_class(declared, [], model))
        constructor = written.read.constructor()
        return written.block(constructor.name) if constructor is not None else []


def _as_text(lines: list[str]) -> str:
    """What lines say, however they are laid out."""
    return re.sub(r",(?=\))", "", re.sub(r"\s+", "", "".join(lines)))
