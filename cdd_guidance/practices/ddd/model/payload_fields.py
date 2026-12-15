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
    from cdd_guidance.practices.clean_engineering.model import Operation
    from cdd_guidance.practices.clean_engineering.model.code_class_model import CodeClass
    from cdd_guidance.practices.ddd.model.building_blocks import DomainClass

# A line that gives the field it declares a value, `at: int = 0`, not one that only declares it.
_GIVEN_A_VALUE = re.compile(r"^[^#/=]*[^=!<>](?<!=)=(?![=>])")
# What marks a field of the class itself, not of each event.
_OF_THE_CLASS = re.compile(r"\bClassVar\b")


class PayloadFields:
    """*PayloadFields* are the fields of an event's class on lines, those that declare it; written is the class as its
    language writes it, and adapter the language's model, which reads lines. carried names the properties the event
    carried until now, as its card wrote them, by their names in kebab case; none when it has no card, so it carried
    each field that is not the class's own."""

    def __init__(self, written: CodeClass, adapter: type, lines: list[str], carried: list[str] | None = None) -> None:
        self._written = written
        self._adapter = adapter
        self._members = self._read(lines)
        self._carried = [Name(each.name).kebab for each in self._members.read.properties if not self._is_own(each)] if carried is None else carried
        self._given_before = self._given
        # The fields the constructor a person wrote more in neither takes nor sets, those taken off the class, and those
        # no card ever named.
        self._set_nowhere: list[str] = []
        self._taken_off: list[str] = []
        self._on_no_card: list[str] = []
        # Those it answers by an operation of its own, such as a getter of a private field, whose type is another now.
        self._answered_otherwise: list[str] = []

    @property
    def _given(self) -> list[str]:
        """What code that makes the event gives it, in order: what its constructor takes, else a Python class's fields,
        as a data class takes them."""
        constructor = self._members.read.constructor()
        if constructor is not None:
            return [each.name for each in constructor.parameters]
        return [each.name for each in self._members.read.properties if not self._is_own(each)] if self._is_python else []

    @property
    def is_given_other(self) -> bool:
        """Whether code that makes the event must give it something else than before."""
        return self._given != self._given_before

    @property
    def _is_python(self) -> bool:
        return self._members.read.language.suffixes[0] == ".py"

    def _is_own(self, field: Property) -> bool:
        """Whether field is the class's own and no part of what the event carries: a private one, a constant, or one
        the class holds once for every event."""
        line = self._members.lines[(field.line or 1) - 1]
        declares = re.search(rf"(?<![\w$]){re.escape(field.name)}[?!]?\s*(?::|=)", line) is not None and "constructor" not in line
        return field.name.startswith(("_", "#")) or field.is_private or field.is_static or (declares and bool(_OF_THE_CLASS.search(line) or (not self._is_python and _GIVEN_A_VALUE.search(line))))

    def carrying(self, card: DomainClass) -> list[str]:
        """The class's lines declaring the properties of card, and no more the others it carried until now; a field that
        is the class's own stays. The constructor that only stores each field stores these, and one that declares each
        declares these; one a person wrote more in keeps what it does, but takes and sets these beside each other
        (*PayloadConstructor*), where that can be done (``left_alone_in``)."""
        constructor = self._members.read.constructor()
        stores_each = constructor is not None and not self._set_by_constructor and _as_text(self._members.block(constructor.name)) == _as_text(self._storing(self._members.read.properties))
        if stores_each:
            self._members = self._read(self._members.taken_out(constructor.name))
        self._declare({Name(each.name).kebab: each for each in card.properties})
        storing = self._storing(self._members.read.properties) if stores_each else []
        return self._members.put_in(storing, constructor) if storing else self._members.lines

    def left_alone_in(self, lines: list[str]) -> list[int]:
        """The place, among lines, the class's lines once written, of each a person is to look at: the constructor when
        it sets a field it carries from now on nowhere, each line that still names one taken off, and the one that
        declares a field no card named, which stays."""
        constructor = self._members.read.constructor()
        patterns = [rf"(?<![\w$]){re.escape(each)}(?![\w$])" for each in self._taken_off]
        if self._set_nowhere:
            patterns.append(rf"^[^#/*]*\b{re.escape(constructor.name)}\s*\(")
        patterns.extend(rf"^[^#/*]*\b{re.escape(each)}\s*\(\s*(?:self)?\s*\)" for each in self._answered_otherwise)
        named = (at for at, line in enumerate(lines) if any(re.search(pattern, line) for pattern in patterns))
        return sorted({*named, *(at for each in self._on_no_card for at in _declared_on(lines, each))})

    def _declare(self, carried: dict[str, Property]) -> None:
        """Declare each property of carried, by its name in kebab case, and take off each other the event carried until
        now. One an operation of the class answers, such as a getter of a private field, is a person's to change."""
        held, answering = self._held_openly, self._answering
        known = {*carried, *self._carried}
        self._answered_otherwise = [each.name for name, each in answering.items() if name in carried and not _is_one_type(each.return_type, carried[name].type_hint)]
        self._taken_off.extend(each.name for name, each in answering.items() if name in known and name not in carried)
        carried = {name: each for name, each in carried.items() if name not in answering}
        self._on_no_card = [field.name for name, field in held.items() if name not in known and not self._is_own(field)]
        for name in [each for each in carried if each not in held]:
            self._members = self._read(self._with(carried[name]))
        for name in [each for each in held if each in known]:
            self._members = self._read(self._redeclared(held[name].name, carried.get(name)))

    @property
    def _held_openly(self) -> dict[str, Property]:
        """The class's fields whose names mark them for others to read, by the name of each in kebab case: those it
        declares, and those its constructor alone sets."""
        fields = [*self._members.read.properties, *self._set_by_constructor]
        return {Name(each.name).kebab: each for each in fields if not each.name.startswith(("_", "#")) and Name(each.name).kebab not in self._answering}

    @property
    def _set_by_constructor(self) -> list[Property]:
        """The fields the class's constructor sets that it declares on no line, as Python and JavaScript let it."""
        return self._members.read.source_facts.constructor_fields()

    @property
    def _answering(self) -> dict[str, Operation]:
        """The getters of the class, each by its name in kebab case."""
        return {Name(each.name).kebab: each for each in self._members.read.operations if each.is_property and not each.name.startswith(("_", "#"))}

    def _with(self, field: Property) -> list[str]:
        """The class's lines with field, a new one, declared as the class declares the others: by its constructor, such
        as `constructor(readonly orderId: OrderId) {}`, else on a line of its own, which its constructor sets."""
        constructor = self._members.read.constructor()
        declared = self._members.added(field)
        name = self._members.read.language.identifier(field.name)
        if constructor is None:
            return self._before_those_given(declared, name)
        if self._members.assigns(field.name):
            return declared
        written = PayloadConstructor(self._members)
        taking = written.taking(name, self._parameter(field))
        if taking is None:
            self._set_nowhere.append(field.name)
            return declared
        taken, taken_and_declared = ("\n".join(lines).replace(written.text, taking, 1).split("\n") for lines in (self._members.lines, declared))
        # Its constructor's parameter declares it, or its constructor alone sets it, where the others are so.
        is_set_alone = bool(self._set_by_constructor) and all(self._is_own(each) for each in self._members.read.properties)
        return taken if is_set_alone or self._read(taken).holds(name) else taken_and_declared

    def _before_those_given(self, lines: list[str], name: str) -> list[str]:
        """lines, the class's with the field called name added, with it before the first a Python class gives a value,
        since a data class loads with no field that must be given after one that need not be."""
        given = [each for each in self._members.read.properties if not self._is_own(each) and _GIVEN_A_VALUE.search(self._members.lines[(each.line or 1) - 1])]
        if not self._is_python or not given:
            return lines
        return self._read(lines).moved_before(name, min(given, key=lambda each: each.line or 0).name)

    def _parameter(self, field: Property) -> str:
        """The parameter the language writes for field in the constructor of a class."""
        constructor = "\n".join(self._storing([field]))
        return split_top_level(constructor[constructor.index("(") + 1:constructor.rindex(")")])[-1]

    def _redeclared(self, field: str, carried: Property | None) -> list[str]:
        """The class's lines with the field called field of the type carried gives it, or without it when carried is
        none."""
        members = self._members if self._members.holds(field) else self._with_field_set(field)
        if carried is None:
            self._taken_off.append(field)
            # One set to what its constructor takes by no parameter of its name is a person's to take out.
            is_taken = members is self._members or any(each.name == field for each in self._members.read.constructor().parameters)
            return members.removed(field) if is_taken else members.lines
        if carried.type_hint in ("", members.member(field).type_hint):
            return members.lines
        return members.redeclared(field, MemberDeclaration(field, False, carried.type_hint))

    def _with_field_set(self, field: str) -> MemberLines:
        """The class's lines with the field its constructor alone sets, called field, read among its fields, at the line
        that sets it."""
        members = self._read(self._members.lines)
        members.read.properties = [*members.read.properties, next(each for each in self._set_by_constructor if each.name == field)]
        return members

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


def _is_one_type(written: str | None, other: str | None) -> bool:
    """Whether two types say the same; one left unsaid says whatever the other does."""
    return not written or not other or _as_text([written]) == _as_text([other])


def _as_text(lines: list[str]) -> str:
    """What lines say, however they are laid out."""
    return re.sub(r",(?=\))", "", re.sub(r"\s+", "", "".join(lines)))


def _declared_on(lines: list[str], field: str) -> list[int]:
    """The place, among lines, of the first that declares field; none when its constructor alone sets it."""
    declaring = re.compile(rf"(?<![\w$.]){re.escape(field)}[?!]?\s*:")
    return [at for at, line in enumerate(lines) if declaring.search(line)][:1]
