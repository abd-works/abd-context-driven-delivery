"""RenderStamps, RenderStamp, RenderedBy. All the knowledge graph keeps of a render-format file it wrote, such as a drawing
beside a model document: the file's size, its modification time, a hash of what was written, the practice and fidelity
whose render wrote it and, for a drawing of a practice that says the parts its drawings show, a hash of the parts of the
model it draws, never its text or a model of it (CDR 0006). A render reads the file from disk only while it writes it, so a person's layout is kept, then lets the text
go; a stamp that no longer matches the file says a person changed it since, and the next write keeps what they changed
(*DrawingMerge*), or is refused (*FileChangedOutside*) where no text of the drawing as a tool last drew it is kept to tell
that from (*DrawingsLastDrawn*). Each stamp is kept on disk as it is taken (*RenderStampsFile*), so a drawing changed
while no server ran is still refused by the next one, whose graph opens by names and reads no saved graph (card
335eeb2ad3ed). A graph saved whole keeps them too, beside its manifest rather than in it (cards 264a2f807953,
24d58cf0409a)."""

from __future__ import annotations

import dataclasses
import hashlib
import logging
import os
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from harness.git.git import RepoConnectError
from harness.graph.drawing_content import DrawingUnreadable
from harness.graph.drawing_merge import DrawingMerge
from harness.graph.drawings_in_git import DrawingsInGit
from harness.graph.drawings_last_drawn import DrawingsLastDrawn
from harness.graph.drawn_mark import MARKED_SUFFIXES, PAGE_SUFFIXES, DrawnMark, suffix_of
from harness.graph.drawn_places import DrawnPlaces
from harness.graph.file_lines import long_path
from harness.graph.file_texts import FileChangedOutside
from harness.graph.render_stamps_file import RenderStampsFile
from harness.graph.write_failures import KeptByHand, PutBackOn
from harness.guidance.cells_placed import CellsPlaced
from harness.markdown.format import Format
from harness.process.file_swap import FileSwap
from harness.process.whole_path import whole_path

_LOGGER = logging.getLogger(__name__)

# How long after a file's modification time a save may still leave the file that same time, as *FileTexts* judges it:
# a stamp taken sooner than this after the file's time is compared by its hash, since a same-size save in that tick
# leaves the time and size as they were.
_CLOCK_TICK_NS = 100_000_000
# Bytes of the hash of what was written: enough that two different texts of one file never share it by chance.
_HASH_BYTES = 16
# How long git is not asked again after it did not answer in time what the checkout holds: each render and each edit's
# draw of a drawing with no stamp otherwise waited out git's whole timeout again (card 6c0ce42c10d4).
GIT_UNANSWERED_FOR_NS = 60_000_000_000


@dataclass(frozen=True, slots=True)
class RenderedBy:
    """The practice, by its key such as ``ux``, and the fidelity, such as ``mockup``, whose render wrote a file: what
    tells a fidelity's own drawing from another practice's drawing that the fidelity's declared paths name too, such as
    a story map's drawing in an epic's .context, without reading the drawing."""

    practice: str
    fidelity: str


@dataclass(frozen=True, slots=True)
class RenderStamp:
    """What is left in memory of one write of a render-format file: enough to tell the graph's own write from a
    person's, the practice and fidelity whose render wrote it (by; none when the writer did not say), and the hash of
    the parts of the model the text draws (parts_hash; none when the render did not say them), with the hash of those
    under each part at the top of the model, by its path (top_hashes), about a hundred bytes for each file and twenty
    more for each part at the top; with the hash of what the tool drew (drawn_hash) when what was written holds a person's
    changes beside it. Unsure when it was taken within a clock tick of the file's time."""

    size: int
    modified: int
    written_hash: bytes
    unsure: bool = False
    by: RenderedBy | None = None
    parts_hash: bytes | None = None
    top_hashes: tuple[tuple[str, bytes], ...] | None = None
    drawn_hash: bytes | None = None

    @property
    def tools_hash(self) -> bytes:
        """The hash of the text the tool drew, whatever a person's changes made of it in the file."""
        return self.drawn_hash or self.written_hash

    @classmethod
    def from_written(cls, file: Path, written: str, by: RenderedBy | None, clock: Callable[[], int] = time.time_ns) -> RenderStamp:
        """The file's size and modification time as it stands after the write, the hash of written, and by, whose render
        wrote it."""
        status = os.stat(long_path(file))
        return cls(status.st_size, status.st_mtime_ns, _hash_of(written), 0 <= clock() - status.st_mtime_ns < _CLOCK_TICK_NS, by)

    @classmethod
    def as_it_is(cls, file: Path, clock: Callable[[], int]) -> RenderStamp:
        """The stamp of the file as it stands, whoever wrote it."""
        return dataclasses.replace(cls.from_written(file, "", None, clock), written_hash=_hash_on_disk(file))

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
        return _hash_on_disk(file) == self.written_hash

    @classmethod
    def of_no_known_text(cls) -> RenderStamp:
        """The stamp of a drawing holding changes git does not hold and nobody can tell from a person's: it matches no
        file, so the drawing counts as changed by hand until it is rendered again."""
        return cls(0, 0, b"")

    @classmethod
    def from_record(cls, record: Any) -> RenderStamp:
        """The stamp a saved graph keeps as record (``record``); *RenderStampsUnreadable* naming the field that is missing
        or of the wrong type when record is not one, each field taken as JSON writes it and never cast, so the text "ab"
        is not read as rendered by practice a at fidelity b, nor the text "false" as unsure (card 8ccf373dd0e5)."""
        fields = _StampRecord(record)
        return cls(
            fields.whole_number("size"),
            fields.whole_number("modified"),
            fields.hash("written"),
            fields.flag("unsure"),
            fields.rendered_by(),
            fields.hash("parts") if fields.holds("parts") else None,
            fields.tops(),
            fields.hash("drawn") if fields.holds("drawn") else None,
        )

    @property
    def record(self) -> dict[str, Any]:
        """The stamp as JSON keeps it with a saved graph's manifest, every field, so the next cdd server restores it as
        it was (card 264a2f807953)."""
        record: dict[str, Any] = {"size": self.size, "modified": self.modified, "written": self.written_hash.hex()}
        if self.unsure:
            record["unsure"] = True
        if self.by is not None:
            record["by"] = [self.by.practice, self.by.fidelity]
        if self.parts_hash is not None:
            record["parts"] = self.parts_hash.hex()
        if self.top_hashes is not None:
            record["tops"] = [[top, kept.hex()] for top, kept in self.top_hashes]
        if self.drawn_hash is not None:
            record["drawn"] = self.drawn_hash.hex()
        return record


class RenderStampsUnreadable(ValueError):
    """A saved graph's record of render stamps that is not one: the message names what is wrong with it."""


class _StampRecord:
    """One stamp's record as a saved graph keeps it, read a field at a time, each field refused by name, as
    *RenderStampsUnreadable*, when it is missing or JSON holds it as another type than the stamp writes."""

    def __init__(self, record: Any) -> None:
        if not isinstance(record, dict):
            raise RenderStampsUnreadable(f"the stamp is {record!r}, not an object")
        self._record = record

    def holds(self, field: str) -> bool:
        """Whether the record says field, a field it may leave out, at all: one it holds as null says nothing."""
        return self._record.get(field) is not None

    def whole_number(self, field: str) -> int:
        """field as the whole number the record holds, never true or false, which JSON keeps apart from numbers."""
        value = self._required(field)
        if type(value) is not int:
            raise RenderStampsUnreadable(f"{field} is {value!r}, not a whole number")
        return value

    def flag(self, field: str) -> bool:
        """field, which the record leaves out when it is false, as true or false."""
        value = self._record.get(field, False)
        if not isinstance(value, bool):
            raise RenderStampsUnreadable(f"{field} is {value!r}, not true or false")
        return value

    def hash(self, field: str) -> bytes:
        """field as the bytes of the hex text the record holds."""
        return self._bytes_of(field, self._required(field))

    def rendered_by(self) -> RenderedBy | None:
        """The practice and fidelity whose render wrote the file, a list of the two texts in the record; none when it
        says none."""
        if not self.holds("by"):
            return None
        by = self._record["by"]
        if not isinstance(by, list) or len(by) != 2 or not all(isinstance(each, str) for each in by):
            raise RenderStampsUnreadable(f"by is {by!r}, not a list of a practice and a fidelity")
        return RenderedBy(by[0], by[1])

    def tops(self) -> tuple[tuple[str, bytes], ...] | None:
        """The hash of the parts under each part at the top of the model, by its path, each a pair in the record; none
        when it says none."""
        if not self.holds("tops"):
            return None
        tops = self._record["tops"]
        if not isinstance(tops, list) or not all(isinstance(pair, list) and len(pair) == 2 and isinstance(pair[0], str) for pair in tops):
            raise RenderStampsUnreadable(f"tops is {tops!r}, not a list of pairs of a path and a hash")
        return tuple((top, self._bytes_of("tops", kept)) for top, kept in tops)

    def _required(self, field: str) -> Any:
        if field not in self._record:
            raise RenderStampsUnreadable(f"{field} is missing")
        return self._record[field]

    def _bytes_of(self, field: str, value: Any) -> bytes:
        if not isinstance(value, str):
            raise RenderStampsUnreadable(f"{field} holds {value!r}, not hex")
        try:
            return bytes.fromhex(value)
        except ValueError as reason:
            raise RenderStampsUnreadable(f"{field} holds {value!r}, not hex") from reason


@dataclass(frozen=True)
class SavedStamps:
    """The render stamps a save of the graph keeps, by each drawing's whole path, each named in the record from project,
    the folder the graph was loaded from. Whole when they are every stamp the graph keeps, as once it restored those its
    saved graph kept, so a save writes them as they are and a stamp let go stays gone; not whole when the graph stamped
    drawings before it restored any, so a save keeps the file's stamp of each drawing the graph has not stamped itself
    (``over``), never writing its few stamps over the file's many (card 24d58cf0409a). Kept beside the graph's manifest,
    not in it: a save with no manifest, as after the graph's overlays changed, still keeps them."""

    project: Path
    stamps: dict[Path, RenderStamp]
    whole: bool = True
    # The drawings the graph let go of before it restored any, deleted from disk (``RenderStamps.let_go_of_deleted``):
    # a save that is not whole drops the file's stamp of each, never taking back a stamp the graph let go.
    let_go: frozenset[Path] = frozenset()

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> SavedStamps:
        """The stamps a saved graph keeps as record (``record``), whole; *RenderStampsUnreadable* naming what is wrong
        when record is not one."""
        if not isinstance(record, dict) or not isinstance(record.get("project"), str) or not isinstance(record.get("drawings"), dict):
            raise RenderStampsUnreadable(f"the render stamps are {record!r}, not an object of a project and its drawings")
        project = Path(record["project"])
        stamps: dict[Path, RenderStamp] = {}
        for name, stamp in record["drawings"].items():
            drawing = project / name
            try:
                stamps[whole_path(drawing)] = RenderStamp.from_record(stamp)
            except RenderStampsUnreadable as reason:
                # The drawing by its whole path, so the person knows which stamp of the saved graph is not one.
                raise RenderStampsUnreadable(f"the stamp of {drawing.as_posix()}: {reason}") from reason
        return cls(project, stamps)

    @property
    def record(self) -> dict[str, Any]:
        """The stamps as JSON keeps them with a saved graph: the project, and each stamp by its drawing's path from it."""
        return {"project": self.project.as_posix(), "drawings": {self._name_of(file): stamp.record for file, stamp in sorted(self.stamps.items())}}

    def rooted_at(self, project: Path) -> SavedStamps:
        """These stamps under project, the folder whose saved graph file read them: each drawing named in the record from
        the project the record names is taken at the same name under project, so a graph.json copied to another checkout
        says nothing of the old checkout's drawings (card 8ccf373dd0e5); a drawing outside the project keeps its whole
        path."""
        rooted = whole_path(project)
        if rooted == self.project:
            return self
        return SavedStamps(rooted, {self._under(rooted, file): stamp for file, stamp in self.stamps.items()}, self.whole)

    def _under(self, project: Path, file: Path) -> Path:
        """file at the same name under project, as the record names it; a file outside this project as it is."""
        try:
            return whole_path(project / file.relative_to(self.project))
        except ValueError:
            return file

    def over(self, kept: SavedStamps | None) -> SavedStamps:
        """These stamps as a save writes them over kept, those its file holds: as they are when they are whole or the file
        holds none; else with the file's stamp of each drawing these do not stamp. What is written is whole."""
        if self.whole or kept is None:
            return SavedStamps(self.project, dict(self.stamps))
        return SavedStamps(self.project, {**{file: stamp for file, stamp in kept.stamps.items() if file not in self.let_go}, **self.stamps})

    def standing(self) -> SavedStamps:
        """These stamps without those of a drawing gone from disk, which match no file, so a save never keeps them and
        the record does not grow with every drawing ever deleted (card 8ccf373dd0e5)."""
        return SavedStamps(self.project, {file: stamp for file, stamp in self.stamps.items() if long_path(file).is_file()}, self.whole, self.let_go)

    def _name_of(self, file: Path) -> str:
        """file as the record names it: from the project, with forward slashes; a file outside the project whole."""
        try:
            return file.relative_to(self.project).as_posix()
        except ValueError:
            return file.as_posix()


class RenderStamps:
    """*RenderStamps* keep, for each render-format file the graph wrote, only its *RenderStamp*. A file with no stamp
    has not been written by the graph, so it is read over as it is, though each drawing git knows is given one as a server
    opens its checkout (``opened_on``); a file whose stamp no longer matches was changed by
    hand. A drawing is then read for a write as a tool last drew it, at the places the person gave its cells (``read``),
    and what else they changed is put onto what is written (``write``, *DrawingMerge*); a write of one whose last drawn
    text is not kept, and of any other file, is refused until it is rendered again (``stamp``). With a folder to keep
    them in (kept_in), each is written there as it is taken and let go, and what another server of the folder wrote
    there since is read before any is asked for."""

    def __init__(self, written: Callable[[Path], None] = lambda path: None, clock: Callable[[], int] = time.time_ns, kept_in: Callable[[], Path | None] = lambda: None, put_back: Callable[[PutBackOn], None] = lambda put_back: None, kept_by_hand: Callable[[KeptByHand], None] = lambda kept: None) -> None:
        # Told each file written, as *FileTexts* tells the graph, which then keeps the file in its manifest as it is.
        self._written = written
        # The time now in nanoseconds, which a stamp is judged against; a spec fixes it.
        self._clock = clock
        self._stamps: dict[Path, RenderStamp] = {}
        # Counted up each time a file is stamped by a render that did not write it before, or its stamp is let go:
        # what tells a reader of ``rendered_by`` that its answer changed, without asking it again (*PracticeFiles*).
        self._revision = 0
        # Whether the stamps a saved graph kept are restored: these are then every stamp the graph keeps, so a save
        # writes them as they are; before, a save keeps the file's stamp of each drawing not stamped here (``saved``).
        self._restored = False
        # The drawings whose stamp was let go, deleted from disk, and not stamped since: neither a save that is not whole
        # nor a restore takes their saved stamp back (``saved``, ``restored``).
        self._let_go: set[Path] = set()
        self._guard = threading.Lock()
        # The folder the stamps are kept in, asked for once it is first needed, since a graph learns it after it is made.
        self._kept_in = kept_in
        # Where CDD last drew each cell of a drawing, and which a person placed: in the same folder, or the checkout's.
        self.places = DrawnPlaces(kept_in)
        # Told the places a person gave that an edit's draw did not keep, once the drawing is written (``redrawn``).
        self._put_back = put_back
        # The text of each drawing as a tool last drew it, in the same folder.
        self._last_drawn = DrawingsLastDrawn(kept_in)
        # Told each thing both a person and the model changed on a drawing, where the person's stays (``write``).
        self._kept_by_hand = kept_by_hand
        self._file: RenderStampsFile | None = None
        # The checkout whose drawings with no stamp are still to be stamped (``opened_on``); none once they are.
        self._in_git: DrawingsInGit | None = None
        # When git last did not answer in time what that checkout holds, by the clock; none while it answers.
        self._git_unanswered_at: int | None = None
        # The hash of the text each drawing held when it was last compared with the model's draw (``first_compared``).
        self._compared: dict[Path, str] = {}

    def _on_disk(self) -> RenderStampsFile | None:
        folder = self._kept_in()
        if self._file is None and folder is not None:
            self._file = RenderStampsFile(folder)
        return self._file

    def _read_kept(self) -> None:
        """Take the stamps written on disk since they were last read, each the newest of its drawing, whichever server
        of the folder took it."""
        kept = self._on_disk()
        for drawing, stamp in (kept.since_read() if kept is not None else {}).items():
            held = self._stamps.get(drawing)
            if stamp is None:
                self._stamps.pop(drawing, None)
                self._let_go.add(drawing)
            else:
                self._stamps[drawing] = stamp
                self._let_go.discard(drawing)
            if (held.by if held is not None else None) != (stamp.by if stamp is not None else None):
                self._revision += 1

    def _hold(self, drawing: Path, stamp: RenderStamp | None) -> None:
        """Hold stamp as the drawing's, none to let go of it, here and on disk."""
        if stamp is None:
            self._stamps.pop(drawing, None)
            self._let_go.add(drawing)
            self._last_drawn.let_go(drawing)
        else:
            self._stamps[drawing] = stamp
            self._let_go.discard(drawing)
        kept = self._on_disk()
        if kept is not None:
            kept.keep(drawing, stamp)

    @property
    def revision(self) -> int:
        """How many times whose render wrote a stamped file has changed: the same number answers the same
        ``rendered_by``, the files still being there."""
        return self._revision

    def saved(self, project: Path) -> SavedStamps | None:
        """What a save of the graph loaded from project keeps of these stamps: none when the graph stamped no file and
        restored none, as a graph built in this process, so the save keeps those its file holds; else every stamp, whole once the
        saved graph's stamps are restored, and before that only those stamped here, which the save puts over the file's
        (*SavedStamps*), so a render before the saved graph is read drops no other drawing's stamp (card 24d58cf0409a)."""
        with self._guard:
            self._read_kept()
            if not self._restored and not self._stamps and not self._let_go:
                return None
            return SavedStamps(whole_path(project), dict(self._stamps), self._restored, frozenset(self._let_go))

    def kept(self) -> dict[Path, RenderStamp]:
        """Each stamp kept, by the file's whole path: what a save of the graph keeps with its manifest."""
        with self._guard:
            self._read_kept()
            return dict(self._stamps)

    def restored(self, stamps: dict[Path, RenderStamp]) -> None:
        """Hold each of stamps, those a saved graph kept, as it was, for each file this process has not stamped: a file
        changed while no server ran no longer matches its stamp, so its next write is refused (*FileChangedOutside*), and
        a drawing a render wrote is listed at that render's fidelity again (``rendered_by``). A file this process stamped
        keeps its own stamp, since a stamp taken in this process is at least as new as the one its last save kept, and the
        older one would refuse the graph's own later write as a hand edit; every other drawing still takes its saved
        stamp, so the next save keeps them all (card 24d58cf0409a)."""
        with self._guard:
            self._read_kept()
            taken = {
                resolved: stamp
                for resolved, stamp in ((whole_path(file), stamp) for file, stamp in stamps.items())
                if resolved not in self._stamps and resolved not in self._let_go
            }
            self._stamps.update(taken)
            self._restored = True
            if taken:
                self._revision += 1

    def restored_still_matching(self, stamps: dict[Path, RenderStamp]) -> None:
        """Hold, as ``restored`` does, each of stamps whose file still holds what it says was written (``matches``): a
        graph read whole again under another graph key keeps the stamps its saved graph kept, since they say what is on
        disk, not what the graph was made under, but not one of a drawing changed since, whose saved stamp no longer
        says what the graph wrote there (card 9fc3aeeed014)."""
        self.restored({file: stamp for file, stamp in stamps.items() if stamp.matches(Path(file))})

    def read(self, file: Path) -> str:
        """The file's text as the next write is made over it, empty for a file that is not there, read for one write and
        kept nowhere: as it is on disk, or, for a drawing that holds what a person changed, as a tool last drew it, each
        cell where the person put it and the cells of their own kept (*DrawingMerge* ``as_last_drawn``); refused when the
        file changed by hand since the graph last wrote it and what the person changed is not known
        (*FileChangedOutside*)."""
        resolved = whole_path(file)
        if self.changed_by_hand(resolved):
            return self._by_hand_on(resolved).as_last_drawn
        stamp = self._stamp_of(resolved)
        if stamp is not None and stamp.drawn_hash is not None:
            last_drawn = self._as_last_drawn(resolved, stamp)
            if last_drawn is not None:
                return last_drawn
        return self.as_it_is(resolved)

    def holds_changes_by_hand(self, file: Path) -> bool:
        """Whether the file holds what a person changed: since the graph last wrote it, or before, beside what it wrote."""
        stamp = self._stamp_of(whole_path(file))
        return self.changed_by_hand(file) or stamp is not None and stamp.drawn_hash is not None

    def _by_hand_on(self, drawing: Path) -> DrawingMerge:
        """What a person changed on the drawing since a tool last drew it; refused (*FileChangedOutside*) when the text it
        was drawn with is not kept, or the drawing cannot be read."""
        stamp = self._stamp_of(drawing)
        last_drawn = self._as_last_drawn(drawing, stamp) if stamp is not None and long_path(drawing).is_file() else None
        if last_drawn is None:
            raise FileChangedOutside(drawing, [], _lines_of(drawing))
        try:
            return DrawingMerge(Format.from_extension(drawing.suffix), last_drawn, self.as_it_is(drawing))
        except (DrawingUnreadable, UnicodeDecodeError) as unread:
            raise FileChangedOutside(drawing, [], []) from unread

    def _as_last_drawn(self, drawing: Path, stamp: RenderStamp) -> str | None:
        """The text a tool last drew the drawing with, none when what is kept is not the text stamp was taken of."""
        kept = self._last_drawn.text_of(drawing)
        return kept.decode("utf-8") if kept is not None and _hash_of_bytes(kept) == stamp.tools_hash else None

    def _stamp_of(self, drawing: Path) -> RenderStamp | None:
        with self._guard:
            self._read_kept()
            return self._stamps.get(drawing)

    def as_it_is(self, file: Path) -> str:
        """The file's text as it is on disk, a hand edit included, empty for a file that is not there: what the cells
        drawn before an edit are found on, which writes nothing."""
        resolved = whole_path(file)
        return _read(resolved) if long_path(resolved).is_file() else ""

    def write(self, file: Path, written: str, by: RenderedBy | None = None, over: str | None = None, ids: Mapping[str, str] = {}) -> RenderStamp:
        """Write written as the whole file and keep its stamp, the text let go, with by, whose render wrote it (none
        keeps whose the file's stamp already says). What a person changed on a drawing is put onto written first, ids
        giving each cell named again its new id, and what the model changed there too is told (*DrawingMerge* ``onto``).
        Refused (*FileChangedOutside*), so a person's edit is never written over, when the file changed by hand since the
        graph last wrote it and either what the person changed is not known or over, the text written was made from
        (``read``), is not what the file answers now, as once a cell is moved meanwhile. The file is staged beside and
        swapped in (*FileSwap*), as *FileTexts* writes, then told to written."""
        resolved = whole_path(file)
        written = self._marked(resolved, written)
        text, told = written, ()
        if self.changed_by_hand(resolved):
            by_hand = self._by_hand_on(resolved)
            if by_hand.as_last_drawn != over:
                raise FileChangedOutside(resolved, [], _lines_of(resolved))
            text, told = by_hand.onto(written, ids)
        elif self.holds_changes_by_hand(resolved):
            text, told = self._by_hand_on(resolved).onto(written, ids)
        FileSwap(long_path(resolved)).write_text(text, newline="")
        stamp = self._stamped(resolved, text, by, written)
        self._written(resolved)
        if told:
            self._kept_by_hand(KeptByHand(str(resolved), told))
        return stamp

    def stamp(self, file: Path, written: str, by: RenderedBy | None = None) -> RenderStamp:
        """Keep the stamp of written, just written as the file, by whose render, by, wrote it: none keeps the practice
        and fidelity the file's stamp already names, so a drawing a render wrote stays that render's when an edit draws
        it again. All of a drawing stamped so counts as what a tool drew, whatever a person changed before, and a draw.io
        drawing is marked as a tool's draw in the file (*DrawnMark*), written again when its mark did not hold."""
        resolved = whole_path(file)
        marked = self._marked(resolved, written)
        if marked != written:
            self.places.keep_given(resolved, written)
            FileSwap(long_path(resolved)).write_text(marked, newline="")
            self._written(resolved)
        return self._stamped(resolved, marked, by, marked)

    def _marked(self, drawing: Path, drawn: str) -> str:
        """drawn, a tool's draw of the drawing, marked as one (*DrawnMark*), so the file says so wherever git takes it; a
        file that is no draw.io drawing as it is."""
        return DrawnMark(drawn).marked if suffix_of(drawing) in MARKED_SUFFIXES else drawn

    def _stamped(self, resolved: Path, written: str, by: RenderedBy | None, drawn: str) -> RenderStamp:
        """Keep the stamp of written, just written as the file, and drawn, the text a tool drew before a person's changes
        were put onto it, as what the drawing was last drawn with."""
        with self._guard:
            self._read_kept()
            held = self._stamps.get(resolved)
            stamp = RenderStamp.from_written(resolved, written, by or (held.by if held is not None else None), self._clock)
            if drawn != written:
                stamp = dataclasses.replace(stamp, drawn_hash=_hash_of(drawn))
            self._last_drawn.keep(resolved, drawn.encode("utf-8"))
            if held is not None and held.tools_hash == stamp.tools_hash:
                # The same text draws the same parts.
                stamp = dataclasses.replace(stamp, parts_hash=held.parts_hash, top_hashes=held.top_hashes)
            self._hold(resolved, stamp)
            if held is None or held.by != stamp.by:
                self._revision += 1
        return stamp

    def redrawn(self, drawing: Path, held: str, text: str, placed: CellsPlaced | None, ids: Mapping[str, str] = {}) -> None:
        """Keep where an edit's draw of the drawing, text, just written over held, has each cell (*DrawnPlaces*
        ``redrawn``), and tell the places a person gave that it did not keep."""
        told = self.places.redrawn(drawing, held, text, placed, ids)
        if told:
            self._put_back(PutBackOn(str(drawing), told))

    def keep_parts(self, drawing: Path, parts: Sequence[Any] | None) -> None:
        """Keep on the drawing's stamp, just written or found standing as written, that its text draws parts of the
        model; with no parts, let go of them, since the text no longer says which parts it draws. A drawing with no
        stamp keeps nothing, so its next edit draws it whole."""
        resolved = whole_path(drawing)
        with self._guard:
            self._read_kept()
            held = self._stamps.get(resolved)
            if held is not None:
                said = (None, None) if parts is None else (_hash_of(repr(tuple(parts))), _top_hashes(parts))
                self._hold(resolved, dataclasses.replace(held, parts_hash=said[0], top_hashes=said[1]))

    def draws(self, drawing: Path, text: str, parts: Sequence[Any]) -> bool:
        """Whether text, the drawing as it is read for a write, is what a tool last drew there, and that text draws parts:
        every cell of the drawing then stands as a render of a model showing parts writes it, so an edit that changes one
        part draws only that part (card 1c8992500983)."""
        with self._guard:
            self._read_kept()
            held = self._stamps.get(whole_path(drawing))
        return held is not None and held.parts_hash is not None and (held.tools_hash, held.parts_hash) == (_hash_of(self._marked(Path(drawing), text)), _hash_of(repr(tuple(parts))))

    def tops_without(self, drawing: Path, path: str) -> tuple[tuple[str, bytes], ...] | None:
        """The hashes of the parts under each part at the top of the model that the drawing's stamp keeps, by its path,
        once the node at path is taken off: a part at the top taken off whole leaves them, and the one path is under
        keeps no hash, so the next edit inside it finds it differs and draws it alone; none when the stamp keeps none."""
        with self._guard:
            self._read_kept()
            held = self._stamps.get(whole_path(drawing))
        if held is None or held.top_hashes is None:
            return None
        top = path.split("/", 1)[0]
        return tuple((each, b"" if each == top else kept) for each, kept in held.top_hashes if each != path)

    def keep_tops(self, drawing: Path, tops: tuple[tuple[str, bytes], ...] | None) -> None:
        """Keep on the drawing's stamp, just written, the hashes of the parts under each part at the top of the model it
        draws (tops, ``tops_without``), and no hash of the whole parts, which nobody rendered."""
        resolved = whole_path(drawing)
        with self._guard:
            self._read_kept()
            held = self._stamps.get(resolved)
            if held is not None:
                self._hold(resolved, dataclasses.replace(held, parts_hash=None, top_hashes=tops))

    def top_changed(self, drawing: Path, text: str, parts: Sequence[Any]) -> str:
        """The path of the one part at the top of the model whose parts differ from those the drawing's stamp keeps,
        when text, the drawing as it is read for a write, is what a tool last drew there, every other part at the top the same
        and in the same order: the part an edit inside it changed, such as the epic a story was added to, drawn alone
        over its own cells (*DrawnAgain*). Empty when the text is not what was written, the stamp keeps no parts, no part
        differs, more than one does, or a part at the top is added, taken off or moved."""
        with self._guard:
            self._read_kept()
            held = self._stamps.get(whole_path(drawing))
        if held is None or held.top_hashes is None or held.tools_hash != _hash_of(self._marked(Path(drawing), text)):
            return ""
        now = _top_hashes(parts)
        if [top for top, _ in held.top_hashes] != [top for top, _ in now] or len({top for top, _ in now}) != len(now):
            return ""
        changed = [top for (top, kept), (_, shown) in zip(held.top_hashes, now) if kept != shown]
        return changed[0] if len(changed) == 1 else ""

    def rendered_by(self, practice: str) -> dict[Path, str]:
        """Each file still there that a render of the practice keyed practice wrote, with the fidelity whose render it
        was: what places a drawing in a render format at a fidelity without reading it (CDR 0006). A file whose stamp
        names no practice, or another, is not the practice's."""
        with self._guard:
            self._read_kept()
            stamped = [(file, stamp.by) for file, stamp in self._stamps.items()]
        return {file: by.fidelity for file, by in stamped if by is not None and by.practice == practice and long_path(file).is_file()}

    def changed_by_hand(self, file: Path) -> bool:
        """Whether the file no longer holds what the graph last wrote in it, or what it held as the checkout was opened,
        and holds no tool's draw of it brought since (``_drawn_by_a_tool``); a file with no stamp has not been written by the
        graph, so it holds no hand edit, but one whose checkout git could not be asked of may (``opened_on``), and counts
        as changed for the minute git is not asked again after it did not answer in time (``GIT_UNANSWERED_FOR_NS``)."""
        resolved = whole_path(file)
        with self._guard:
            self._read_kept()
            if resolved not in self._stamps:
                self._stamp_unstamped()
            stamp = self._stamps.get(resolved)
            unanswered = self._in_git is not None and self._in_git.is_there
        if stamp is None:
            return unanswered and long_path(resolved).is_file()
        return not stamp.matches(resolved) and not self._drawn_by_a_tool(resolved, stamp)

    def _drawn_by_a_tool(self, drawing: Path, stamp: RenderStamp) -> bool:
        """Whether the drawing, changed since stamp was taken, holds a tool's draw of it as it is, its mark still holding
        (*DrawnMark*), as one drawn on another checkout that a merge or a checkout brought does; stamped as it is when it
        does, keeping whose render it is. Taken for a person's edit, a merge's newer draw of a class card was kept
        against the model's (card 646ed17f9188). Git cannot tell: a person's edit made in draw.io and committed is held
        by git as it is too, and stamped as a tool's it was drawn over (card 791212d98a69). A person's edit changes the
        text the mark was taken of, so it stays theirs; a drawing no tool marked, as one drawn before tools marked their
        draws, does too."""
        text = long_path(drawing).read_bytes() if long_path(drawing).is_file() else b""
        if not DrawnMark(text.decode("utf-8", errors="replace")).is_drawn_by_a_tool:
            return False
        with self._guard:
            self._read_kept()
            held = self._stamps.get(drawing)
            if held != stamp:
                # Stamped again meanwhile, as by another server's write.
                return held is not None and held.matches(drawing)
            self._hold(drawing, dataclasses.replace(RenderStamp.from_written(drawing, "", stamp.by, self._clock), written_hash=_hash_of_bytes(text)))
            self._last_drawn.keep(drawing, text)
        return True

    def opened_on(self, in_git: DrawingsInGit) -> None:
        """Stamp each drawing of the checkout a cdd server opens that has no stamp: as it is, so every hand edit made
        from then on is refused, also in a checkout git brought the drawings to without their stamps; but one with
        changes git does not hold, which may be a person's only copy, counts as changed by hand
        (``RenderStamp.of_no_known_text``). So whatever is drawn over is in git. A drawing behind its model cannot be told
        from one a person changed: of this repository's 42 class diagrams 41 differed from what their models draw (card
        335eeb2ad3ed). A checkout not made yet, as a new ticket's worktree is when its session opens, or that git could
        not be asked of, is stamped once a drawing with no stamp is asked for (``changed_by_hand``); git that did not
        answer in time is remembered for a minute (``GIT_UNANSWERED_FOR_NS``) and asked again only after it, so no ask
        waits out git's whole timeout again meanwhile."""
        with self._guard:
            self._in_git = in_git
            self._git_unanswered_at = None
            self._read_kept()
            try:
                self._stamp_unstamped()
            finally:
                in_git.dropped()

    def _stamp_unstamped(self) -> None:
        """Stamp the drawings of the checkout opened that have no stamp (``opened_on``), once it is there and git answers."""
        in_git = self._in_git
        if in_git is None or not in_git.is_there or self._git_waited_on():
            return
        try:
            unstamped = [drawing for drawing in in_git.all() if drawing not in self._stamps]
            uncommitted = set(in_git.uncommitted()) if unstamped else set()
        except RepoConnectError as unanswered:
            # Asked again for a drawing with no stamp once GIT_UNANSWERED_FOR_NS has passed; until git answers, each
            # counts as changed by hand.
            self._git_unanswered_at = self._clock()
            _LOGGER.warning("the drawings with no stamp were not stamped: %s", unanswered)
            return
        for drawing in unstamped:
            text = long_path(drawing).read_bytes()
            if suffix_of(drawing) in PAGE_SUFFIXES and not DrawnMark(text.decode("utf-8", errors="replace")).carries_a_mark:
                # A page no tool ever drew, as most HTML a repository holds is, is no render's (card 31469da3fb10).
                continue
            if drawing in uncommitted or not self._as_a_tool_drew_it(drawing, text):
                self._hold(drawing, RenderStamp.of_no_known_text())
            else:
                self._hold(drawing, RenderStamp.as_it_is(drawing, self._clock))
                # What git holds counts as what a tool drew, so a hand edit made from now on is told from it.
                self._last_drawn.keep(drawing, text)
        self._in_git = None

    def _git_waited_on(self) -> bool:
        """Whether git did not answer in time less than GIT_UNANSWERED_FOR_NS ago, so it is not asked again yet."""
        return self._git_unanswered_at is not None and self._clock() - self._git_unanswered_at < GIT_UNANSWERED_FOR_NS

    def _as_a_tool_drew_it(self, drawing: Path, text: bytes) -> bool:
        """Whether text, a drawing, a board or a page git holds as it is, is as a tool drew it: only while its mark holds
        (*DrawnMark*), since draw.io writes its top elements anew as a person saves, dropping the mark, and a person's
        committed edit stamped as a tool's in a new worktree was drawn over (cards c51ea64a8c6e, e2a3eca59432); a file of
        another kind, which no tool marks, as it is."""
        return suffix_of(drawing) not in MARKED_SUFFIXES or DrawnMark(text.decode("utf-8", errors="replace")).is_drawn_by_a_tool

    def let_go_of_deleted(self) -> list[Path]:
        """Let go of the stamp of each drawing deleted since the graph wrote it, so one a person makes in its place is
        not refused as a hand edit of it; answer those files. A synch calls it. A drawing changed by hand keeps its
        stamp, so it stays refused until a render of it is stamped (``stamp``): drawing over it would undo the words and
        the colours a person changed and bring back what they took off."""
        with self._guard:
            self._read_kept()
            gone = [file for file in self._stamps if not long_path(file).is_file()]
            for file in gone:
                self._hold(file, None)
                self._revision += 1
        return gone

    def first_compared(self, drawing: Path, text: str) -> bool:
        """Whether the drawing holding text is compared with what the model draws for the first time, so a drawing that
        differs from it is rendered once for each text it holds, not again for every edit (*DrawnAgain* ``claimed``)."""
        hashed = _hash_of_bytes(text.encode("utf-8"))
        with self._guard:
            if self._compared.get(whole_path(drawing)) == hashed:
                return False
            self._compared[whole_path(drawing)] = hashed
        return True

    def changed_past_its_layout(self, file: Path) -> bool:
        """Whether the file holds a change a person made past its layout, which a render saved over it would lose: words,
        colours, a link or ends a person gave an element a tool drew, or an element they took off (*DrawingMerge*
        ``is_by_hand``). Where a person moved an element and the elements they drew themselves are kept by every render,
        so they are no such change. One whose text as a tool last drew it is not kept, or that cannot be read, holds
        such a change, since nothing tells it does not (card e2a3eca59432)."""
        resolved = whole_path(file)
        if not self.holds_changes_by_hand(resolved):
            return False
        try:
            return self._by_hand_on(resolved).is_by_hand
        except FileChangedOutside:
            return True

    def cannot_tell(self, file: Path) -> bool:
        """Whether nothing tells if a person changed the file: it has no stamp, and git has not answered what the
        checkout holds as it is (``opened_on``), as when git did not answer in time. ``changed_by_hand`` counts such a
        file as changed, so a node edit's draw keeps off it; a render the person asked for goes on (card 31469da3fb10)."""
        resolved = whole_path(file)
        with self._guard:
            self._read_kept()
            if resolved not in self._stamps:
                self._stamp_unstamped()
            return resolved not in self._stamps and self._in_git is not None and self._in_git.is_there and long_path(resolved).is_file()


def _top_hashes(parts: Sequence[Any]) -> tuple[tuple[str, bytes], ...]:
    """parts, each a part of a model at its path, gathered in order by the part at the top of the model each is at or
    under, each gathering's hash with that top part's path."""
    gathered: list[tuple[str, list[Any]]] = []
    for part in parts:
        top = part.path.split("/", 1)[0]
        if not gathered or gathered[-1][0] != top:
            gathered.append((top, []))
        gathered[-1][1].append(part)
    return tuple((top, _hash_of(repr(tuple(held)))) for top, held in gathered)


def _hash_of(text: str) -> bytes:
    return _hash_of_bytes(text.encode("utf-8"))


def _hash_of_bytes(text: bytes) -> bytes:
    return hashlib.blake2b(text, digest_size=_HASH_BYTES).digest()


def _hash_on_disk(file: Path) -> bytes:
    """The hash ``_hash_of`` gives the file's text, taken of its bytes, so a file that is no UTF-8 text has one too."""
    return _hash_of_bytes(long_path(file).read_bytes())


def _read(file: Path) -> str:
    with open(long_path(file), encoding="utf-8", newline="") as opened:
        return opened.read()


def _lines_of(file: Path) -> list[str]:
    return _read(file).splitlines(keepends=True) if long_path(file).is_file() else []
