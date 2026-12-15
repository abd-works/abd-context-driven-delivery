"""The blocks of code a file repeats from another file, found as jscpd finds them: a run of at least five lines of code,
holding at least fifty tokens, written the same in two files. Blank lines and lines holding only a comment are left
out, and each line is compared with its indentation stripped, so a block moved into a class or out of one is still the
same block. A copy is one more place a fix has to be made, and the copy nobody remembers is the one left broken. The
files are compared for one measure and nothing of them is kept after it: an index kept between measures held about
95 MB of the cdd server for as long as it ran (card e2a4ea8ed09c)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from stat import S_ISREG
from typing import Iterator

# The fewest lines of code and tokens a repeated run must hold to be a copied block, as the gate ran jscpd.
FEWEST_LINES = 5
FEWEST_TOKENS = 50
# A string, a name or number, or one character of punctuation: the tokens a line is counted in.
_TOKEN = re.compile(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|\w+|[^\s\w]')
# What opens a comment line, by the file's extension; any other extension is a brace language.
_COMMENT_OPENERS = {".py": ("#",)}
_BRACE_COMMENT_OPENERS = ("//", "/*", "*", "*/")
# How a file's place in the files' order and a run's place in the file are held as one number: the file's place times
# this, plus the run's; no file holds this many lines.
_PLACES = 1 << 32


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
    """The copied blocks of a set of code files, each named by its path from the source root, for one measure: every
    run of five lines of code is indexed by one hash, with the first two files that write it in the files' order, each
    file read once and its lines dropped; a file asked about is read again, and so is the file holding a copy it names.
    Nothing is kept once the object goes, so a server that measured the whole repository holds none of it after."""

    def __init__(self, files: dict[str, Path]) -> None:
        self._files = files
        self._names = list(files)
        self._order = {name: place for place, name in enumerate(files)}
        # The first file, by its place in the files' order, and its first place in it, that writes each run's hash,
        # held as one number (``_PLACES``), and the second file that writes it, for the few runs another file repeats.
        self._first: dict[int, int] | None = None
        self._second: dict[int, int] = {}

    def of(self, name: str) -> list[CopiedBlock]:
        """The blocks the file named repeats from another file, in the order they come in it, each against the first
        file that holds it in the files' order, at its first place there."""
        lines = code_lines(self._files[name]) if name in self._files else None
        if not lines:
            return []
        self._indexed()
        own = self._order[name]
        copied_at: dict[int, tuple[str, int]] = {}
        for start, hashed in windows(lines):
            elsewhere = self._elsewhere(hashed, own)
            if elsewhere is not None:
                copied_at[start] = (self._names[elsewhere // _PLACES], elsewhere % _PLACES)
        return [block for run in self._runs(sorted(copied_at)) for block in self._block(name, lines, run, copied_at)]

    def _elsewhere(self, hashed: int, own: int) -> int | None:
        """Where the first file other than the one at own writes the run hashed, as one number; none when no other does."""
        first = self._first.get(hashed) if self._first is not None else None
        if first is None:
            return None
        return first if first // _PLACES != own else self._second.get(hashed)

    def _indexed(self) -> None:
        """Index each run's hash by the first two files that write it, made once, each file read and dropped in turn."""
        if self._first is not None:
            return
        self._first = {}
        for place, path in enumerate(self._files.values()):
            for start, hashed in windows(code_lines(path) or []):
                first = self._first.setdefault(hashed, place * _PLACES + start)
                if first // _PLACES != place:
                    self._second.setdefault(hashed, place * _PLACES + start)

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
        copy_lines = code_lines(self._files[copy_file]) or []
        if copy_start >= len(copy_lines):
            return []
        copy_last = min(copy_start + last - first, len(copy_lines) - 1)
        return [CopiedBlock(name, lines[first].number, lines[last].number, copy_file, copy_lines[copy_start].number, copy_lines[copy_last].number)]


def windows(lines: list[CodeLine]) -> Iterator[tuple[int, int]]:
    """Each run of five lines of code from its start, with one hash of the run's text, as runs are compared."""
    for start in range(len(lines) - FEWEST_LINES + 1):
        yield start, hash(tuple(line.text for line in lines[start : start + FEWEST_LINES]))


def code_lines(path: Path) -> list[CodeLine] | None:
    """The file's lines of code: not blank, and not only a comment; none for a path no file is at. A character that is
    not UTF-8 is read as a replacement, since a block is compared as text and the file's own reader reports a file it
    cannot read."""
    try:
        status = path.stat()
    except OSError:
        return None
    if not S_ISREG(status.st_mode):
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    openers = _COMMENT_OPENERS.get(path.suffix, _BRACE_COMMENT_OPENERS)
    stripped = ((number, line.strip()) for number, line in enumerate(text.splitlines(), start=1))
    return [CodeLine(number, line) for number, line in stripped if line and not line.startswith(openers)]
