"""FilesWaiting. The files of a graph whose last text the change log keeps and the disk does not hold yet, such
as one another program holds open (card 9e638dacde0f)."""

from __future__ import annotations

import difflib
import os
import threading
import zlib
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from harness.git.git_facts import GitFolder
from harness.graph.edit_held import EditHeld
from harness.graph.edit_in_log import LOSSLESS, EditInLog, same_text, with_endings_of
from harness.graph.file_lines import bytes_on_disk, long_path
from harness.graph.file_texts import FilesNoted, WritesWaiting
from harness.graph.graph_manifest import hash_of
from harness.graph.join_checked import JoinChecked
from harness.graph.text_join import JoinedText
from harness.graph.write_failures import CodeFilesInConflict, FileWaits, OldNameLeft
from harness.markdown.format import Format
from harness.process.texts_waiting import TextsWaiting
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.change_log import NodeChange
    from harness.graph.graph import Graph

# Why a file waits, as the log keeps it and the chat is told it, where it is not what the system said as it refused.
_OUTSIDE = "it was changed outside this session"
_SAME_LINES = "where the edit wrote too"
# What a code file waits for that could be written, while another of its edit's cannot.
_TOGETHER = "it is written together with"
CHANGED_OUTSIDE = f"{_OUTSIDE}, {_SAME_LINES}"
TAKEN_AWAY = "it was taken away outside this session"
# What git starts the lines of a merge with that nobody settled yet.
_MERGE_MARK = "<<<<<<< "
_OTHER_BRANCH = "it was edited on the branch"
_WAYS_OUT = {_OUTSIDE: "Put the edit's words in the file beside what was changed there, then call graph.synch.",
             TAKEN_AWAY: "Put the file back, then call graph.synch.",
             _TOGETHER: "Settle that file, and this one is written with it; nothing needs doing here."}


class _TextToWrite(NamedTuple):
    """The text to write in a file that waits, or why it cannot be; joined, when it is one with what was written there
    outside, with the names an edit took away that those lines still say, each with their numbers."""

    text: str = ""
    why: str = ""
    joined: JoinedText | None = None
    names_left: dict[str, list[int]] = {}
    # Whether text is the file as somebody else wrote it, holding every edit it waited for already (*EditHeld*).
    held: bool = False


class FilesWaiting(TextsWaiting, WritesWaiting):
    """The files of one graph that wait to be written with the last text the change log keeps for them: each read of such
    a file, for a screen, a check or the next edit, gets that text (``text_at``), so a file that waits stands in the way
    of nothing. The text is written once the system lets it, tried before each edit, as the graph opens and at
    ``graph.synch``, while the file holds a text the log knows: what somebody else wrote there is never written over.

    A file changed outside this session since the graph read it is edited as the graph read it (``edited_as_read``), and
    the edit's text is then joined with the file's own, line by line (*JoinedText*): written when that text works
    (*JoinChecked*), else the file waits, its own words in it and the edit's on every screen. For that the text of each
    file the graph reads is kept, packed, from its read on.

    The code files one edit changes work together only, so they are written together: while the edit runs their new texts
    are held (``held_for_edit``), and as it is over every one is looked at before the first is written
    (``written_together``). While one waits for what was changed there outside, the others wait with it, and so do those
    of a later edit that shares one of them.

    An edit made on another branch than the one checked out is written only while the edit's other files hold what it
    wrote there, as after ``git checkout -m``; else its file is read as the disk has it until that branch is back."""

    def __init__(self, graph: Graph) -> None:
        super().__init__()
        self.graph = graph
        # Each edit with the file of it that waits for the edit's branch, as last looked at (``tried``).
        self._away: set[tuple[str, str]] = set()
        self._git: tuple[Path, GitFolder | None] | None = None
        # The bytes the graph read of each file, packed, by its path and their hash: those its nodes were made from, and
        # the last read since.
        self._read: dict[str, dict[str, bytes]] = {}
        # While an edit runs, the text it has of each file changed since the graph read it; and, while this thread opens
        # files beside those the graph holds, the text it holds of each one read, none for one as the disk has it.
        self._as_read: dict[str, str] = {}
        self._edited_as_read: list[str] = []
        self._opening = threading.local()

    ## what the files are read and written as

    def text_of(self, path: Path) -> str | None:
        if self._holds_any:
            with self.graph.changes.held_still():
                edits = self._waiting_at(path)
                if edits:
                    return edits[-1].text_left(self._named(path)) if long_path(path).is_file() else None
        if self._as_read and self.graph.changes.edit_made_here is not None and (text := self._as_read.get(self._named(path))) is not None:
            return text
        held = getattr(self._opening, "held", None)
        if held is None or _by_path(path) not in self._read:
            return None
        if _by_path(path) not in held:
            # Named before it is looked at, since looking hashes the file, which asks for its text here again.
            held[_by_path(path)] = None
            opening = self._opening.graph
            if opening.manifest is not None and opening.manifest.file_key.changed_among([path]):
                held[_by_path(path)] = self._text_read(path, None, opening)
        return held[_by_path(path)]

    @contextmanager
    def opened_beside(self, opening: Graph) -> Iterator[None]:
        """Have each read this thread makes while the block runs get a file opening holds as opening holds it, though it
        changed since, such as the story map that says whose scenarios a file has: read as it is now, a story renamed
        there outside would stand on the graph twice, once by each name. opening is the graph that reads, whose manifest
        says what it holds: a whole check's graph shares the files waiting of the graph beside it, and judged by that
        one's manifest a file the check had just read again was given as it read before, so a file mended by hand was
        reported as not parsing still."""
        self._opening.held, self._opening.graph = {}, opening
        try:
            yield
        finally:
            self._opening.held, self._opening.graph = None, None

    def is_waiting(self, path: Path) -> bool:
        return bool(self._waiting_at(path)) or self._named(path) in self._as_read

    def was_read(self, path: Path, data: bytes) -> None:
        held, hashed = self._read.get(_by_path(path), {}), hash_of(data)
        if hashed not in held:
            stands_on = self._hash_held(path)
            self._read[_by_path(path)] = {**{each: packed for each, packed in held.items() if each == stands_on}, hashed: zlib.compress(data, 1)}

    def edited_as_read(self, path: Path, kept: str | None) -> bool:
        if self.graph.changes.edit_made_here is None or self.is_waiting(path) or not long_path(path).is_file() or Format.from_extension(path.suffix).is_drawing_board_or_page:
            return False
        text = self._text_read(path, kept)
        if text is None:
            return False
        self._as_read[self._named(path)] = text
        self._edited_as_read.append(self._named(path))
        return True

    def edit_over(self) -> list[Path]:
        """Have each file the edit read as the graph read it be read as it is on disk again; answer those the graph is
        to read so: the ones the edit did not write, or was taken back in."""
        files, self._edited_as_read, self._as_read = self._edited_as_read, [], {}
        return [path for path in map(self._on_disk, files) if not self.is_waiting(path)]

    def wrote(self, path: Path) -> None:
        self._as_read.pop(self._named(path), None)
        self.graph.changes.written(self._named(path), self._waiting_at(path))

    def may_write(self, path: Path) -> bool:
        now, file = text_on_disk(path), self._named(path)
        if file in self._as_read:
            return now is None or same_text(now, self._as_read[file])
        return now is None or not self._waiting_at(path) or any(same_text(now, each) for each in self._known(file))

    def held_for_edit(self, path: Path) -> bool:
        edit, file = self.graph.changes.edit_made_here, self._named(path)
        if edit is None or not _is_code(file):
            return False
        self._as_read.pop(file, None)
        if file not in edit.waits:
            edit.held.add(file)
        return True

    def is_unwritten(self, path: Path) -> bool:
        edit, file = self.graph.changes.edit_made_here, self._named(path)
        return edit is not None and (file in edit.held or file in edit.waits)

    def unwritten_put_back(self, path: Path) -> None:
        edit, file = self.graph.changes.edit_made_here, self._named(path)
        writes = [write for write in edit.writes if write.file == file]
        if same_text(writes[0].before, writes[-1].after):
            self._as_read.pop(file, None)
            self.graph.changes.written(file, [edit])

    def written_together(self, noted: FilesNoted | None = None) -> None:
        """Write each code file held for the edit running now, when each can be; else have all of them wait until the
        edit is answered, when those changed outside are joined (``joined_since``). With noted, what the edit did to each
        file, an edit that cannot be written whole fails here, to be taken back: one the system refuses a file, and one
        that makes, moves or takes away code files while another is in conflict (*CodeFilesInConflict*)."""
        edit = self.graph.changes.edit_made_here
        if edit is None:
            return
        if noted is not None and any(_is_code(path.name) for path in noted.made_or_taken_away):
            whys = {file: why for file in {*edit.held, *edit.waits} if _is_code(file) and (why := self._text_or_why(file, self._files[file]).why)}
            if whys:
                raise CodeFilesInConflict(whys)
        held = sorted(edit.held)
        texts = {file: self._text_or_why(file, self._files[file]) for file in held}
        held_back = self._held_back(texts)
        if held_back.keys() & texts or any(each.joined is not None for each in texts.values()):
            for file in held:
                self.graph.changes.waits(edit, file, texts[file].why or f"{_TOGETHER} {held_back.get(file, '')}")
            return
        for file, each in texts.items():
            try:
                self.graph.file_texts.write_for_edit(self._on_disk(file), each.text)
            except OSError as refused:
                if noted is not None:
                    raise
                self.graph.changes.waits(edit, file, refused.strerror or str(refused))

    def refused(self, path: Path, why: str) -> bool:
        edit, file = self.graph.changes.edit_made_here, self._named(path)
        if edit is None:
            return False
        self._as_read.pop(file, None)
        before = [each.waits[file] for each in self._waiting_at(path) if file in each.waits]
        self.graph.changes.waits(edit, file, why or (before[-1] if before else CHANGED_OUTSIDE))
        return True

    ## trying them, and what is told

    @property
    def failures(self) -> list[FileWaits]:
        """What is told of each file that waits: the change it waits with, and why."""
        return [self._failure(file, edits[-1]) for file, edits in self._files.items()]

    def changes_in(self, format: str) -> list[NodeChange]:
        """Each change a file of format waits to be written with, once, in the order made: the log passed them, but the
        file on disk holds none of them yet."""
        waiting = {change.position: change for file, edits in self._files.items() if Format.from_extension(Path(file).suffix).name == format for edit in edits for change in edit.changes}
        return [waiting[position] for position in sorted(waiting)]

    def joined_since(self, edit: EditInLog) -> list[Path]:
        """Write each file edit changed that was changed outside too, where the two texts join; answer those files. One
        that waits on for edit alone is told with the edit's others (``tell_those_of``), so not here too."""
        files = [file for file, why in edit.waits.items() if why == CHANGED_OUTSIDE or why.startswith(_TOGETHER)]
        return self.tried(files, told_later=[edit]) if files else []

    def tried(self, files: list[str] | None = None, told_later: list[EditInLog] | None = None) -> list[Path]:
        """Write each file that waits, or each of files, that can be written now; answer those whose text is another for
        the graph than it was: one joined with what was written there outside, and one of an edit of another branch once
        that branch is checked out or left. Tell the chat of each that waits for another reason than before, but not of
        one that waits for the edits told_later alone."""
        if not self._holds_any:
            return []
        branch, changed, told = self.branch, [], []
        texts: dict[str, _TextToWrite] = {}
        waiting = {file: edits for file, edits in self._files.items() if files is None or file in files}
        for file, edits in waiting.items():
            edit = edits[-1]
            was_away, is_away = (edit.id, file) in self._away, self._is_away(edit, file, branch)
            (self._away.add if is_away else self._away.discard)((edit.id, file))
            texts[file] = _TextToWrite(why=f"{_OTHER_BRANCH} {edit.branch}, and {branch} is checked out") if is_away else self._text_or_why(file, edits)
            if was_away != is_away:
                self.graph.file_texts.forget(self._on_disk(file))
                changed.append(self._on_disk(file))
        held_back = self._held_back(texts)
        for file, edits in waiting.items():
            path, edit, text = self._on_disk(file), edits[-1], texts[file]
            why = text.why or (f"{_TOGETHER} {held_back[file]}" if file in held_back else self._written_or_why(path, text, edits))
            if not why and (text.joined is not None or text.held):
                changed.append(path)
            before = edit.waits.get(file, "")
            if why and why != before:
                self.graph.changes.waits(edit, file, why)
                # One that waits for what was changed outside is told once, whatever keeps the two from being joined now;
                # one that waits for another file of its edit is told with that one.
                if edits != told_later and not (why.startswith(_OUTSIDE) and before.startswith(_OUTSIDE)) and not why.startswith(_TOGETHER):
                    told.append((file, edit))
        for file, edit in told:
            self._tell(file, edit)
        return list(dict.fromkeys(changed))

    def _held_back(self, texts: dict[str, _TextToWrite]) -> dict[str, str]:
        """Each code file that waits while one of its edits', or one of another edit's that shares a file with that one, waits
        for somebody to settle it, with that file: as texts says of those just looked at, else as the log does."""
        waiting = {file: edits for file, edits in self._files.items() if _is_code(file)}
        whys = {file: texts[file].why if file in texts else edits[-1].waits.get(file, "") for file, edits in waiting.items()}
        back = {file: file for file, why in whys.items() if why.startswith(_OUTSIDE) or why == TAKEN_AWAY}
        groups = {edit.id: sorted(file for file in waiting if edit in waiting[file]) for edits in waiting.values() for edit in edits} if back else {}
        grown = True
        while grown:
            grown = False
            for group in groups.values():
                cause, left = next((back[file] for file in group if file in back), None), [file for file in group if file not in back]
                if cause is not None and left:
                    back.update(dict.fromkeys(left, cause))
                    grown = True
        return back

    def tell_those_of(self, edit: EditInLog) -> None:
        """Tell the chat each file that waits since edit, and waited for nothing before it; those that wait for another code
        file only with that one, or once when that one waited before."""
        new = {file: edit.waits[file] for file, edits in self._files.items() if edits == [edit]}
        together = [file for file, why in new.items() if why.startswith(_TOGETHER)]
        alone = [file for file in new if file not in together]
        told_with = [file for file in alone if any(new[each] == f"{_TOGETHER} {file}" for each in together)]
        for file in alone + ([] if told_with else together[:1]):
            self._tell(file, edit)

    def not_written_of(self, edit: EditInLog) -> list[str]:
        """Each file edit changed that is not written yet, in one line with why and what ends the wait, as the edit's own
        answer says it: also one the chat was told of before, since a caller who runs the code must know it is not there."""
        return [f"{file} is not written yet: {why.rstrip(".")}. {self._failure(file, edit).way_out}" for file, why in sorted(edit.waits.items()) if edit in self._files.get(file, ())]

    @property
    def branch(self) -> str:
        """The branch checked out where the graph's folder is; empty for a folder in no checkout."""
        folder = whole_path(self.graph.scope.folder or ".")
        if self._git is None or self._git[0] != folder:
            top = next((each for each in (folder, *folder.parents) if (each / ".git").exists()), None)
            self._git = folder, GitFolder(top) if top is not None else None
        git = self._git[1]
        return git.head_branch() if git is not None else ""

    def _text_or_why(self, file: str, edits: list[EditInLog]) -> _TextToWrite:
        """The text to write in file for edits, those it waits for: the one the last of them left, while the file holds a
        text the log knows, else what it holds joined with what they changed in it; or why there is none: the two changed
        the same lines, or the text they give does not work."""
        path = self._on_disk(file)
        now, text, known = text_on_disk(path), edits[-1].text_left(file), self._known(file)
        if now is None or text is None:
            return _TextToWrite(why=TAKEN_AWAY)
        if any(same_text(now, each) for each in known):
            return _TextToWrite(text if now in known else with_endings_of(text, now))
        beginning = next(write.before for write in edits[0].writes if write.file == file)
        joined, why_not = joined_or_why(path, beginning, text, now)
        if joined is None and edits_held(edits, file, now):
            # Somebody wrote the edits there by hand, with their own words beside them: the file waits no more, as it is,
            # and nobody is told (card 7f62f1f11f3e, GitHub #275). One that changed the lines beside an edit conflicts
            # with it, and is told as a conflict (*EditHeld*, card 48021480a0cb).
            return _TextToWrite(now, held=True)
        if joined is None:
            return _TextToWrite(why=f"{_OUTSIDE}, {why_not}")
        return _TextToWrite(with_endings_of(joined.text, now), joined=joined, names_left=joined.names_left(beginning, text))

    def _written_or_why(self, path: Path, text: _TextToWrite, edits: list[EditInLog]) -> str:
        """Write text at path for edits; empty once the file holds it, else why the system refuses it."""
        try:
            self.graph.file_texts.write_waiting(path, text.text)
        except OSError as refused:
            return refused.strerror or str(refused)
        self._tell_names_left(path, edits, text.names_left)
        return ""

    def _tell_names_left(self, path: Path, edits: list[EditInLog], left: dict[str, list[int]]) -> None:
        """Tell the lines of the code file at path, written outside, that still say a name one of edits took away."""
        renamed = next((change for edit in reversed(edits) for change in edit.changes if change.operation.startswith("rename")), None)
        written = Format.from_extension(path.suffix)
        if left and renamed is not None and written.is_code:
            said = "; ".join(f"line{'s' if len(lines) > 1 else ''} {', '.join(map(str, lines))} still {'say' if len(lines) > 1 else 'says'} {name}" for name, lines in sorted(left.items()))
            self.graph.failures_told.failed(OldNameLeft(renamed, written.name, str(path), said))

    def _text_read(self, path: Path, kept: str | None, graph: Graph | None = None) -> str | None:
        """The text the nodes of graph, else of this one, were made from: the one kept of the file or the one read,
        whichever that graph's manifest says it holds; None when neither is."""
        hashed = self._hash_held(path, graph)
        if not hashed:
            return None
        if kept is not None and hash_of(kept.encode("utf-8", LOSSLESS)) == hashed:
            return kept
        packed = self._read.get(_by_path(path), {}).get(hashed)
        return zlib.decompress(packed).decode("utf-8", LOSSLESS) if packed is not None else None

    def _hash_held(self, path: Path, graph: Graph | None = None) -> str:
        """The hash of the text the nodes of graph, else of this one, of the file at path were made from, as that
        graph's manifest keeps it."""
        manifest = (graph or self.graph).manifest
        state = manifest.file_key.state_of(manifest.file_key.name_of(path)) if manifest is not None else None
        return state.content_hash if state is not None else ""

    def _known(self, file: str) -> list[str | None]:
        """Each text the log keeps for file: those each edit it waits for found there, and left."""
        return [text for edit in self._files.get(file, ()) for write in edit.writes if write.file == file for text in (write.before, write.after)]

    def _is_away(self, edit: EditInLog, file: str, branch: str) -> bool:
        if edit.branch == branch:
            return False
        others = {write.file for write in edit.writes} - {file, *edit.waits}
        return not all(edit.leaves(each, text_on_disk(self._on_disk(each))) for each in others)

    def _tell(self, file: str, edit: EditInLog) -> None:
        self.graph.failures_told.failed(self._failure(file, edit))

    def _failure(self, file: str, edit: EditInLog) -> FileWaits:
        why = edit.waits.get(file, "")
        told = (edit.changes[-1] if edit.changes else None, Format.from_extension(Path(file).suffix).name, str(self._on_disk(file)), why)
        if why.startswith(_OTHER_BRANCH):
            return FileWaits(*told, "Nothing needs calling again.", "It is read as it is on disk until that branch is back, and written there then")
        way_out = _WAYS_OUT.get(next((each for each in (_OUTSIDE, _TOGETHER) if why.startswith(each)), why), "Close the program that has it open; nothing needs calling again.")
        by_hand = self._changed_by_hand(file, edit) if why.startswith(_OUTSIDE) else ""
        way_out = f"{_undoing(way_out, edit)} The hand edit:\n{by_hand}" if by_hand else _undoing(way_out, edit)
        gone = self._node_gone(file, edit) if by_hand else ""
        with_it = sorted({each for each, edits in self._files.items() for one in edits if one.waits.get(each) == f"{_TOGETHER} {file}"})
        if with_it:
            return FileWaits(*told, way_out, f"{FileWaits.read_as}. These code files are written together with it, and say what they said before the edit until then: {', '.join(with_it)}", by_hand, gone)
        return FileWaits(*told, way_out, hand_edit=by_hand, node_gone=gone)

    def _node_gone(self, file: str, edit: EditInLog) -> str:
        """The name of the node of edit's last change when file is that node's own file and the hand edit changed the
        lines the edit took out of it, as a story renamed there by hand: the lines are found by the file's text, not the
        node's name, which a longer name given by hand may still hold. Empty for any other file or hand edit."""
        change = edit.changes[-1] if edit.changes else None
        if change is None or self._on_disk(file) != whole_path(os.path.normpath(self.graph.file_on_disk(change))):
            return ""
        now = text_on_disk(self._on_disk(file))
        taken = {line for write in edit.writes if write.file == file and write.before is not None for line in set(write.before.splitlines()) - set((write.after or "").splitlines())}
        if now is None or not taken or not taken - set(now.splitlines()):
            return ""
        return change.node_name or change.node_path

    def _changed_by_hand(self, file: str, edit: EditInLog) -> str:
        """What was changed by hand in file since the graph read it, as a unified difference from the text the first edit
        it waits for found there to the text on disk now; empty when either is not known."""
        first = next(iter(self._files.get(file, ())), edit)
        found, now = next((write.before for write in first.writes if write.file == file), None), text_on_disk(self._on_disk(file))
        if found is None or now is None:
            return ""
        return "".join(difflib.unified_diff(found.splitlines(keepends=True), now.splitlines(keepends=True), fromfile=f"{file} (read)", tofile=f"{file} (now)"))

    ## the files as the log names them

    @property
    def _holds_any(self) -> bool:
        log = self.graph.change_log_opened
        return log is not None and log.holds_files_waiting

    @property
    def _files(self) -> dict[str, list[EditInLog]]:
        return self.graph.changes.files_waiting if self._holds_any else {}

    def _waiting_at(self, path: Path) -> list[EditInLog]:
        """The edits the file at path waits for, the last made last, but those of another branch."""
        if not self._holds_any:
            return []
        file = self._named(path)
        return [edit for edit in self.graph.changes.waiting_at(file) if (edit.id, file) not in self._away]

    def _named(self, path: Path) -> str:
        return self.graph.file_in_log(whole_path(path))

    def _on_disk(self, file: str) -> Path:
        return whole_path(os.path.normpath(Path(self.graph.scope.folder) / file))


def _is_code(file: str) -> bool:
    return Format.from_extension(Path(file).suffix).is_code


def _undoing(way_out: str, edit: EditInLog) -> str:
    return f"{way_out} To undo the edit in every file instead, call graph.discard with position={edit.changes[-1].position}." if edit.changes else way_out


def _by_path(path: Path) -> str:
    return os.path.normcase(os.path.abspath(path))


def joined_or_why(path: Path, beginning: str | None, tools: str | None, now: str | None) -> tuple[JoinedText | None, str]:
    """What changed from beginning to now, the text the file at path holds, joined with what changed from it to tools;
    else none, with why the two do not join."""
    if beginning is None or tools is None or now is None or any(line.startswith(_MERGE_MARK) for line in now.splitlines()):
        return None, _SAME_LINES
    joined = JoinedText.of(beginning, tools, now)
    if joined is None:
        return None, _SAME_LINES
    why_not = JoinChecked(path, joined).why_not
    return (None, f"and {why_not}") if why_not else (joined, "")


def is_held_by_a_hand(why: str) -> bool:
    """Whether why, what a file waits for, is what somebody else wrote there outside the session, or took away."""
    return why.startswith(_OUTSIDE) or why == TAKEN_AWAY


def edits_held(edits: list[EditInLog], file: str, now: str) -> bool:
    """Whether now, the text of file, holds what edits, made one after another, wrote there: held together, from the text
    before the first to the text the last left, since a later edit may reword a line an earlier one put in (*EditHeld*)."""
    writes = [write for edit in edits for write in edit.writes if write.file == file]
    return bool(writes) and EditHeld(writes[0].before, writes[-1].after, file).is_in(now)


def waits_with(why: str, file: str) -> bool:
    """Whether why, what a file waits for, is file, a code file written together with it."""
    return why == f"{_TOGETHER} {file}"


def text_on_disk(path: Path) -> str | None:
    """The text the file at path holds on disk; None for one that is not there."""
    try:
        return bytes_on_disk(path).decode("utf-8", LOSSLESS)
    except FileNotFoundError:
        return None
