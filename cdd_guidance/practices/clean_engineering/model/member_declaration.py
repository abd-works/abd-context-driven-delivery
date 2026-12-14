"""MemberDeclaration. What a caller writes to declare a class's member again: the member line a class card writes, with
what only code says of a member, its kind and its defaults, so one text edits the member in every format."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional

from cdd_guidance.practices.clean_engineering.model.markdown.class_card import NoMemberWritten, member_declared
from cdd_guidance.practices.clean_engineering.model.property import Property
from cdd_guidance.practices.source_code import split_top_level

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.operation import Operation

# The kinds of member a declaration names in braces before the member's name, such as `+ {static} create(): Cart`:
# answered by the class, handed the class, shown as a property, setting one, or none of them.
KINDS = ("static", "classmethod", "property", "setter", "instance")
_KIND = re.compile(rf"\{{({'|'.join(KINDS)})\}}\s*")
_ACCESS = re.compile(r"^\s*(?:([+\-#~])|(private)\b)\s*")


def default_apart(written: str) -> tuple[str, Optional[str]]:
    """written, a member's or a parameter's `name: type = default`, as what stands before the default, and the default:
    none when it writes no `=`, and empty when it writes one with nothing after it."""
    depth = 0
    for at, character in enumerate(written):
        if character in "([{":
            depth += 1
        elif character in ")]}":
            depth -= 1
        elif character == "=" and not depth and written[at + 1:at + 2] not in (">", "="):
            return written[:at].strip(), written[at + 1:].strip()
    return written.strip(), None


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
    # One of ``KINDS``, or nothing when the declaration names none.
    kind: str = ""
    default: Optional[str] = None
    description: Optional[str] = None
    # The declaration as a class card's member line, without its access and its kind.
    line: str = field(default="", compare=False)

    @classmethod
    def read(cls, written: str, description: str = "") -> "MemberDeclaration":
        """The declaration written; refused when it writes no member (*NoMemberWritten*)."""
        kinds = _KIND.findall(written)
        marked = _KIND.sub("", written).strip()
        found = _ACCESS.match(marked)
        line = marked[found.end():] if found else marked
        member = member_declared(f"+ {line}")
        private = found is not None and found.group(1) != "+"
        said = {"access": ("-" if private else "+") if found else "", "kind": kinds[0] if kinds else "", "description": description or None, "line": line}
        if isinstance(member, Property):
            signature, default = default_apart(line)
            return cls(member.name, False, signature.partition(":")[2].strip(), default=default, **said)
        listed = split_top_level(line[line.index("(") + 1:cls._parameters_end(line)])
        return cls(member.name, True, member.return_type, tuple(DeclaredParameter.read(each) for each in listed), **said)

    @staticmethod
    def _parameters_end(line: str) -> int:
        """The place of the bracket that closes line's parameters."""
        depth = 0
        for at in range(line.index("("), len(line)):
            depth += {"(": 1, ")": -1}.get(line[at], 0)
            if not depth:
                return at
        raise NoMemberWritten(line)

    def member(self) -> "Property | Operation":
        """The member the declaration writes on a class card."""
        return member_declared(f"+ {self.line}")
