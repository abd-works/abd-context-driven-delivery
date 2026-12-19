"""FileTexts. The text of each file the knowledge graph's nodes are written in, kept once, so a node edits its own lines
without reading or rendering its whole file."""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Callable, Collection, Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple, TypeVar

from harness.graph.edit_in_log import LOSSLESS, same_text, with_endings_of
from harness.graph.file_lines import SearchedTexts, bytes_at, bytes_on_disk, long_path
from harness.process.file_swap import FileSwap, take_away
from harness.process.texts_waiting import text_waiting
from harness.process.whole_path import whole_path

# What a question asked of a file's text answers (``FileTexts.told_of``).
Told = TypeVar("Told")
# The line ending a file that ends no line yet is written with.
_NEW_LINE = "\n"
# How long after a file's modification time a save may still leave the file that same time: the file system dates a save
# by a clock that moves on in ticks, about 16 ms on Windows and a few ms on Linux, so a save within the tick of the last
# one leaves the same time. A stamp taken sooner after the file's time than this is not trusted alone (*FileTexts*).
# The window assumes a file system whose time steps by 100 ms or less; one that steps by 1 to 2 s (FAT, some network
# mounts) can still answer a same-size edit made within its step as unchanged.
_CLOCK_TICK_NS = 100_000_000


class _KeptStamp(NamedTuple):
    """A file's modification time and size as kept, and whether it is unsure that the file still holds the
    text kept beside it (``FileTexts._kept_stamp``). One value, so the two never disagree."""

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


class WritesWaiting:
    """What keeps a write the system refuses until it can be made (*FilesWaiting*); this one keeps none, so the write
    fails."""

    def is_waiting(self, path: Path) -> bool:
        """Whether a text waits already to be written to the file at path."""
        return False

    def wrote(self, path: Path) -> None:
        """Keep that the file at path holds the text it waited for."""

    def edited_as_read(self, path: Path, kept: str | None) -> bool:
        """Whether the file at path, changed outside since the graph read it, is read from here on as the graph read it
        until the edit running now is over, so the edit is made on that text and joined with the file's own after; kept
        is the text last kept of the file."""
        return False

    def may_write(self, path: Path) -> bool:
        """Whether nobody else's words are on disk at path, where a file waits."""
        return True

    def held_for_edit(self, path: Path) -> bool:
        """Whether the write just told (``about_to_write``) of the file at path is made as the edit running now is over,
        with those of its other code files (``FileTexts.write_for_edit``)."""
        return False

    def is_unwritten(self, path: Path) -> bool:
        """Whether the file at path, which the edit running now changes, holds on disk what it did before that edit."""
        return False

    def unwritten_put_back(self, path: Path) -> None:
        """Let go of the file at path (``is_unwritten``) when the write just told puts back what it held before the edit."""

    def refused(self, path: Path, why: str) -> bool:
        """Keep that the write just told (``about_to_write``) of the file at path waits, and why; whether it does."""
        return False


class FilesNoted:
    """What each file an edit writes held before its first write of it, and what the edit last wrote there, by its
    resolved path: None for a file that is not there; and the topmost folder made for a file the edit makes. Kept apart
    from the writes held (*HeldWrites*), which are let go of as they are written, so a batch's edit that fails after its
    files were written knows what they held."""

    def __init__(self, is_edit: bool = True) -> None:
        # Whether an edit that puts its files back when it fails notes them, not one that only reads what it wrote.
        self.is_edit = is_edit
        self.before: dict[Path, str | None] = {}
        self.wrote: dict[Path, str | None] = {}
        self.folders_made: dict[Path, Path] = {}
        # The folders a read makes nodes of that the edit changes, those of an edit inside it too.
        self.folders: list[Path] = []
        self.thread = threading.get_ident()

    @property
    def made_or_taken_away(self) -> list[Path]:
        """Each file the edit made or took away, a file it moved being one of each."""
        return [path for path, before in self.before.items() if (before is None) != (self.wrote.get(path, before) is None)]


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

    def __init__(self, as_read: Callable[[Path], bool] = lambda path: True, written: Callable[[Path], None] = lambda path: None, clock: Callable[[], int] = time.time_ns,
                 about_to_write: Callable[[Path, str | None, str | None, Path | None], None] = lambda path, before, after, folder_made: None,
                 waiting: WritesWaiting | None = None) -> None:
        # What keeps a write the system refuses.
        self._waiting = waiting or WritesWaiting()
        # The time now in nanoseconds, which a stamp is judged against; a spec fixes it.
        self._clock = clock
        # Each file's lines with their line endings, and its modification time and size, by its resolved path.
        self._lines: dict[Path, list[str]] = {}
        self._stamps: dict[Path, _KeptStamp | None] = {}
        # What each question asked of a file's text answered (``told_of``), with the lines it was asked of.
        self._told: dict[tuple[Path, Callable[[str], object]], tuple[list[str], object]] = {}
        # Whether the graph's read of a file still holds it as it is.
        self._as_read = as_read
        # Told each file written, which the graph then holds as it is.
        self._written = written
        # Told each file about to be changed on disk, with its text before and after, None for one that is not there, and
        # the topmost folder that will be made for it: the change log keeps them before the file changes.
        self._about_to_write = about_to_write
        # The writes held (``held``) while they are; none while they are not.
        self._held: HeldWrites | None = None
        # The thread putting a file back now (``put_back``), whose writes are made at once; none while none does.
        self._putting_back: int | None = None
        # The files each edit running now writes, an edit inside another's after it (``noted``).
        self._noted: list[FilesNoted] = []

    def of(self, path: Path) -> list[str]:
        """The file's lines, each with its line ending, as they were kept, or as the file now holds them once the graph
        has read it again; a file that is not there holds none. Refused when the file changed by hand and the graph has
        not read it since."""
        resolved = whole_path(path)
        if self._held is not None and resolved in self._held.before:
            self._drawn_now(self._held, resolved)
            return list(self._lines[resolved])
        stamp = _stamp(resolved)
        if resolved in self._lines and self._is_kept_stamp(resolved, stamp):
            return list(self._lines[resolved])
        lines = _read(resolved) if stamp is not None else []
        if stamp is not None and lines == self._lines.get(resolved):
            self._kept_stamp(resolved, stamp, is_disks=text_waiting(resolved) is None)
            return list(lines)
        if stamp is not None and not self._as_read(resolved):
            if self._waiting.edited_as_read(resolved, self.kept_text(resolved)):
                return self.of(path)
            raise FileChangedOutside(resolved, list(self._lines.get(resolved, [])), lines)
        self._lines[resolved] = lines
        self._kept_stamp(resolved, stamp, is_disks=text_waiting(resolved) is None)
        return list(lines)

    def kept(self, path: Path) -> list[str]:
        """The file's lines as ``of`` gives them, but as they stood before a drawing that waits (``write_drawn``), which
        it does not ask for: enough to tell what kind of document the file holds."""
        return list(self._kept_now(path))

    def told_of(self, path: Path, telling: Callable[[str], Told]) -> Told:
        """What telling answers of the file's text as ``kept`` gives it, asked again only once that text is another: a
        file's lines are replaced whole, never changed in place, whenever its text changes. Whether a UX map is kept as
        the graph's slice was told by decoding its 690 KB text for each of an epic rename's relinks, 0.77 s of the
        rename (card c03d9fe96bb4, sample lock-c03d sample-epic-rename)."""
        resolved, lines = whole_path(path), self._kept_now(path)
        told = self._told.get((resolved, telling))
        if told is not None and told[0] is lines:
            return told[1]
        answer = telling("".join(lines))
        self._told[(resolved, telling)] = (lines, answer)
        return answer

    def _kept_now(self, path: Path) -> list[str]:
        """The lines ``kept`` gives of the file, as this keeps them, not copied."""
        held, resolved = self._held, whole_path(path)
        if held is None or resolved not in held.drawn:
            self.of(path)
        return self._lines.get(resolved, [])

    def forget(self, path: Path) -> None:
        """Keep no text of the file at path, so the next time it is asked for it is read: one that came to wait, or waits
        no more, with nothing written on disk."""
        resolved = whole_path(path)
        self._lines.pop(resolved, None)
        self._stamps.pop(resolved, None)
        self._told = {asked: told for asked, told in self._told.items() if asked[0] != resolved}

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
        batch is left to write its own when it ends. A file the system would not write that an edit running now wrote
        (``noted``) refuses that edit, as it does with no writes held."""
        held = self._held
        if held is None or held.thread != threading.get_ident():
            return
        for path, before in list(held.before.items()):
            self._held_written(held, path, before)
        held.before.clear()
        self._refused_if_not_written(held)

    def write(self, path: Path, lines: list[str]) -> None:
        """Write lines, each with its line ending, as the whole file, and keep them as its text; refused when the file
        changed since its text was kept. While writes are held, the file is written once they are (``held``)."""
        resolved, held = whole_path(path), self._held
        if held is None:
            self._written_once(resolved, lines)
            return
        self._held_from(held, resolved)
        self._drawn_now(held, resolved)
        self._note_before(resolved)
        self._lines[resolved] = list(lines)
        self._note_wrote(resolved, "".join(lines))
        held.wrote(resolved)

    def write_now(self, path: Path, text: str, made_from: str | None = None) -> None:
        """Write text as the whole file at path at once, also while writes are held, those held of other files made
        first: for a file that is read from disk right after, such as one of a folder that moves. A text made_from the
        file as it is on disk now, whoever wrote it, is written over that; else a change by hand refuses it."""
        self.write_held()
        resolved = whole_path(path)
        if made_from is not None and _stamp(resolved) is not None and _whole(resolved) == made_from:
            self._lines[resolved] = made_from.splitlines(keepends=True)
            self._kept_stamp(resolved, _stamp(resolved))
        self._written_once(resolved, text.splitlines(keepends=True))

    def move(self, old: Path, new: Path, text: str | None = None) -> None:
        """Move the file at old to new at once, holding text there when it is given, else its bytes as they are: new is
        written first, so the words of the file are in one of the two at every moment. A text kept of a file at new that
        is no longer there is forgotten first: the file moved there takes nothing of anybody's, and a folder put back by
        hand after a rename moved it, then renamed again, was refused as a hand edit of the place it moves to (card
        c03d9fe96bb4)."""
        self.write_held()
        resolved = whole_path(new)
        if _stamp(resolved) is None:
            self.forget(resolved)
        self._written_once(resolved, (_whole(whole_path(old)) if text is None else text).splitlines(keepends=True))
        self.take_away(old)

    def take_away(self, path: Path) -> None:
        """Take the file at path off the disk at once, with the write of it still held, and keep it as gone, so one added
        there later is not refused as written over a person's own removal of it; nothing when it is not there."""
        resolved = whole_path(path)
        self._note_before(resolved)
        if self._held is not None:
            for held in (self._held.before, self._held.drawn):
                held.pop(resolved, None)
        if _stamp(resolved) is not None:
            if not self._waiting.may_write(resolved):
                raise FileChangedOutside(resolved, _read(resolved), long_path(resolved).read_text(encoding="utf-8", errors="replace").splitlines(keepends=True))
            self._about_to_write(resolved, _whole(resolved), None, None)
            take_away(long_path(resolved))
            if self._waiting.is_waiting(resolved):
                self._waiting.wrote(resolved)
        self._lines[resolved] = []
        self._stamps[resolved] = None
        self._note_wrote(resolved, None)

    def write_drawn(self, path: Path, drawn: Callable[[], list[str]]) -> None:
        """Write the whole file as drawn gives its lines from what the graph holds, refused as ``write`` is. While writes
        are held, drawn is asked once, when the file's text is next asked for or the held writes are written, however many
        edits had the file drawn again meanwhile: a batch of fifty edits of a UX map kept as the graph's slice drew the
        whole slice fifty times, 17.6 s, where it is drawn once (card 11111d3f4095)."""
        resolved, held = whole_path(path), self._held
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
            if resolved not in self._lines:
                self._lines[resolved] = _whole(resolved).splitlines(keepends=True) if _stamp(resolved) is not None else []
            held.before[resolved] = list(self._lines[resolved])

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
        does, never refuses the write and leaves an edit half written across its files. A file that is there and the
        system will not write, as one another program holds open, waits with the text where something keeps it
        (*WritesWaiting*): its text is then the one kept here, and the write did not fail."""
        self._refused_if_changed(resolved)
        self._note_before(resolved)
        text, before = "".join(lines), _whole(resolved) if _stamp(resolved) is not None else None
        waits, is_disks = self._waiting.is_waiting(resolved), False
        self._about_to_write(resolved, before, text, _folder_missing(resolved) if before is None else None)
        if waits and not self._waiting.may_write(resolved):
            self._waiting.refused(resolved, "")
        elif before is None or self._putting_back == threading.get_ident() or not self._waiting.held_for_edit(resolved):
            is_disks = self._swapped_or_waiting(resolved, before, text, waits)
        self._lines[resolved] = list(lines)
        self._note_wrote(resolved, text)
        self._kept_stamp(resolved, _stamp(resolved), is_disks)
        self._written(resolved)

    def _swapped_or_waiting(self, resolved: Path, before: str | None, text: str, waits: bool) -> bool:
        """Swap text in as the file at resolved, tried once for one that waits already (waits), or have it wait; whether
        the disk holds it."""
        try:
            self._swapped_in(resolved, text, tried_once=waits)
        except PermissionError as refused:
            if before is None or not self._waiting.refused(resolved, refused.strerror or str(refused)):
                raise
            return False
        if waits:
            self._waiting.wrote(resolved)
        return True

    def _swapped_in(self, resolved: Path, text: str, tried_once: bool) -> None:
        swap = FileSwap(long_path(resolved), seconds=0) if tried_once else FileSwap(long_path(resolved))
        data = text.encode("utf-8", LOSSLESS)
        if not tried_once or _stamp(resolved) is None or bytes_on_disk(resolved) != data:
            swap.write_bytes(data)
            SearchedTexts.wrote(resolved)

    def write_waiting(self, path: Path, text: str) -> None:
        """Write text, which the file at path waited for, now, tried once; fails as the system refuses it."""
        resolved = whole_path(path)
        self._swapped_in(resolved, text, tried_once=True)
        self._lines[resolved] = text.splitlines(keepends=True)
        self._kept_stamp(resolved, _stamp(resolved), is_disks=True)
        self._waiting.wrote(resolved)
        self._written(resolved)

    def write_for_edit(self, path: Path, text: str) -> None:
        """Write text, held for the end of the edit running now, at path; it waits when another program holds the file
        open, and the write fails for any other refusal of the system's."""
        resolved, is_disks = whole_path(path), False
        try:
            if bytes_on_disk(resolved) != text.encode("utf-8", LOSSLESS):
                self._swapped_in(resolved, text, tried_once=False)
        except PermissionError as refused:
            self._waiting.refused(resolved, refused.strerror or str(refused))
        else:
            self._waiting.wrote(resolved)
            self._lines[resolved], is_disks = text.splitlines(keepends=True), True
        self._kept_stamp(resolved, _stamp(resolved), is_disks)

    ## what an edit wrote, and puts back when it fails

    @property
    def is_noting(self) -> bool:
        """Whether an edit running on this thread notes what it writes (``noted``)."""
        return any(each.thread == threading.get_ident() and each.is_edit for each in self._noted)

    def note_folders(self, folders: Iterable[Path]) -> None:
        """Have each edit running on this thread read folders again when it is taken back."""
        for each in self._noted:
            if each.thread == threading.get_ident():
                each.folders.extend(folder for folder in folders if folder not in each.folders)

    @contextmanager
    def noted(self, is_edit: bool = True) -> Iterator[FilesNoted]:
        """Note what each file written while the block runs held before its first write there, and what was last written,
        for an edit that fails partway to put it back (``put_back``), or, when is_edit is false, for a reader of what an
        edit wrote, such as the headings it gave other words (*HeadingLinks*), which ``is_noting`` does not count. A
        drawing that waits to be drawn (``write_drawn``) is not noted: it is drawn from the graph once the writes are
        made."""
        noted = FilesNoted(is_edit)
        self._noted.append(noted)
        try:
            yield noted
        finally:
            self._noted.remove(noted)

    def put_back(self, path: Path, before: str | None, wrote: Collection[str | None], folder_made: Path | None = None) -> None:
        """Have the file at path hold before again, the text it held before an edit, or take it away for None, with the
        folders made for it, from folder_made down, that hold nothing now: only while it holds one of wrote, the texts the
        edit wrote there, so nobody else's words are written over (*FileChangedOutside*). Texts are compared without their
        line endings, which git may have changed, and before is written with those the file has then. A file that is gone
        holds nobody's words, and is written again. An edit that fails and one a server was killed in the middle of are
        both taken back here."""
        resolved = whole_path(path)
        if not self._is_held(resolved) and before is not None and self._waiting.is_unwritten(resolved):
            # Only the log holds the edit's text: nobody's words on disk are written over.
            self._about_to_write(resolved, "".join(self._lines.get(resolved, ())), before, None)
            self._waiting.unwritten_put_back(resolved)
            self._lines[resolved] = before.splitlines(keepends=True)
            self._kept_stamp(resolved, _stamp(resolved))
            self._written(resolved)
            return
        now = self._whole_now(resolved)
        if not same_text(now, before):
            if now is not None and (self._is_changed_under_held(resolved) or not any(same_text(now, each) for each in wrote)):
                last = next((each for each in wrote if each is not None), "")
                raise FileChangedOutside(resolved, last.splitlines(keepends=True), _read(resolved))
            if before is None:
                self.take_away(resolved)
            else:
                if not self._is_held(resolved):
                    # The text there now is one the edit wrote, whatever was last kept of the file.
                    self._lines[resolved] = [] if now is None else now.splitlines(keepends=True)
                    self._kept_stamp(resolved, _stamp(resolved))
                self._putting_back = threading.get_ident()
                try:
                    self.write(resolved, (before if now is None or now in wrote else with_endings_of(before, now)).splitlines(keepends=True))
                finally:
                    self._putting_back = None
        if before is None and folder_made is not None:
            _emptied_folders_taken_away(resolved.parent, folder_made)

    def _is_held(self, resolved: Path) -> bool:
        return self._held is not None and resolved in self._held.before

    def _is_changed_under_held(self, resolved: Path) -> bool:
        """Whether the file at resolved, a write of which is held, holds something else on disk than before that write."""
        return self._is_held(resolved) and _stamp(resolved) is not None and not same_text(_whole(resolved), "".join(self._held.before[resolved]))

    def _whole_now(self, resolved: Path) -> str | None:
        """The text of the file at resolved, as its held writes leave it; None for one that is not there."""
        if self._is_held(resolved):
            text = "".join(self._lines[resolved])
            return text if text or _stamp(resolved) is not None else None
        if resolved in self._lines and self._waiting.is_unwritten(resolved):
            return "".join(self._lines[resolved])
        return _whole(resolved) if _stamp(resolved) is not None else None

    def _note_before(self, resolved: Path) -> None:
        """Note the text of the file at resolved, about to be written, for each edit running on this thread that writes
        it for the first time."""
        noting = [each for each in self._noted if each.thread == threading.get_ident() and resolved not in each.before]
        if noting:
            before = self._whole_now(resolved)
            folder_made = _folder_missing(resolved) if before is None else None
            for each in noting:
                each.before[resolved] = before
                if folder_made is not None:
                    each.folders_made[resolved] = folder_made

    def _note_wrote(self, resolved: Path, text: str | None) -> None:
        for each in self._noted:
            if each.thread == threading.get_ident() and resolved in each.before:
                each.wrote[resolved] = text

    def _refused_if_not_written(self, held: HeldWrites) -> None:
        """Refuse the edit running now a file it wrote that the system would not write, which keeps the text it had
        before the writes held: the edit is refused as a whole, so its write is not one that failed and waits, unless an
        edit before it in the batch wrote the file too."""
        failures = {path: failure for path, failure in held.failed.items() if any(path in each.wrote for each in self._noted)}
        for path in failures:
            writing = [each for each in self._noted if path in each.wrote]
            if any(each.before[path] == "".join(self._lines[path]) for each in writing):
                del held.failed[path]
            for each in writing:
                del each.wrote[path]
        if failures:
            raise next(iter(failures.values()))

    def changed_since_kept(self, path: Path) -> bool:
        """Whether the file at path no longer holds the text kept for it, as the graph read or last wrote it: another
        hand changed it, or it is gone. A file whose time or size changed is compared by its text, so one written again
        with the text kept has not changed. A file no text is kept of has not changed since."""
        resolved = whole_path(path)
        if resolved not in self._stamps:
            return False
        stamp = _stamp(resolved)
        if self._is_kept_stamp(resolved, stamp):
            return False
        if stamp is None or _read(resolved) != self._lines[resolved]:
            return True
        # Written again with the text kept, as a format writing the same text does: not a hand edit.
        self._kept_stamp(resolved, stamp, is_disks=text_waiting(resolved) is None)
        return False

    def _is_kept_stamp(self, resolved: Path, stamp: tuple[int, int] | None) -> bool:
        """Whether stamp, the file's time and size now, is the one kept for it, and that one was taken once the clock
        tick of the file's time was past, so no save since could have left it the same."""
        kept = self._stamps[resolved]
        if kept is None or stamp is None:
            return kept is None and stamp is None
        return (kept.modified_ns, kept.size) == stamp and not kept.unsure

    def _kept_stamp(self, resolved: Path, stamp: tuple[int, int] | None, is_disks: bool = False) -> None:
        """Keep stamp as the file's time and size beside the text kept of it, which is sure only when is_disks says that
        text is the one the disk holds: read from there just now, or just put there. Any other text is compared with the
        file each time it is asked for: one the file waits for, one held for the end of an edit, the one the graph read
        before somebody changed the file, or one a refused edit put back. Such a text kept with a sure stamp was taken
        for the file's own once the edit was over, and the next write put it over what the person had written there (card
        8821c7a75dd6); so a caller that says nothing keeps none.

        It is unsure too when the file's time is within a clock tick before now. A file dated after now is trusted: an
        ordinary save is dated by the clock, so one made since carries another time. A same-size save that sets the file's
        time back to that same future value goes unseen."""
        if stamp is None:
            self._stamps[resolved] = None
            return
        self._stamps[resolved] = _KeptStamp(stamp[0], stamp[1], not is_disks or 0 <= self._clock() - stamp[0] < _CLOCK_TICK_NS)

    def _refused_if_changed(self, resolved: Path) -> None:
        """Refuse a write of the file at resolved that changed since its text was kept, or since the graph read it
        (*FileChangedOutside*)."""
        if self._is_changed(resolved) and self._waiting.edited_as_read(resolved, self.kept_text(resolved)):
            self._refused_if_changed(resolved)
            return
        if self.changed_since_kept(resolved):
            raise FileChangedOutside(resolved, list(self._lines[resolved]), _read(resolved) if _stamp(resolved) is not None else [])
        if self._is_changed(resolved):
            raise FileChangedOutside(resolved, [], _read(resolved))

    def _is_changed(self, resolved: Path) -> bool:
        """Whether the file at resolved changed since its text was kept, or since the graph read it when none was."""
        if resolved in self._stamps:
            return self.changed_since_kept(resolved)
        return _stamp(resolved) is not None and not self._as_read(resolved)

    def kept_text(self, resolved: Path) -> str | None:
        """The text kept of the file at resolved, its whole path, as the graph read it or an edit left it; none when none is kept."""
        return "".join(self._lines[resolved]) if resolved in self._lines else None

    def refused_if_changed_outside(self, path: Path) -> None:
        """Refuse when the file at path changed since its text was kept, or since the graph read it
        (*FileChangedOutside*), even where an edit would be made on the text the graph read and joined with the file's
        own after (``WritesWaiting.edited_as_read``): an edit that decides from what the graph holds of a file, such as
        a member a class's base declares, is then made again once the graph has read what the file holds now."""
        resolved = whole_path(path)
        if self._is_changed(resolved) and not self._as_read(resolved):
            raise FileChangedOutside(resolved, list(self._lines.get(resolved, [])), _read(resolved) if _stamp(resolved) is not None else [])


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
    return bytes_at(path).decode("utf-8").splitlines(keepends=True)


def _whole(path: Path) -> str:
    """The file's text with its line endings, its bytes as they are also where they are not UTF-8."""
    return bytes_at(path).decode("utf-8", LOSSLESS)


def _folder_missing(path: Path) -> Path | None:
    """The topmost folder above path that is not there, which a write of path makes; none when its own folder is there."""
    missing = [folder for folder in path.parents if not long_path(folder).exists()]
    return missing[-1] if missing else None


def _emptied_folders_taken_away(folder: Path, top: Path) -> None:
    """Take away folder and each above it, up to top, that holds nothing."""
    while folder.is_relative_to(top) and long_path(folder).is_dir() and not any(long_path(folder).iterdir()):
        long_path(folder).rmdir()
        folder = folder.parent
