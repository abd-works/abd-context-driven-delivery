"""FilesWaiting. The files of a graph whose last text the change log keeps and the disk does not hold yet, such
as one another program holds open (card 9e638dacde0f)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from harness.git.git_facts import GitFolder
from harness.graph.edit_in_log import LOSSLESS, EditInLog, same_text, with_endings_of
from harness.graph.file_lines import long_path
from harness.graph.file_texts import WritesWaiting
from harness.graph.write_failures import FileWaits
from harness.markdown.format import Format
from harness.process.texts_waiting import TextsWaiting

if TYPE_CHECKING:
    from harness.graph.graph import Graph

# Why a file waits, as the log keeps it and the chat is told it, where it is not what the system said as it refused.
CHANGED_OUTSIDE = "it was changed outside this session, where the edit wrote too"
TAKEN_AWAY = "it was taken away outside this session"
_OTHER_BRANCH = "it was edited on the branch"
_WAYS_OUT = {CHANGED_OUTSIDE: "Put the edit's words in the file beside what was changed there, then call graph.synch.",
             TAKEN_AWAY: "Put the file back, then call graph.synch."}


class FilesWaiting(TextsWaiting, WritesWaiting):
    """The files of one graph that wait to be written with the last text the change log keeps for them: each read of such
    a file, for a screen, a check or the next edit, gets that text (``text_at``), so a file that waits stands in the way
    of nothing. The text is written once the system lets it, tried before each edit, as the graph opens and at
    ``graph.synch``, while the file holds a text the log knows: what somebody else wrote there is never written over.

    An edit made on another branch than the one checked out is written only while the edit's other files hold what it
    wrote there, as after ``git checkout -m``; else its file is read as the disk has it until that branch is back."""

    def __init__(self, graph: Graph) -> None:
        super().__init__()
        self.graph = graph
        # Each edit with the file of it that waits for the edit's branch, as last looked at (``tried``).
        self._away: set[tuple[str, str]] = set()
        self._git: tuple[Path, GitFolder | None] | None = None

    ## what the files are read and written as

    def text_of(self, path: Path) -> str | None:
        edits = self._waiting_at(path)
        return edits[-1].text_left(self._named(path)) if edits and long_path(path).is_file() else None

    def is_waiting(self, path: Path) -> bool:
        return bool(self._waiting_at(path))

    def wrote(self, path: Path) -> None:
        self.graph.changes.written(self._named(path), self._waiting_at(path))

    def may_write(self, path: Path) -> bool:
        now = text_on_disk(path)
        return now is None or not self._waiting_at(path) or any(same_text(now, each) for each in self._known(self._named(path)))

    def refused(self, path: Path, why: str) -> bool:
        edit, file = self.graph.changes.edit_made_here, self._named(path)
        if edit is None:
            return False
        before = [each.waits[file] for each in self._waiting_at(path)]
        self.graph.changes.waits(edit, file, why or (before[-1] if before else CHANGED_OUTSIDE))
        return True

    ## trying them, and what is told

    @property
    def failures(self) -> list[FileWaits]:
        """What is told of each file that waits: the change it waits with, and why."""
        return [self._failure(file, edits[-1]) for file, edits in self._files.items()]

    def tried(self) -> list[Path]:
        """Write each file that waits and can be written now; answer those whose text is another for the graph than it
        was, as one of an edit of another branch is once that branch is checked out or left."""
        if not self._holds_any:
            return []
        branch, changed = self.branch, []
        for file, edits in self._files.items():
            path, edit = self._on_disk(file), edits[-1]
            was_away, is_away = (edit.id, file) in self._away, self._is_away(edit, file, branch)
            (self._away.add if is_away else self._away.discard)((edit.id, file))
            why = f"{_OTHER_BRANCH} {edit.branch}, and {branch} is checked out" if is_away else self._written_or_why(path, file, edit)
            if why and why != edit.waits.get(file):
                self.graph.changes.waits(edit, file, why)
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
        way_out = _WAYS_OUT.get(why, "Close the program that has it open; nothing needs calling again.")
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


def text_on_disk(path: Path) -> str | None:
    """The text the file at path holds on disk; None for one that is not there."""
    try:
        return long_path(path).read_bytes().decode("utf-8", LOSSLESS)
    except FileNotFoundError:
        return None
