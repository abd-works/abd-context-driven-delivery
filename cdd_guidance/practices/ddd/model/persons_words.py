"""The words a person wrote in a document that describes the domain, beside what its model says: a note on a property, a
card's description, a comment on the event a list names, a cell of the event map's Notes. An edit keeps each, or names
in its answer the line it took one out with (card 2d127e8e9e13)."""

from __future__ import annotations

import re
from collections import Counter
from difflib import SequenceMatcher

from cdd_guidance.practices.clean_engineering.model.markdown.class_card import INVARIANTS_LIST
from cdd_guidance.practices.ddd.model.event_list import INTEGRATIONS, event_named, part_opened

# Where the words on a member's line begin after its type: `+ at: Date // local time`, `+ at: Date - local time`.
_AFTER_TYPE = re.compile(r"\s+(?://|<!--|[-–—]\s|\((?![^)]*\)\s*=>)).*$")
_MEMBER = re.compile(r"[+#~-]\s*(?:\{\w+\}\s*)?(?:<<[^>]*>>\s*)?[\w$]+\??\s*(?:[:(].*)?$")
_NOTE, _CALLS = "//", ("->", "→")
_FENCE = re.compile(r"(?:```|~~~)")
# A line of marks alone, such as a rule across the page or the one under a table's header.
_MARKS_ALONE = re.compile(r"[\s|:*_=-]*$")
_LISTED = re.compile(r"(?:[-*+]|\d+[.)])\s+(?=\S)")
_LINK = re.compile(r"\[[^\]]*\]\([^)]*\)")
_BAR = re.compile(r"(?<!\\)\|")
# The columns of an event map's table that the model says; any other, such as Notes, is the person's.
_OF_MODEL = {"event", "emitted by", "operation", "consumed by"}
_ENTRY_OF_MAP = re.compile(r"(?:emitted|consumed) by\b|;")
_NAMES = re.compile(r"[\w$.]*\Z")


def type_apart(hint: str) -> tuple[str, str]:
    """The type a member's line gives it, and the words a person wrote after it, with what parts the two."""
    words = _AFTER_TYPE.search(hint or "")
    return ((hint or "")[:words.start()], words.group()) if words is not None else (hint or "", "")


def retyped(hint: str, to: str) -> str:
    """hint, a member's type as its line writes it, with to for its type and the person's words after it as they
    were, unless to brings words of its own."""
    held, words = type_apart(hint)
    return hint if held == to else to if type_apart(to)[1] else f"{to}{words}"


class PersonsWords:
    """*PersonsWords* are those of a document's lines that say something its model does not, each by the line it is on."""

    def __init__(self, lines: list[str]) -> None:
        self._lines = lines
        self._said = self._read()

    def _read(self) -> list[str]:
        """What each line says in the person's words; empty for one that says none."""
        said, section, columns, is_fenced = [], "", [], False
        for line in (each.strip() for each in self._lines):
            if _FENCE.match(line) or is_fenced:
                is_fenced ^= _FENCE.match(line) is not None
                said.append("" if _FENCE.fullmatch(line) else line)
                continue
            section = self._section_from(line, section)
            if not line.startswith("|"):
                columns = []
            elif not columns:
                columns = [cell.strip(" *`").lower() for cell in _BAR.split(line)[1:]]
                said.append("" if "event" in columns else line)
                continue
            if columns and "event" not in columns:
                said.append(line)
                continue
            said.append("" if _MARKS_ALONE.match(line) or line.startswith("#") else self._words_of(line, section, columns))
        return said

    @staticmethod
    def _section_from(line: str, section: str) -> str:
        """What the lines from line on are part of, after section: a card, its invariants, a list of events, the event
        map, or anything else the document says."""
        if line.startswith("#"):
            return "card" if line.startswith("####") else "map" if line.strip("# ").lower().startswith("event map") else ""
        if line.lower().startswith(INVARIANTS_LIST.lower()):
            return "invariants"
        return part_opened(line) or section

    def _words_of(self, line: str, section: str, columns: list[str]) -> str:
        if columns:
            cells = [each.strip() for each in _BAR.split(line)[1:]]
            found = (self._beside_names(cell) if column in _OF_MODEL else cell.strip("-– —") for column, cell in zip(columns, cells))
            return " | ".join(each for each in found if each)
        if line.startswith(_NOTE):
            return line[len(_NOTE):].strip()
        if line.startswith(INVARIANTS_LIST) or part_opened(line) or section == INTEGRATIONS and not line.startswith("<!--"):
            return ""
        if section == "card" and (line.startswith(_CALLS) or _MEMBER.match(line)):
            return type_apart(line)[1].strip()
        listed = _LISTED.match(line)
        if section == "map" and listed is not None and "emitted by" in line:
            return " ".join(filter(None, (self._beside_names(part) for entry in line[listed.end():].partition(":")[::2] for part in _ENTRY_OF_MAP.split(entry))))
        if section in ("emits", "consumes") and listed is not None:
            return _LINK.sub(lambda link: link.group()[1:].partition("]")[0], line[listed.end():]).replace(event_named(line[listed.end():]), "", 1).strip(" *`:_")
        return line

    @staticmethod
    def _beside_names(said: str) -> str:
        """What said, the aggregates and services a line names, writes beside their names."""
        parts = (_LINK.sub("", part).strip(" *`~—–-") for part in said.split(","))
        return ", ".join(part for part in parts if not _NAMES.match(part))

    def gone_from(self, after: list[str]) -> list[int]:
        """The index of each line whose words after, the document's lines once edited, says nowhere."""
        left = Counter(filter(None, PersonsWords(after)._said))
        opcodes = SequenceMatcher(None, self._lines, after, autojunk=False).get_opcodes()
        changed = [at for tag, start, end, _first, _last in opcodes if tag != "equal" for at in range(start, end)]
        left -= Counter(said for at, said in enumerate(self._said) if said and at not in set(changed))
        gone = []
        for at in changed:
            if not self._said[at]:
                continue
            if left[self._said[at]]:
                left[self._said[at]] -= 1
            else:
                gone.append(at)
        return gone

    def told_gone(self, file: str, after: list[str]) -> list[str]:
        """Each such line as an answer names it: `.context/domain-model.md line 57: // never the number`."""
        return [f"{file} line {at + 1}: {self._lines[at].strip()}" for at in self.gone_from(after)]
