"""EditsLeftHalfway. The edits a cdd server was killed in the middle of, taken back as the next one opens the graph."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.file_texts import FileChangedOutside, FileTexts
from harness.process.file_swap import FileSwap
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.edit_in_log import EditInLog
    from harness.graph.graph import Graph


class EditsLeftHalfway:
    """The edits a graph's change log holds that no line says were answered, whose server was killed: each is taken back
    as a graph opens, before it reads a file, since nobody was told it was made. An edit another running process makes in
    the same log is left to it (``ChangeLog.left_halfway``)."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph

    def taken_back(self) -> list[Path]:
        """Have each file of each such edit hold what it did before it, the last edit first, and take its changes out of
        the log; answer those files. A file another hand changed since is left as it is and named to the chat that asked
        for the edit, or in the server's log: nothing here keeps a server from starting. Changes a synch was writing as
        its server was killed wait in the log as before it, so nobody is told of those but for a file left."""
        files: list[Path] = []
        log = self._graph.changes
        for edit in log.left_halfway:
            files.extend(self._on_disk(file) for file, _ in edit.files)
            # What is put back is an edit of its own, so a server killed in the middle of that puts the rest back too, and
            # a file the system will not write waits to be put back.
            with log.edit_whole(edit.chat, edit.branch):
                left = self._files_taken_back(edit)
            log.taken_back(edit)
            if edit.positions or edit.undoes is not None or left:
                self._graph.failures_told.taken_back(self._said(edit, left), edit.chat)
        return files

    def _files_taken_back(self, edit: EditInLog) -> dict[Path, str]:
        left = {}
        for file, writes in edit.files:
            path, made = self._on_disk(file), next((each.folder_made for each in writes if each.folder_made), "")
            # Killed as it swapped the file in, the server left the text staged beside it, which would keep a folder the
            # edit made.
            FileSwap(path).clear_left_behind()
            texts = [text for write in writes for text in (write.before, write.after)]
            if holds := holds_still(self._graph.file_texts, path, writes[0].before, texts, self._on_disk(made) if made else None):
                left[path] = holds
        return left

    def _on_disk(self, file: str) -> Path:
        return whole_path(os.path.normpath(Path(self._graph.scope.folder) / file))

    def _said(self, edit: EditInLog, left: dict[Path, str]) -> str:
        files = ", ".join(sorted(file for file, _ in edit.files))
        making = f"discarding change {', '.join(map(str, edit.undoes[1]))}, so it was not discarded" if edit.undoes is not None else "an edit, so the edit was not made"
        said = f"The cdd server ended in the middle of {making}: {files or 'no file'} {'are' if ', ' in files else 'is'} as before it"
        return f"{said}, but for these, which could not be put back, so look at each: {each_held(left)}" if left else said


def holds_still(texts: FileTexts, path: Path, before: str | None, wrote: list[str | None], folder_made: Path | None) -> str:
    """Put back the file at path (``FileTexts.put_back``); what it holds still when it could not be, else empty."""
    try:
        texts.put_back(path, before, wrote, folder_made)
    except FileChangedOutside:
        return "holds what another hand wrote there since the edit wrote it"
    except (OSError, ValueError) as refused:
        return f"still holds what the edit wrote: {refused}"
    return ""


def each_held(files: dict[Path, str]) -> str:
    """Each of files with what it holds, as a person is told it."""
    return "; ".join(f"{path} {holds}" for path, holds in files.items())
