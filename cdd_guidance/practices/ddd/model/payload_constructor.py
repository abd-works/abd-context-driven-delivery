"""The constructor of a domain event's class that a person wrote more in, given a field the event carries from now on:
it takes the field and sets it beside the others, every line the person wrote as it was (card 593fe059c14b)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.member_lines import MemberLines

# What a TypeScript parameter that declares a field starts with: `private readonly orderId: OrderId`.
_DECLARING = r"(?P<modifiers>(?:(?:public|protected|private|readonly)\s+)*)"
_OPENS, _CLOSES = "([{<", ")]}>"
# What a line may still say after a parameter and its comma.
_COMMENT = re.compile(r"\s*(?:(?:#|//).*)?")


@dataclass(frozen=True)
class _Taken:
    """A parameter of the constructor, by the places it starts and ends at in its text, with what declares it a field."""

    name: str
    starts: int
    ends: int
    modifiers: str


class PayloadConstructor:
    """*PayloadConstructor* is the constructor of the class members are the lines of."""

    def __init__(self, members: MemberLines) -> None:
        self._members = members
        self._constructor = members.read.constructor()
        self.text = "\n".join(members.block(self._constructor.name))
        # The bracket that opens its parameters, on the line that names it, under its comments.
        self._opens = re.compile(rf"^[^#/*\n]*\b{re.escape(self._constructor.name)}\s*(?=\()", re.MULTILINE).search(self.text).end()

    def taking(self, name: str, parameter: str) -> str | None:
        """Its text with the field called name taken by parameter and set just as the last of the others it takes and
        sets; none where it sets none that way, or where its language could not read it then."""
        is_taken = any(each.name == name for each in self._constructor.parameters)
        for beside in reversed(self._fields_taken()):
            text = self.text if is_taken else self._given(beside, parameter)
            if not beside.modifiers:
                text = self._setting(text, beside.name, name)
            if self._takes(text, name):
                return text
        return None

    def _fields_taken(self) -> list[_Taken]:
        """Each parameter whose field it sets to it, or declares by it, and that a caller always gives."""
        found = (self._taken(each.name) for each in self._constructor.parameters)
        return [each for each in found if each is not None and (each.modifiers or self._assigned(self.text, each.name))]

    def _taken(self, name: str) -> _Taken | None:
        """The parameter called name; none where its text is not found, or a caller may leave it out, since one that
        must be given cannot follow it."""
        found = re.compile(rf"(?<=[(,\s]){_DECLARING}{re.escape(name)}(?=\s*[:,)])").search(self.text, self._opens)
        if found is None:
            return None
        ends = self._ended(found.end())
        written = self.text[found.start():ends].rstrip()
        return None if "=" in written.replace("=>", "") else _Taken(name, found.start(), found.start() + len(written), found["modifiers"])

    def _ended(self, at: int) -> int:
        """Where the parameter written at at ends: its comma, or the bracket that closes them all."""
        depth = 0
        while at < len(self.text) and (depth or self.text[at] not in ",)"):
            depth += (self.text[at] in _OPENS) - (self.text[at] in _CLOSES and self.text[at - 1] not in "=-")
            at += 1
        return at

    def _given(self, beside: _Taken, parameter: str) -> str:
        """Its text with parameter after beside: on a line of its own where beside has one."""
        before, after = self.text[: beside.ends], self.text[beside.ends:]
        added = f"{beside.modifiers}{parameter}"
        rest, below, following = after.partition("\n")
        indent = self.text[self.text.rfind("\n", 0, beside.starts) + 1: beside.starts]
        is_alone = bool(below) and not indent.strip() and _COMMENT.fullmatch(rest.removeprefix(","))
        if not is_alone:
            return f"{before}, {added}{after}"
        return f"{before},{rest.removeprefix(',')}\n{indent}{added}{',' if rest.startswith(',') else ''}\n{following}"

    def _setting(self, text: str, beside: str, name: str) -> str:
        """text with name set on the line after the one that sets beside."""
        line = self._assigned(text, beside).group()
        said = self._members.read.language.assignment(name)
        indent = line[: len(line) - len(line.lstrip())]
        return text.replace(line, f"{line}\n{indent}{said if ';' in line else said.rstrip(';')}", 1)

    def _assigned(self, text: str, name: str) -> re.Match[str] | None:
        """The line of text, one of its body's own and under no condition, that sets the field called name to the
        parameter of its name and does nothing else."""
        said = re.escape(self._members.read.language.assignment(name).rstrip(";"))
        return re.compile(rf"^{self._body_indent}{said};?{_COMMENT.pattern}$", re.MULTILINE).search(text)

    @property
    def _body_indent(self) -> str:
        """The spaces each statement of its body starts with."""
        at = self._opens + 1
        while at < len(self.text) and self.text[at] != ")":
            at = self._ended(at) + (self.text[self._ended(at): self._ended(at) + 1] == ",")
        statements = [line for line in self.text[at:].split("\n")[1:] if line.strip(" };")]
        return min((line[: len(line) - len(line.lstrip())] for line in statements), key=len, default="")

    def _takes(self, text: str, name: str) -> bool:
        """Whether text, read by its language, takes what it took and name."""
        lines = "\n".join(self._members.lines).replace(self.text, text, 1).split("\n")
        read = self._members.read.span_read(lines, type(self._members.read.declared_in))
        constructor = read.constructor() if read is not None else None
        held = {each.name for each in self._constructor.parameters}
        return constructor is not None and sorted(each.name for each in constructor.parameters) == sorted({*held, name})
