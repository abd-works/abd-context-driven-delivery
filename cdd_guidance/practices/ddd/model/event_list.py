"""The events an aggregate emits or reacts to, as the list under its `emits events:` or `consumes events:` writes them: an
entry for each, in any of markdown's bullets, with the words a person wrote on it or set in under it, and the lines of
the person's own between two entries. An event is read by its name alone, and an edit changes that name, or the entry,
and leaves every other word as it stands (card 2d127e8e9e13)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

EMITS, CONSUMES, INTEGRATIONS = "emits", "consumes", "integrations"
# The line that opens one of an aggregate's own parts, in bold or not: `emits events:`, `**Consumes events:**`.
_OPENING = re.compile(r"[*_]*\s*(?:(?P<events>emits|consumes)\s+events|integrations)\s*[*_]*\s*:", re.IGNORECASE)
_BULLET = re.compile(r"(?P<bullet>\s*(?:[-*+]|\d+[.)])\s+)(?P<said>\S.*)$")
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_MARKS = re.compile(r"[*`]|~~|__")
# A name no sentence writes by chance, of two words or more written as one, such as `OrderPlaced`.
_JOINED_NAME = re.compile(r"[A-Z][a-z0-9]*[A-Z]\w*")
# What ends a name an entry goes on after: `OrderPlaced: daily`, `OrderPlaced (daily)`, `OrderPlaced — daily`.
_NAME_ENDS = re.compile(r"\s*(?:[:|(,;]|//|<!--|<<|«)|\s+(?:->|→|[-–—])\s|\s*—")
_COMMENT, _COMMENT_ENDS = "<!--", "-->"
# How a list an edit or a render begins opens.
_OPENS = {EMITS: "emits events:", CONSUMES: "consumes events:"}


def part_opened(line: str) -> str:
    """The part of an aggregate line opens, its arcs or one of its lists of events; empty for any other line."""
    opening = _OPENING.match(line.strip())
    return (opening["events"] or INTEGRATIONS).lower() if opening is not None else ""


def event_named(said: str) -> str:
    """The event said, what an entry writes after its bullet, names, without the words that follow the name."""
    plain = _MARKS.sub("", _LINK.sub(r"\1", said)).strip()
    joined = _JOINED_NAME.match(plain)
    return joined.group() if joined is not None else _NAME_ENDS.split(plain, maxsplit=1)[0].strip()


@dataclass
class _Part:
    """One entry of the list, with the event it names and the lines set in under it; or, with no name, lines of the
    person's own."""

    lines: list[str]
    name: str = ""

    def renamed(self, name: str) -> None:
        """Have the entry name name, and a link on its name open the card called so, every word after it as it was."""
        bullet, said = _BULLET.match(self.lines[0]).groups()
        opened = re.sub(rf"\(#{re.escape(self.name.lower())}(?=[-)])", f"(#{name.lower()}", said, count=1)
        self.lines[0] = bullet + (opened.replace(self.name, name, 1) if self.name in opened else name)
        self.name = name

    @property
    def bullet(self) -> str:
        return _BULLET.match(self.lines[0])["bullet"]


@dataclass
class EventList:
    """*EventList* is one list of events an aggregate writes: its opening line and its parts, in order. An aggregate read
    from a drawing holds none, so each list it writes begins as this one does."""

    heading: str
    _parts: list[_Part] = field(default_factory=list)

    @classmethod
    def begun(cls, part: str) -> EventList:
        """A new list of part, the events an aggregate emits or those it reacts to."""
        return cls(_OPENS[part])

    ## reading

    def read(self, lines: list[str], index: int) -> int:
        """Read the list whose opening line is at index of lines, the aggregate's own, and answer the line after it: its
        entries, with a blank line, a comment or a line of the person's among them, up to the aggregate's next part or
        its own words."""
        if self._parts:
            # A second list of one kind under an aggregate: its opening line stands among the first one's lines.
            self._parts.append(_Part([lines[index]]))
        at, between = index + 1, []
        while at < len(lines) and not part_opened(lines[at]) and not lines[at].startswith("#"):
            line, indent = lines[at], _indent(lines[at])
            above = self._parts[-1] if self._parts and not between else None
            if above is not None and above.name and line.strip() and indent > _indent(above.lines[0]):
                above.lines.append(line)
            elif self._is_entry(line, between):
                self._parts += [*([_Part(between)] if between else []), _Part([line], event_named(_BULLET.match(line)["said"]))]
                between = []
            elif any(each.strip() for each in between):
                # Words of the aggregate's own, unless an entry follows them.
                between.append(line)
            elif line.strip().startswith(_COMMENT):
                end = next((each for each in range(at, len(lines)) if _COMMENT_ENDS in lines[each]), at)
                self._parts.append(_Part([*between, *lines[at:end + 1]]))
                between, at = [], end
            elif line.strip() and indent > _indent(lines[index]):
                self._parts.append(_Part([*between, line]))
                between = []
            else:
                between.append(line)
            at += 1
        return at - len(between)

    @staticmethod
    def _is_entry(line: str, between: list[str]) -> bool:
        """Whether line lists an event: any bullet that follows the list directly, and, after a blank line or words of
        the person's, only one that names an event as code does, since such words may have a list of their own."""
        entry = _BULLET.match(line)
        if entry is None or not event_named(entry["said"]):
            return False
        return not between or _JOINED_NAME.fullmatch(event_named(entry["said"])) is not None

    @property
    def names(self) -> list[str]:
        """The events it lists, in order."""
        return [each.name for each in self._parts if each.name]

    ## an edit

    def renamed(self, old: str, name: str) -> None:
        """Have each entry of old name name."""
        for each in self._parts:
            if each.name == old:
                each.renamed(name)

    def given(self, name: str, other: EventList) -> None:
        """Give other, another aggregate's list, the entry of name with every word on it, last of its entries."""
        for each in self._parts:
            if each.name == name and name not in other.names:
                other._put(each)

    def _put(self, entry: _Part) -> None:
        self._parts.insert(next((at for at in range(len(self._parts), 0, -1) if self._parts[at - 1].name), 0), entry)

    def lines(self, names: list[str]) -> list[str]:
        """The list as it names exactly names: each entry as the person wrote it but those of no name there, and one,
        under the last, for each name it did not list; nothing once no event and no word is left."""
        held = [each.name for each in self._parts if each.name]
        written = EventList(self.heading, [each for each in self._parts if not each.name or each.name in names])
        bullet = next((each.bullet for each in reversed(self._parts) if each.name), "  - ")
        for name in names:
            if name not in held:
                written._put(_Part([f"{bullet}{name}"], name))
        lines = [line for each in written._parts for line in each.lines]
        while lines and not lines[0].strip():
            lines.pop(0)
        return [self.heading, *lines] if any(line.strip() for line in lines) else []


def _indent(line: str) -> int:
    return len(line.expandtabs(4)) - len(line.expandtabs(4).lstrip())
