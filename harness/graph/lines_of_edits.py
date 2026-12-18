"""TextLines, LinesOfEdit, LinesOfEdits. The lines each edit of the last day changed in each file, so that a save of an old
copy from an editor, which takes out every edit made since the copy was opened, is told with each of them (card
8821c7a75dd6)."""

from __future__ import annotations

import json
import re
import time
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from functools import cached_property

from harness.graph.edit_in_log import packed, plain_text, unpacked

# How long an edit's lines are kept: an editor left open overnight still has the copy of the day before.
_KEPT_SECONDS = 24 * 60 * 60
_WORD = re.compile(r"\w+")


class TextLines:
    """The lines of one text that are not blank, and each run of lines that follow each other, the start and the end of
    the text counted as empty lines."""

    def __init__(self, text: str) -> None:
        self._in_order = [line for line in map(str.rstrip, plain_text(text).split("\n")) if line]
        self.lines = frozenset(self._in_order)
        self._runs: dict[int, frozenset[tuple[str, ...]]] = {}

    def _runs_of(self, length: int) -> frozenset[tuple[str, ...]]:
        """Each run of length lines."""
        runs = self._runs.get(length)
        if runs is None:
            bounded = ["", *self._in_order, ""]
            runs = self._runs[length] = frozenset(zip(*(bounded[at:] for at in range(length))))
        return runs

    def has_any(self, runs: Iterable[tuple[str, ...]]) -> bool:
        return any(run in self._runs_of(len(run)) for run in runs)

    def runs_not_in(self, other: TextLines) -> frozenset[tuple[str, ...]]:
        """The runs of two lines other does not have, or of as few more as it takes for other to lack one: a method added
        after another parts no two lines when both end in the same one, as each does in TypeScript, and only the line
        above those says where it was put. None when the two texts have the same lines in the same order."""
        if self._in_order == other._in_order:
            return frozenset()
        length = 2
        while not (runs := self._runs_of(length) - other._runs_of(length)) and length < len(self._in_order) + 2:
            length += 1
        return runs

    @cached_property
    def words(self) -> frozenset[str]:
        return frozenset(word for line in self.lines for word in _WORD.findall(line))


@dataclass
class LinesOfEdit:
    """What one edit changed in one file: the lines the file had only after it (new) and only before it (gone), and the
    same of lines that follow each other (``TextLines.runs_not_in``), by which lines put in, taken out or moved are told too; whether it took the
    file itself away. It names the changes it was made for in words (said), the branch checked out, and the later edit
    that wrote over the last of its lines (over), empty while the file still has one."""

    edit: str
    file: str
    said: str
    branch: str
    at: float
    new: frozenset[str] = frozenset()
    gone: frozenset[str] = frozenset()
    new_runs: frozenset[tuple[str, ...]] = frozenset()
    gone_runs: frozenset[tuple[str, ...]] = frozenset()
    took_file: bool = False
    over: str = ""
    # The words only the edit brought, kept of one that put lines in and took none out.
    words: frozenset[str] = frozenset()

    @classmethod
    def between(cls, edit: str, file: str, said: str, branch: str, before: TextLines, after: TextLines | None) -> LinesOfEdit:
        if after is None:
            return cls(edit, file, said, branch, time.time(), took_file=True)
        return cls(edit, file, said, branch, time.time(), after.lines - before.lines, before.lines - after.lines, after.runs_not_in(before), before.runs_not_in(after),
                   words=after.words - before.words if before.lines <= after.lines else frozenset())

    @property
    def is_empty(self) -> bool:
        return not (self.took_file or self.new_runs or self.gone_runs)

    @property
    def is_kept(self) -> bool:
        return time.time() - self.at < _KEPT_SECONDS

    def is_in(self, text: TextLines) -> bool:
        """Whether text has any of what the edit brought."""
        return not self.took_file and (not self.new.isdisjoint(text.lines) or text.has_any(self.new_runs))

    def is_undone_in(self, text: TextLines) -> bool:
        """Whether text has none of what the edit brought and is as it was before it again: lines follow each other
        that the edit parted, or a line it took away is back. Of lines it put at the start or the end of the file, where
        somebody else's may stand in text, none of the words they brought are left."""
        if self.is_in(text):
            return False
        if self.took_file or not self.gone.isdisjoint(text.lines) or text.has_any(self.gone_runs):
            return True
        return bool(self.words) and self.words.isdisjoint(text.words) and any("" in run and not text.lines.isdisjoint(run) for run in self.gone_runs)

    ## as the log keeps it

    @property
    def record(self) -> dict:
        lines = json.dumps([sorted(self.new), sorted(self.gone), sorted(self.new_runs), sorted(self.gone_runs), sorted(self.words)], ensure_ascii=False)
        return {"said": self.said, "branch": self.branch, "at": self.at, "lines": packed(lines), **({"took_file": True} if self.took_file else {}), **({"written_over_by": self.over} if self.over else {})}

    @classmethod
    def from_record(cls, edit: str, file: str, record: dict) -> LinesOfEdit:
        new, gone, new_runs, gone_runs, *words = json.loads(unpacked(record["lines"]))
        return cls(edit, file, str(record["said"]), str(record["branch"]), float(record["at"]), frozenset(new), frozenset(gone),
                   frozenset(map(tuple, new_runs)), frozenset(map(tuple, gone_runs)), bool(record.get("took_file")), str(record.get("written_over_by", "")),
                   frozenset(words[0] if words else ()))


class LinesOfEdits:
    """The lines of each edit a change log keeps for a day (*LinesOfEdit*), by file, the first made first. Each change of
    them answers the line of the log that says it, which ``take`` makes again as the log is read."""

    def __init__(self) -> None:
        self._by_file: dict[str, list[LinesOfEdit]] = {}

    def wrote(self, edit: str, file: str, said: str, branch: str, before: str | None, after: str | None, moves: bool = False) -> str | None:
        """Keep what edit, made for the changes said names, changed in file, from before to after; an edit it undid there
        leaves with it, as once a class is renamed back. One that before was without already was taken out by somebody's
        save, not by this edit, so it stays to be told (``taken_out``). None when it changed no line and undid no edit, as one that makes
        an empty file taken away before does. A file it made is nobody's old
        copy, and one that names no change, as one that takes another back, is kept none of. An edit that moves nodes
        out of file (moves), as ``ooad-class.move_to`` does, lets go each earlier one whose lines it took out there too:
        those lines are in the file it moved them to, so a save of file without what is left of them loses nothing of
        it (issue 289)."""
        held = [each for each in self._by_file.get(file, ()) if each.is_kept]
        was, now = TextLines(before or ""), TextLines(after) if after is not None else None
        made = LinesOfEdit.between(edit, file, said, branch, was, now)
        undone = [each.edit for each in held if now is not None and each.is_undone_in(now) and not (before is not None and each.is_undone_in(was))]
        if moves and now is not None:
            undone += [each.edit for each in held if each.edit not in undone and not each.new.isdisjoint(was.lines - now.lines)]
        if made.is_empty and not undone:
            return None
        over = [each.edit for each in held if now is not None and each.edit not in undone and not each.over and each.is_in(was) and not each.is_in(now)]
        line = {"lines_of": edit, "file": file, "undone": undone, "over": over, **(made.record if said and before is not None and not made.is_empty else {})}
        self.take(line)
        return json.dumps(line, ensure_ascii=False)

    def taken_out(self, file: str, now: str, branch: str) -> list[LinesOfEdit]:
        """Each edit made on branch that now, what somebody saved as file, took out: one that is undone in it, and each
        later one that is not in it either, since a copy older than the one is older than the other too, but one a later
        edit still there wrote over. The first made first."""
        held = [each for each in self._by_file.get(file, ()) if each.is_kept and each.branch == branch]
        if not held:
            return []
        text = TextLines(now)
        undone = {each.edit for each in held if each.is_undone_in(text)}
        first = next((at for at, each in enumerate(held) if each.edit in undone), len(held))
        out = set(undone)
        for each in reversed(held[first:]):
            if not each.is_in(text) and (not each.over or each.over in out):
                out.add(each.edit)
        return [each for each in held if each.edit in out]

    def let_go(self, file: str, edits: list[LinesOfEdit]) -> str:
        """Keep edits, told as taken out of file, no longer."""
        line = {"lines_of": "", "file": file, "undone": [each.edit for each in edits], "over": []}
        self.take(line)
        return json.dumps(line)

    def take(self, line: dict) -> None:
        """Take what a line of the log says."""
        edit, file = str(line["lines_of"]), str(line["file"])
        held = [each for each in self._by_file.get(file, ()) if each.edit not in line["undone"]]
        for each in held:
            if each.edit in line["over"]:
                each.over = edit
        if "lines" in line:
            held.append(LinesOfEdit.from_record(edit, file, line))
        self._by_file[file] = held

    @property
    def files(self) -> list[str]:
        """Each file an edit's lines are kept of."""
        return [file for file, held in list(self._by_file.items()) if held]

    @property
    def lines(self) -> Iterator[str]:
        """Each line of the log a trim keeps of the edits."""
        for file, held in self._by_file.items():
            yield from (json.dumps({"lines_of": each.edit, "file": file, "undone": [], "over": [], **each.record}, ensure_ascii=False) for each in held if each.is_kept)
