"""RenderStamps, RenderStamp. All the knowledge graph keeps of a render-format file it wrote, such as a drawing beside a
model document: the file's size, its modification time and a hash of what was written, never its text or a model of it
(CDR 0006). A render reads the file from disk only while it writes it, so a person's layout is kept, then lets the text
go; a stamp that no longer matches the file says a person changed it since, and the next write is refused rather than
written over (*FileChangedOutside*)."""

from __future__ import annotations

import hashlib
import os
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from harness.graph.file_lines import long_path
from harness.graph.file_texts import FileChangedOutside
from harness.process.file_swap import FileSwap

# How long after a file's modification time a save may still leave the file that same time, as *FileTexts* judges it:
# a stamp taken sooner than this after the file's time is compared by its hash, since a same-size save in that tick
# leaves the time and size as they were.
_CLOCK_TICK_NS = 100_000_000
# Bytes of the hash of what was written: enough that two different texts of one file never share it by chance.
_HASH_BYTES = 16


@dataclass(frozen=True, slots=True)
class RenderStamp:
    """What is left in memory of one write of a render-format file: enough to tell the graph's own write from a
    person's, about a hundred bytes for each file. Unsure when it was taken within a clock tick of the file's time."""

    size: int
    modified: int
    written_hash: bytes
    unsure: bool = False

    @classmethod
    def from_written(cls, file: Path, written: str, clock: Callable[[], int] = time.time_ns) -> RenderStamp:
        """The file's size and modification time as it stands after the write, and the hash of written."""
        status = os.stat(long_path(file))
        return cls(status.st_size, status.st_mtime_ns, _hash_of(written), 0 <= clock() - status.st_mtime_ns < _CLOCK_TICK_NS)

    def matches(self, file: Path) -> bool:
        """Whether the file still holds what was written: its size and time compared first, its text's hash only when
        either differs or the stamp is unsure, so a file written again with the same text still matches. A file that
        is gone matches no stamp."""
        try:
            status = os.stat(long_path(file))
        except FileNotFoundError:
            return False
        if (status.st_size, status.st_mtime_ns) == (self.size, self.modified) and not self.unsure:
            return True
        return _hash_of(_read(file)) == self.written_hash


class RenderStamps:
    """*RenderStamps* keep, for each render-format file the graph wrote, only its *RenderStamp*. A file with no stamp
    has not been written by the graph, so it is read over as it is; a file whose stamp no longer matches was changed by
    hand, and a write of it is refused until a synch takes it as it is (``taken_as_they_are``)."""

    def __init__(self, written: Callable[[Path], None] = lambda path: None, clock: Callable[[], int] = time.time_ns) -> None:
        # Told each file written, as *FileTexts* tells the graph, which then keeps the file in its manifest as it is.
        self._written = written
        # The time now in nanoseconds, which a stamp is judged against; a spec fixes it.
        self._clock = clock
        self._stamps: dict[Path, RenderStamp] = {}
        self._guard = threading.Lock()

    def read(self, file: Path) -> str:
        """The file's text as it is on disk, empty for a file that is not there, read for one write and kept nowhere;
        refused when the file changed by hand since the graph last wrote it (*FileChangedOutside*)."""
        resolved = Path(file).resolve()
        if self.changed_by_hand(resolved):
            raise FileChangedOutside(resolved, [], _lines_of(resolved))
        return self.as_it_is(resolved)

    def as_it_is(self, file: Path) -> str:
        """The file's text as it is on disk, a hand edit included, empty for a file that is not there: what the cells
        drawn before an edit are found on, which writes nothing."""
        resolved = Path(file).resolve()
        return _read(resolved) if long_path(resolved).is_file() else ""

    def write(self, file: Path, written: str) -> RenderStamp:
        """Write written as the whole file and keep its stamp, the text let go; refused when the file changed by hand
        since the graph last wrote it (*FileChangedOutside*), so a person's edit is never written over. The file is
        staged beside and swapped in (*FileSwap*), as *FileTexts* writes, then told to written."""
        resolved = Path(file).resolve()
        if self.changed_by_hand(resolved):
            raise FileChangedOutside(resolved, [], _lines_of(resolved))
        FileSwap(long_path(resolved)).write_text(written, newline="")
        stamp = self.stamp(resolved, written)
        self._written(resolved)
        return stamp

    def stamp(self, file: Path, written: str) -> RenderStamp:
        """Keep the stamp of written, just written as the file."""
        resolved = Path(file).resolve()
        stamp = RenderStamp.from_written(resolved, written, self._clock)
        with self._guard:
            self._stamps[resolved] = stamp
        return stamp

    def changed_by_hand(self, file: Path) -> bool:
        """Whether the file no longer holds what the graph last wrote in it; a file with no stamp has not been written
        by the graph, so it holds no hand edit."""
        resolved = Path(file).resolve()
        with self._guard:
            stamp = self._stamps.get(resolved)
        return stamp is not None and not stamp.matches(resolved)

    def taken_as_they_are(self) -> list[Path]:
        """Take each file changed by hand since the graph wrote it as it is now, stamped from its text, so the next write
        draws over the hand edit, keeping a person's layout, rather than refusing it; answer those files. A synch calls
        it once the person has brought what they changed into the current format, as a write refused tells them to."""
        with self._guard:
            stamped = list(self._stamps.items())
        taken = [file for file, stamp in stamped if not stamp.matches(file)]
        for file in taken:
            if long_path(file).is_file():
                self.stamp(file, _read(file))
            else:
                with self._guard:
                    self._stamps.pop(file, None)
        return taken


def _hash_of(text: str) -> bytes:
    return hashlib.blake2b(text.encode("utf-8"), digest_size=_HASH_BYTES).digest()


def _read(file: Path) -> str:
    with open(long_path(file), encoding="utf-8", newline="") as opened:
        return opened.read()


def _lines_of(file: Path) -> list[str]:
    return _read(file).splitlines(keepends=True) if long_path(file).is_file() else []
