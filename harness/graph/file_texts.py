"""FileTexts. The text of each file the knowledge graph's nodes are written in, kept once, so a node edits its own lines
without reading or rendering its whole file."""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple

from harness.graph.file_lines import long_path
from harness.process.file_swap import FileSwap

# The line ending a file that ends no line yet is written with.
_NEW_LINE = "\n"
# How long after a file's modification time a save may still leave the file that same time: the file system dates a save
# by a clock that moves on in ticks, about 16 ms on Windows and a few ms on Linux, so a save within the tick of the last
# one leaves the same time. A stamp taken sooner after the file's time than this is not trusted alone (*FileTexts*).
# The window assumes a file system whose time steps by 100 ms or less; one that steps by 1 to 2 s (FAT, some network
# mounts) can still answer a same-size edit made within its step as unchanged.
_CLOCK_TICK_NS = 100_000_000


class _KeptStamp(NamedTuple):
    """A file's modification time and size as kept, and whether it was taken within a clock tick of that time, so
    another save may share it. One value, so the two never disagree."""

    modified_ns: int
    size: int
    unsure: bool


class FileChangedOutside(Exception):
    """A write refused because the file changed by hand since its text was kept, or since the graph read it, so the
    lines given were edited from text the file no longer holds, and writing them would undo the hand edit. It carries
    the text kept, empty when only the graph's read was, and the file's text now."""

    def __init__(self, path: Path, kept: list[str], now: list[str]) -> None:
        self.path = path
        self.kept = kept
        self.now = now
        super().__init__(f"{path} changed by hand since it was read; the hand edit is kept and the file was not written")


class FileTexts:
    """*FileTexts* keeps the text of each file a node of the graph is written in, read the first time it is asked for,
    with the file's modification time and size when it was read or last written. A file whose time or size changed is
    compared by its text, so one written again with the same text has not changed. A file changed since is read again
    only once the graph has read it again (as_read); until then it is a hand edit, refused when asked for, and a write
    refuses a file that changed since its text was kept (*FileChangedOutside*), so a hand edit is never written over
    in silence.

    A stamp taken within a clock tick of the file's modification time is unsure (``_CLOCK_TICK_NS``): a save made in
    that tick that keeps the file's size, such as a cell moved from 240 to 900, leaves the time and size as they were
    kept, so the file is compared by its text until a stamp is taken once the tick is past. A drawing's move made so was
    missed in about half the runs, and the drawing drawn after it put the cell back (card 2dcfb41d162f); git calls such
    an entry of its index racily clean and checks it the same way."""

    def __init__(self, as_read: Callable[[Path], bool] = lambda path: True, written: Callable[[Path], None] = lambda path: None, clock: Callable[[], int] = time.time_ns) -> None:
        # The time now in nanoseconds, which a stamp is judged against; a spec fixes it.
        self._clock = clock
        # Each file's lines with their line endings, and its modification time and size, by its resolved path.
        self._lines: dict[Path, list[str]] = {}
        self._stamps: dict[Path, _KeptStamp | None] = {}
        # Whether the graph's read of a file still holds it as it is.
        self._as_read = as_read
        # Told each file written, which the graph then holds as it is.
        self._written = written
        # The writes held (``held``) while they are; none while they are not.
        self._held: HeldWrites | None = None

    def of(self, path: Path) -> list[str]:
        """The file's lines, each with its line ending, as they were kept, or as the file now holds them once the graph
        has read it again; a file that is not there holds none. Refused when the file changed by hand and the graph has
        not read it since."""
        resolved = Path(path).resolve()
        if self._held is not None and resolved in self._held.before:
            self._drawn_now(self._held, resolved)
            return list(self._lines[resolved])
        stamp = _stamp(resolved)
        if resolved in self._lines and self._is_kept_stamp(resolved, stamp):
            return list(self._lines[resolved])
        lines = _read(resolved) if stamp is not None else []
        if stamp is not None and lines == self._lines.get(resolved):
            self._kept_stamp(resolved, stamp)
            return list(lines)
        if stamp is not None and not self._as_read(resolved):
            raise FileChangedOutside(resolved, list(self._lines.get(resolved, [])), lines)
        self._lines[resolved] = lines
        self._kept_stamp(resolved, stamp)
        return list(lines)

    def kept(self, path: Path) -> list[str]:
        """The file's lines as ``of`` gives them, but as they stood before a drawing that waits (``write_drawn``), which
        it does not ask for: enough to tell what kind of document the file holds."""
        held, resolved = self._held, Path(path).resolve()
        return list(self._lines[resolved]) if held is not None and resolved in held.drawn else self.of(path)

    def new_line(self, path: Path) -> str:
        """The line ending the file's first line ends with, which a line written into it ends with too."""
        for line in self.of(path):
            ending = line[len(line.rstrip("\r\n")):]
            if ending:
                return ending
        return _NEW_LINE

    @contextmanager
    def held(self, wrote: Callable[[Path], None] = lambda path: None) -> Iterator[HeldWrites]:
        """Hold every write made while the block runs, each told to wrote: each file's lines are kept as written and
        read back from here, and each file is written once, as it last reads, when the block ends, even when it ends by
        a failure, so the writes made before the failure are kept. A file changed by hand since its text was kept is
        not written, and keeps the text it had before the block: the writes held answer it as refused, beside the files
        written, and every other file is still written."""
        held = self._held = HeldWrites(wrote)
        try:
            yield held
        finally:
            self._held = None
            # A file still to be drawn is written last, so a drawing that fails leaves every other file written.
            for path, before in sorted(held.before.items(), key=lambda each: each[0] in held.drawn):
                self._held_written(held, path, before)

    def write_held(self) -> None:
        """Write now each file whose writes are held, as it reads, so a read of the files from disk, such as the
        graph's reading them again, reads what was written; writes made after are held again. Nothing while writes are
        not held, nor on another thread than the one holding them: a check's refresh on another thread wrote half a
        batch's edits on ux.json and cleared them from the batch as it went on writing (card b9cd2b3b9702), so the
        batch is left to write its own when it ends."""
        held = self._held
        if held is None or held.thread != threading.get_ident():
            return
        for path, before in list(held.before.items()):
            self._held_written(held, path, before)
        held.before.clear()

    def write(self, path: Path, lines: list[str]) -> None:
        """Write lines, each with its line ending, as the whole file, and keep them as its text; refused when the file
        changed since its text was kept. While writes are held, the file is written once they are (``held``)."""
        resolved, held = Path(path).resolve(), self._held
        if held is None:
            self._written_once(resolved, lines)
            return
        self._held_from(held, resolved)
        held.drawn.pop(resolved, None)
        self._lines[resolved] = list(lines)
        held.wrote(resolved)

    def write_drawn(self, path: Path, drawn: Callable[[], list[str]]) -> None:
        """Write the whole file as drawn gives its lines from what the graph holds, refused as ``write`` is. While writes
        are held, drawn is asked once, when the file's text is next asked for or the held writes are written, however many
        edits had the file drawn again meanwhile: a batch of fifty edits of a UX map kept as the graph's slice drew the
        whole slice fifty times, 17.6 s, where it is drawn once (card 11111d3f4095)."""
        resolved, held = Path(path).resolve(), self._held
        if held is None:
            self._written_once(resolved, drawn())
            return
        if resolved not in held.before:
            # The text it has before the drawing is read, so it is told (``kept``) while the drawing waits.
            self.of(path)
        self._held_from(held, resolved)
        held.drawn[resolved] = drawn
        held.wrote(resolved)

    def _held_from(self, held: HeldWrites, resolved: Path) -> None:
        """Keep in held the text the file at resolved had before its first held write, refused when it changed since."""
        if resolved not in held.before:
            self._refused_if_changed(resolved)
            held.before[resolved] = list(self._lines.get(resolved, []))

    def _drawn_now(self, held: HeldWrites, resolved: Path) -> None:
        """Have the drawing of the file at resolved that waits in held, when one does, give the file's lines."""
        drawn = held.drawn.pop(resolved, None)
        if drawn is not None:
            self._lines[resolved] = drawn()

    def _held_written(self, held: HeldWrites, path: Path, before: list[str]) -> None:
        """Write the file at path as its held writes left it, or, when it changed by hand since, keep the text it had
        before them and answer it refused."""
        self._drawn_now(held, path)
        lines, self._lines[path] = self._lines[path], before
        try:
            self._written_once(path, lines)
        except FileChangedOutside as refused:
            held.refused.append(refused)
            return
        except OSError as failed:
            # The file keeps the text it had before the writes held, and the files after it are still written: one file
            # the system would not write never leaves an edit written in some files and lost in the rest.
            held.failed[path] = failed
            return
        if path not in held.written:
            held.written.append(path)

    def _written_once(self, resolved: Path, lines: list[str]) -> None:
        """Write lines as the whole file at resolved, and keep them as its text, refused when it changed since. The
        file is staged beside and swapped in (*FileSwap*), so a process that maps it as it reads it, as ``git diff``
        does, never refuses the write and leaves an edit half written across its files."""
        self._refused_if_changed(resolved)
        FileSwap(long_path(resolved)).write_text("".join(lines), newline="")
        self._lines[resolved] = list(lines)
        self._kept_stamp(resolved, _stamp(resolved))
        self._written(resolved)

    def changed_since_kept(self, path: Path) -> bool:
        """Whether the file at path no longer holds the text kept for it, as the graph read or last wrote it: another
        hand changed it, or it is gone. A file whose time or size changed is compared by its text, so one written again
        with the text kept has not changed. A file no text is kept of has not changed since."""
        resolved = Path(path).resolve()
        if resolved not in self._stamps:
            return False
        stamp = _stamp(resolved)
        if self._is_kept_stamp(resolved, stamp):
            return False
        if stamp is None or _read(resolved) != self._lines[resolved]:
            return True
        # Written again with the text kept, as a format writing the same text does: not a hand edit.
        self._kept_stamp(resolved, stamp)
        return False

    def _is_kept_stamp(self, resolved: Path, stamp: tuple[int, int] | None) -> bool:
        """Whether stamp, the file's time and size now, is the one kept for it, and that one was taken once the clock
        tick of the file's time was past, so no save since could have left it the same."""
        kept = self._stamps[resolved]
        if kept is None or stamp is None:
            return kept is None and stamp is None
        return (kept.modified_ns, kept.size) == stamp and not kept.unsure

    def _kept_stamp(self, resolved: Path, stamp: tuple[int, int] | None) -> None:
        """Keep stamp as the file's time and size, unsure when the file's time is within a clock tick before now. A file
        dated after now is trusted: an ordinary save is dated by the clock, so one made since carries another time. A
        same-size save that sets the file's time back to that same future value goes unseen."""
        if stamp is None:
            self._stamps[resolved] = None
            return
        self._stamps[resolved] = _KeptStamp(stamp[0], stamp[1], 0 <= self._clock() - stamp[0] < _CLOCK_TICK_NS)

    def _refused_if_changed(self, resolved: Path) -> None:
        """Refuse a write of the file at resolved that changed since its text was kept, or since the graph read it
        (*FileChangedOutside*)."""
        if self.changed_since_kept(resolved):
            raise FileChangedOutside(resolved, list(self._lines[resolved]), _read(resolved) if _stamp(resolved) is not None else [])
        if resolved not in self._stamps and _stamp(resolved) is not None and not self._as_read(resolved):
            raise FileChangedOutside(resolved, [], _read(resolved))


class HeldWrites:
    """The writes *FileTexts* holds while a block runs: the text of each file written before its first write, in the
    order first written; the files written once the block ends, those refused, changed by hand since, and those the
    system would not write, each with its failure."""

    def __init__(self, wrote: Callable[[Path], None] = lambda path: None) -> None:
        self.before: dict[Path, list[str]] = {}
        self.drawn: dict[Path, Callable[[], list[str]]] = {}
        """What gives the lines of each file whose last write is a drawing not asked for yet (``FileTexts.write_drawn``)."""
        self.written: list[Path] = []
        self.refused: list[FileChangedOutside] = []
        self.failed: dict[Path, OSError] = {}
        self.wrote = wrote
        """Told each file written while the writes are held, each time it is written."""
        self.thread = threading.get_ident()
        """The thread holding the writes, the only one that writes them before the block ends."""


def _stamp(path: Path) -> tuple[int, int] | None:
    """The file's modification time and size; none for a file that is not there."""
    try:
        status = os.stat(long_path(path))
    except FileNotFoundError:
        return None
    return status.st_mtime_ns, status.st_size


def _read(path: Path) -> list[str]:
    with open(long_path(path), encoding="utf-8", newline="") as file:
        return file.read().splitlines(keepends=True)
