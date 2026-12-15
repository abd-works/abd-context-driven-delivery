"""MemberDeclaration. What a caller writes to declare a class's member again: the member line a class card writes, with
what only code says of a member, its kind and its defaults, so one text edits the member in every format."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional

from cdd_guidance.practices.clean_engineering.model.markdown.class_card import NoMemberWritten, kind_apart, member_declared
from cdd_guidance.practices.clean_engineering.model.property import Property
from cdd_guidance.practices.clean_engineering.model.type_refs import default_apart
from cdd_guidance.practices.source_code import quotes_filled, split_top_level

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.operation import Operation, Parameter

_ACCESS = re.compile(r"^\s*(?:([+\-#~])|(private)\b)\s*")


@dataclass(frozen=True)
class DeclaredParameter:
    """One parameter of a declaration: its name, its type, whether a caller may leave it out (`name?: Type`), and its
    default, none when the declaration says none."""

    name: str
    type_hint: str = ""
    optional: bool = False
    default: Optional[str] = None
    # The name the parameter has until the declaration is written, when that gives it another.
    was: str = ""

    @classmethod
    def read(cls, written: str) -> "DeclaredParameter":
        signature, default = default_apart(written)
        name, _, hint = signature.partition(":")
        return cls(name.strip().rstrip("?"), hint.strip(), name.strip().endswith("?"), default)

    @classmethod
    def as_it_is(cls, parameter: "Parameter", type_hint: str = "", was: str = "") -> "DeclaredParameter":
        """parameter, one an operation has, as it stands, of type_hint when one is given: TypeScript marks one a caller
        may leave out after its name (`at?`)."""
        return cls(parameter.name.rstrip("?"), type_hint, parameter.name.endswith("?"), was=was.rstrip("?"))

    @property
    def held_as(self) -> str:
        return self.was or self.name


@dataclass(frozen=True)
class MemberDeclaration:
    """A property or an operation as a caller declares it again. What it leaves out stays as the member has it: its
    access when it writes no `+` or `-`, its kind when it names none in braces, its type, a parameter's type and default,
    and its doc comment; only a parameter it leaves out is taken off. A default written with nothing after its `=`
    is taken off."""

    name: str
    is_operation: bool
    type_hint: str = ""
    parameters: tuple[DeclaredParameter, ...] = ()
    # `+`, `-`, or nothing when the declaration marks no access.
    access: str = ""
    # One of ``MEMBER_KINDS``, or nothing when the declaration names none.
    kind: str = ""
    default: Optional[str] = None
    description: Optional[str] = None
    # The declaration as a class card's member line, without its access and its kind.
    line: str = field(default="", compare=False)

    @classmethod
    def read(cls, written: str, description: str = "") -> "MemberDeclaration":
        """The declaration written; refused when it writes no member (*NoMemberWritten*)."""
        kind, marked = kind_apart(written)
        found = _ACCESS.match(marked)
        line = marked[found.end():] if found else marked
        member = member_declared(f"+ {line}")
        private = found is not None and found.group(1) != "+"
        said = {"access": ("-" if private else "+") if found else "", "kind": kind, "description": description or None, "line": line}
        if isinstance(member, Property):
            signature, default = default_apart(line)
            return cls(member.name, False, signature.partition(":")[2].strip(), default=default, **said)
        listed = split_top_level(line[line.index("(") + 1:cls._parameters_end(line)])
        return cls(member.name, True, member.return_type, tuple(DeclaredParameter.read(each) for each in listed), **said)

    @staticmethod
    def _parameters_end(line: str) -> int:
        """The place of the bracket that closes line's parameters."""
        depth, code = 0, quotes_filled(line)
        for at in range(code.index("("), len(code)):
            depth += {"(": 1, ")": -1}.get(code[at], 0)
            if not depth:
                return at
        raise NoMemberWritten(line)

    def member(self) -> "Property | Operation":
        """The member the declaration writes on a class card."""
        return member_declared(f"+ {self.line}")
