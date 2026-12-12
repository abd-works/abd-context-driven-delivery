"""The blocks of code a file repeats from another file, found as jscpd finds them: a run of at least five lines of code,
holding at least fifty tokens, written the same in two files. Blank lines and lines holding only a comment are left
out, and each line is compared with its indentation stripped, so a block moved into a class or out of one is still the
same block. A copy is one more place a fix has to be made, and the copy nobody remembers is the one left broken."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from stat import S_ISREG

# The fewest lines of code and tokens a repeated run must hold to be a copied block, as the gate ran jscpd.
FEWEST_LINES = 5
FEWEST_TOKENS = 50
# A string, a name or number, or one character of punctuation: the tokens a line is counted in.
_TOKEN = re.compile(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|\w+|[^\s\w]')
# What opens a comment line, by the file's extension; any other extension is a brace language.
_COMMENT_OPENERS = {".py": ("#",)}
_BRACE_COMMENT_OPENERS = ("//", "/*", "*", "*/")


@dataclass(frozen=True)
class CodeLine:
    """One line of code of a file: its number in the file, its text without indentation, and its tokens."""

    number: int
    text: str

    @property
    def tokens(self) -> int:
        """How many tokens the line holds, counted only for a line of a run another file repeats: counting every line
        of every file took 0.3 s of the first refresh after a start (card 2f5349326f11)."""
        return len(_TOKEN.findall(self.text))


@dataclass(frozen=True)
class CopiedBlock:
    """A run of lines one file writes as another file does: where it is, and where its copy is."""

    file: str
    first: int
    last: int
    copy_file: str
    copy_first: int
    copy_last: int

    @property
    def said(self) -> str:
        """Where the block is and where its copy is, as a violation names them."""
        return f"{self.file} lines {self.first}-{self.last}, also in {self.copy_file} lines {self.copy_first}-{self.copy_last}"


class CopiedBlocks:
    """The copied blocks of a set of code files, each named by its path from the source root. Every run of five lines
    is indexed (``WrittenWindows``), so the blocks of any one file are found against all the others."""

    def __init__(self, files: dict[str, Path]) -> None:
        self._index = WRITTEN_WINDOWS.over(files)
        self._lines = self._index.lines
        self._order = {name: place for place, name in enumerate(files)}

    def of(self, name: str) -> list[CopiedBlock]:
        """The blocks the file named repeats from another file, in the order they come in it, each against the first
        file that holds it in the files' order, at its first place there."""
        lines = self._lines.get(name, [])
        copied_at: dict[int, tuple[str, int]] = {}
        for start in range(len(lines) - FEWEST_LINES + 1):
            elsewhere = [found for found in self._index.written[window(lines, start)] if found[0] != name]
            if elsewhere:
                copied_at[start] = min(elsewhere, key=lambda found: (self._order[found[0]], found[1]))
        return [block for run in self._runs(sorted(copied_at)) for block in self._block(name, lines, run, copied_at)]

    def _runs(self, starts: list[int]) -> list[list[int]]:
        """The starts of windows that overlap or touch, gathered into runs."""
        runs: list[list[int]] = []
        for start in starts:
            if runs and start <= runs[-1][-1] + FEWEST_LINES:
                runs[-1].append(start)
            else:
                runs.append([start])
        return runs

    def _block(self, name: str, lines: list[CodeLine], run: list[int], copied_at: dict[int, tuple[str, int]]) -> list[CopiedBlock]:
        """The run as a copied block, when it holds enough tokens; nothing when it does not."""
        first, last = run[0], run[-1] + FEWEST_LINES - 1
        if sum(line.tokens for line in lines[first : last + 1]) < FEWEST_TOKENS:
            return []
        copy_file, copy_start = copied_at[first]
        copy_lines = self._lines[copy_file]
        copy_last = min(copy_start + last - first, len(copy_lines) - 1)
        return [CopiedBlock(name, lines[first].number, lines[last].number, copy_file, copy_lines[copy_start].number, copy_lines[copy_last].number)]



def window(lines: list[CodeLine], start: int) -> tuple[str, ...]:
    """The text of the five lines of code from start, as a run of them is compared."""
    return tuple(line.text for line in lines[start : start + FEWEST_LINES])


class WrittenWindows:
    """Every run of five lines of code the files measured last hold, by its text, with each file and place it is
    written at; a measure after one file changed takes out that file's runs and indexes its new ones alone, where every
    refresh indexed each production file of this repository again (card 2f5349326f11)."""

    def __init__(self) -> None:
        self.lines: dict[str, list[CodeLine]] = {}
        self.written: dict[tuple[str, ...], list[tuple[str, int]]] = {}

    def over(self, files: dict[str, Path]) -> WrittenWindows:
        """This index, holding the runs of files and no others: a file gone or changed since the last measure has its
        runs taken out, and a file new or changed has its runs indexed. One of files the disk no longer holds has none."""
        for name in [name for name in self.lines if name not in files]:
            self._take_out(name)
        for name, path in files.items():
            lines = KEPT_LINES.of(path)
            if self.lines.get(name) is lines:
                continue
            self._take_out(name)
            if lines is None:
                continue
            self.lines[name] = lines
            for start in range(len(lines) - FEWEST_LINES + 1):
                self.written.setdefault(window(lines, start), []).append((name, start))
        return self

    def _take_out(self, name: str) -> None:
        lines = self.lines.pop(name, None)
        if lines is None:
            return
        for start in range(len(lines) - FEWEST_LINES + 1):
            key = window(lines, start)
            places = [place for place in self.written.get(key, []) if place[0] != name]
            if places:
                self.written[key] = places
            else:
                self.written.pop(key, None)

    def forget(self) -> None:
        """Forget every file's runs, so each is indexed again when next measured."""
        self.lines.clear()
        self.written.clear()


class KeptLines:
    """Each code file's lines of code, kept by the file's path with its modification time and size, so a measure after
    one file changed reads and splits that file alone: every refresh read each production file of this repository again
    to compare them (card 2f5349326f11)."""

    def __init__(self) -> None:
        self._kept: dict[Path, tuple[tuple[int, int], list[CodeLine]]] = {}

    def of(self, path: Path) -> list[CodeLine] | None:
        """The file's lines of code: not blank, and not only a comment; none for a path no file is at. A character that is not UTF-8 is read as a
        replacement, since a block is compared as text and the file's own reader reports a file it cannot read."""
        try:
            status = path.stat()
        except OSError:
            return None
        if not S_ISREG(status.st_mode):
            return None
        stamp = (status.st_mtime_ns, status.st_size)
        kept = self._kept.get(path)
        if kept is not None and kept[0] == stamp:
            return kept[1]
        text = path.read_text(encoding="utf-8", errors="replace")
        openers = _COMMENT_OPENERS.get(path.suffix, _BRACE_COMMENT_OPENERS)
        stripped = ((number, line.strip()) for number, line in enumerate(text.splitlines(), start=1))
        lines = [CodeLine(number, line) for number, line in stripped if line and not line.startswith(openers)]
        self._kept[path] = (stamp, lines)
        return lines

    def forget(self) -> None:
        """Forget every file's lines, so each is read again when next measured."""
        self._kept.clear()


KEPT_LINES = KeptLines()
WRITTEN_WINDOWS = WrittenWindows()
