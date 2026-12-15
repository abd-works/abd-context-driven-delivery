"""FilesWaiting. The files of a graph whose last text the change log keeps and the disk does not hold yet, such
as one another program holds open (card 9e638dacde0f)."""

from __future__ import annotations

import os
import threading
import zlib
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

from harness.git.git_facts import GitFolder
from harness.graph.edit_in_log import LOSSLESS, EditInLog, same_text, with_endings_of
from harness.graph.file_lines import long_path
from harness.graph.file_texts import WritesWaiting
from harness.graph.graph_manifest import hash_of
from harness.graph.join_checked import JoinChecked
from harness.graph.text_join import JoinedText
from harness.graph.write_failures import FileWaits, OldNameLeft
from harness.markdown.format import Format
from harness.process.texts_waiting import TextsWaiting

if TYPE_CHECKING:
    from harness.graph.graph import Graph

# Why a file waits, as the log keeps it and the chat is told it, where it is not what the system said as it refused.
_OUTSIDE = "it was changed outside this session"
_SAME_LINES = "where the edit wrote too"
CHANGED_OUTSIDE = f"{_OUTSIDE}, {_SAME_LINES}"
TAKEN_AWAY = "it was taken away outside this session"
# What git starts the lines of a merge with that nobody settled yet.
_MERGE_MARK = "<<<<<<< "
_OTHER_BRANCH = "it was edited on the branch"
_WAYS_OUT = {_OUTSIDE: "Put the edit's words in the file beside what was changed there, then call graph.synch.",
             TAKEN_AWAY: "Put the file back, then call graph.synch."}


class FilesWaiting(TextsWaiting, WritesWaiting):
    """The files of one graph that wait to be written with the last text the change log keeps for them: each read of such
    a file, for a screen, a check or the next edit, gets that text (``text_at``), so a file that waits stands in the way
    of nothing. The text is written once the system lets it, tried before each edit, as the graph opens and at
    ``graph.synch``, while the file holds a text the log knows: what somebody else wrote there is never written over.

    A file changed outside this session since the graph read it is edited as the graph read it (``edited_as_read``), and
    the edit's text is then joined with the file's own, line by line (*JoinedText*): written when that text works
    (*JoinChecked*), else the file waits, its own words in it and the edit's on every screen. For that the text of each
    file the graph reads is kept, packed, from its read on.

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
            if self.graph.manifest is not None and self.graph.manifest.file_key.changed_among([path]):
                held[_by_path(path)] = self._text_read(path, None)
        return held[_by_path(path)]

    @contextmanager
    def opened_beside(self) -> Iterator[None]:
        """Have each read this thread makes while the block runs get a file the graph holds as the graph holds it, though
        it changed since, such as the story map that says whose scenarios a file has: read as it is now, a story renamed
        there outside would stand on the graph twice, once by each name."""
        self._opening.held = {}
        try:
            yield
        finally:
            self._opening.held = None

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

    def refused(self, path: Path, why: str) -> bool:
        edit, file = self.graph.changes.edit_made_here, self._named(path)
        if edit is None:
            return False
        self._as_read.pop(file, None)
        before = [each.waits[file] for each in self._waiting_at(path)]
        self.graph.changes.waits(edit, file, why or (before[-1] if before else CHANGED_OUTSIDE))
        return True

    ## trying them, and what is told

    @property
    def failures(self) -> list[FileWaits]:
        """What is told of each file that waits: the change it waits with, and why."""
        return [self._failure(file, edits[-1]) for file, edits in self._files.items()]

    def joined_since(self, edit: EditInLog) -> list[Path]:
        """Write each file edit changed that was changed outside too, where the two texts join; answer those files."""
        files = [file for file, why in edit.waits.items() if why == CHANGED_OUTSIDE]
        return self.tried(files) if files else []

    def tried(self, files: list[str] | None = None) -> list[Path]:
        """Write each file that waits, or each of files, that can be written now; answer those whose text is another for
        the graph than it was: one joined with what was written there outside, and one of an edit of another branch once
        that branch is checked out or left."""
        if not self._holds_any:
            return []
        branch, changed = self.branch, []
        for file, edits in self._files.items():
            if files is not None and file not in files:
                continue
            path, edit = self._on_disk(file), edits[-1]
            was_away, is_away = (edit.id, file) in self._away, self._is_away(edit, file, branch)
            (self._away.add if is_away else self._away.discard)((edit.id, file))
            why = f"{_OTHER_BRANCH} {edit.branch}, and {branch} is checked out" if is_away else self._written_or_why(path, file, edit)
            if why == CHANGED_OUTSIDE:
                why = self._joined_or_why(path, file, edits)
                if not why:
                    changed.append(path)
                    continue
            before = edit.waits.get(file, "")
            if why and why != before:
                self.graph.changes.waits(edit, file, why)
                # One that waits for what was changed outside is told once, whatever keeps the two from being joined now.
                if not (why.startswith(_OUTSIDE) and before.startswith(_OUTSIDE)):
                    self._tell(file, edit)
            if was_away != is_away:
                self.graph.file_texts.forget(path)
                changed.append(path)
        return changed

    def tell_those_of(self, edit: EditInLog) -> None:
        """Tell the chat each file that waits since edit, and waited for nothing before it."""
        for file, edits in self._files.items():
            if edits == [edit]:
                self._tell(file, edit)

    @property
    def branch(self) -> str:
        """The branch checked out where the graph's folder is; empty for a folder in no checkout."""
        folder = Path(self.graph.scope.folder or ".").resolve()
        if self._git is None or self._git[0] != folder:
            top = next((each for each in (folder, *folder.parents) if (each / ".git").exists()), None)
            self._git = folder, GitFolder(top) if top is not None else None
        git = self._git[1]
        return git.head_branch() if git is not None else ""

    def _written_or_why(self, path: Path, file: str, edit: EditInLog) -> str:
        """Write the file at path with the text edit left for it; empty once the file holds it, else why it does not."""
        now, text, known = text_on_disk(path), edit.text_left(file), self._known(file)
        if now is None or text is None:
            return TAKEN_AWAY
        if not any(same_text(now, each) for each in known):
            return CHANGED_OUTSIDE
        try:
            self.graph.file_texts.write_waiting(path, text if now in known else with_endings_of(text, now))
        except OSError as refused:
            return refused.strerror or str(refused)
        return ""

    def _joined_or_why(self, path: Path, file: str, edits: list[EditInLog]) -> str:
        """Write the file at path with what it holds and what edits, those it waits for, changed in it, joined; empty
        once that is done, else why it is not: the two changed the same lines, or the text they give does not work."""
        now, tools = text_on_disk(path), edits[-1].text_left(file)
        beginning = next(write.before for write in edits[0].writes if write.file == file)
        joined, why_not = joined_or_why(path, beginning, tools, now)
        if joined is None:
            return f"{_OUTSIDE}, {why_not}"
        try:
            self.graph.file_texts.write_waiting(path, with_endings_of(joined.text, now))
        except OSError as refused:
            return refused.strerror or str(refused)
        self._tell_names_left(path, edits, joined.names_left(beginning, tools))
        return ""

    def _tell_names_left(self, path: Path, edits: list[EditInLog], left: dict[str, list[int]]) -> None:
        """Tell the lines of the code file at path, written outside, that still say a name one of edits took away."""
        renamed = next((change for edit in reversed(edits) for change in edit.changes if change.operation.startswith("rename")), None)
        written = Format.from_extension(path.suffix)
        if left and renamed is not None and written.is_code:
            said = "; ".join(f"line{'s' if len(lines) > 1 else ''} {', '.join(map(str, lines))} still {'say' if len(lines) > 1 else 'says'} {name}" for name, lines in sorted(left.items()))
            self.graph.failures_told.failed(OldNameLeft(renamed, written.name, str(path), said))

    def _text_read(self, path: Path, kept: str | None) -> str | None:
        """The text the graph's nodes were made from: the one kept of the file or the one read, whichever the graph's
        manifest says it holds; None when neither is."""
        hashed = self._hash_held(path)
        if not hashed:
            return None
        if kept is not None and hash_of(kept.encode("utf-8", LOSSLESS)) == hashed:
            return kept
        packed = self._read.get(_by_path(path), {}).get(hashed)
        return zlib.decompress(packed).decode("utf-8", LOSSLESS) if packed is not None else None

    def _hash_held(self, path: Path) -> str:
        """The hash of the text the graph's nodes of the file at path were made from, as its manifest keeps it."""
        manifest = self.graph.manifest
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
        way_out = _WAYS_OUT.get(_OUTSIDE if why.startswith(_OUTSIDE) else why, "Close the program that has it open; nothing needs calling again.")
        return FileWaits(*told, f"{way_out} To undo the edit in every file instead, call graph.discard with position={edit.changes[-1].position}." if edit.changes else way_out)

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
        return [edit for edit in self._files.get(file, ()) if (edit.id, file) not in self._away]

    def _named(self, path: Path) -> str:
        return self.graph.file_in_log(Path(path).resolve())

    def _on_disk(self, file: str) -> Path:
        return Path(os.path.normpath(Path(self.graph.scope.folder) / file)).resolve()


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


def text_on_disk(path: Path) -> str | None:
    """The text the file at path holds on disk; None for one that is not there."""
    try:
        return long_path(path).read_bytes().decode("utf-8", LOSSLESS)
    except FileNotFoundError:
        return None
