"""JoinedText. Two texts worked out apart from one beginning, joined line by line, as git merges a file."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import NamedTuple

from harness.graph.edit_in_log import plain_text

_WORD = re.compile(r"[A-Za-z_$][\w$]*")


class AddedTwice(NamedTuple):
    """A place where both sides added lines: the line of the joined text the file's own lines start at, counted from 1,
    the line the tool's start at, and the line after both."""

    starts: int
    tools_start: int
    ends: int


class _Change(NamedTuple):
    """Lines of the beginning, from start up to end, and the lines one side has in their place."""

    start: int
    end: int
    lines: list[str]


@dataclass(frozen=True)
class JoinedText:
    """A file's own text with the tool's changes in it, each side's lines kept, and each place where both added lines:
    whether both may stay there only what the lines are says (*JoinChecked*). It has the plain line endings. The lines
    only the tool has, and those only the file has, are told by their number, counted from 1."""

    text: str
    added_twice: tuple[AddedTwice, ...] = ()
    tools_lines: frozenset[int] = frozenset()
    files_lines: frozenset[int] = frozenset()

    def names_left(self, beginning: str, tools: str) -> dict[str, list[int]]:
        """Each word of beginning that tools no longer has anywhere and the file's own lines still have, as after a name
        is changed in all the others, with the numbers of those lines."""
        gone, lines = set(_WORD.findall(beginning)) - set(_WORD.findall(tools)), self.text.split("\n")
        left: dict[str, list[int]] = {}
        for number in sorted(self.files_lines):
            for word in gone.intersection(_WORD.findall(lines[number - 1])):
                left.setdefault(word, []).append(number)
        return left

    @classmethod
    def of(cls, beginning: str, tools: str, files: str, each_line_alone: bool = False) -> JoinedText | None:
        """The text the file holds now (files) joined with the one a tool left (tools), both worked out from beginning;
        none when both changed the same line, or lines with none between them that both kept, since nobody can say then
        what either would have written beside the other's, unless the file's lines there have the edit in them already, as
        once somebody put it there by hand (``_has_edit``). Line endings and a byte-order mark make no difference. Where
        both added lines at one place, the file's come first. With each_line_alone, where each line says a thing of its
        own, as each member in a class's box on a drawing does, lines changed beside each other are no conflict."""
        base, tool, file = (plain_text(text).split("\n") for text in (beginning, tools, files))
        changes = [(change, _SIDES[side]) for side, other in enumerate((tool, file)) for change in _changes(base, other)]
        changes.sort(key=lambda each: (each[0].start, each[0].end))
        joined, twice, at, only = [], [], 0, {"tool": set(), "file": set()}
        while changes:
            start, end, both = changes[0][0].start, changes[0][0].end, {"tool": [], "file": []}
            while changes and _meets(changes[0][0], start, end, each_line_alone):
                change, side = changes.pop(0)
                end = max(end, change.end)
                both[side].append(change)
            joined += base[at:start]
            lines = {side: _changed(base, start, end, both[side]) for side in _SIDES}
            taken = [side for side in ("file", "tool") if both[side]]
            if len(taken) == 2 and _has_edit(base[start:end], lines["tool"], lines["file"]):
                taken = ["file"]
            elif len(taken) == 2:
                if start != end:
                    return None
                starts = len(joined) + 1
                twice.append(AddedTwice(starts, starts + len(lines["file"]), starts + len(lines["file"]) + len(lines["tool"])))
            for side in taken:
                only[side].update(range(len(joined) + 1, len(joined) + len(lines[side]) + 1))
                joined += lines[side]
            at = end
        return cls("\n".join([*joined, *base[at:]]), tuple(twice), frozenset(only["tool"]), frozenset(only["file"]))


_SIDES = ("tool", "file")


def _meets(change: _Change, start: int, end: int, each_line_alone: bool) -> bool:
    """Whether change is to be joined with those of the lines from start up to end: it changes one of them, adds lines
    where they do or, unless each line stands alone, changes or adds the line beside them."""
    if each_line_alone:
        return change.start < end or change.start == change.end == start == end
    return change.start <= end


def _has_edit(was: list[str], tools: list[str], files: list[str]) -> bool:
    """Whether files, the lines a file has where was stood and a tool left tools, have the tool's edit in them: the same
    lines; where was is empty, each line the tool added; else each word the tool added, as often, and none it took away.
    An edit that changed no word, as one that moved lines, is never told so."""
    if tools == files:
        return True
    if not was:
        return not Counter(filter(str.strip, tools)) - Counter(files)
    before, left, now = (Counter(re.findall(r"\w+", "\n".join(lines))) for lines in (was, tools, files))
    added, taken = left - before, before - left
    return bool(added or taken) and all(now[word] >= left[word] for word in added) and all(now[word] <= left[word] for word in taken)


def _changed(base: list[str], start: int, end: int, changes: list[_Change]) -> list[str]:
    """The lines of base from start up to end with changes made in them."""
    lines, at = [], start
    for change in changes:
        lines += [*base[at:change.start], *change.lines]
        at = change.end
    return [*lines, *base[at:end]]


def _changes(base: list[str], other: list[str]) -> list[_Change]:
    """Each run of lines other has in place of lines of base. What both begin and end with is passed over first, so one
    line changed in a story map of 8,000 lines is found at once."""
    most, head, tail = min(len(base), len(other)), 0, 0
    while head < most and base[head] == other[head]:
        head += 1
    while tail < most - head and base[-1 - tail] == other[-1 - tail]:
        tail += 1
    was, now = base[head:len(base) - tail], other[head:len(other) - tail]
    found = SequenceMatcher(None, was, now).get_opcodes()
    return [_Change(head + start, head + end, now[first:last]) for kind, start, end, first, last in found if kind != "equal"]
