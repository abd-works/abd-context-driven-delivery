"""EditsLeftHalfway. The edits a cdd server was killed in the middle of, settled as the next one opens the graph: kept
when every file holds what it wrote, finished from the change log when some file does not yet, refused when a hand
changed one since, and taken back when it is a discard or kept no change (GitHub #303)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.edit_in_log import same_text
from harness.graph.file_texts import FileChangedOutside, FileTexts
from harness.graph.files_waiting import text_on_disk
from harness.process.file_swap import FileSwap
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.edit_in_log import EditInLog, FileWrite
    from harness.graph.graph import Graph

# What a file of an edit left halfway holds, as the chat is told it.
_HOLDS = "holds the edit"
_NOT_REACHED = "the edit never reached it"
_HAND = "another hand changed it"


class EditsLeftHalfway:
    """The edits a graph's change log holds that no line says were answered, whose server was killed, each settled as a
    graph opens, before it reads a file. One whose every file holds what it wrote is kept as the files hold it, since a
    person may have read or committed them already. One that made a change and reached only some of its files is
    finished from the change log: answered with its changes kept, each format whose files hold it already taking them,
    so the replay as the graph is read writes them in every other format, once (``Graph.replayed_from_log``); no file is
    put back, even for a moment, so a server killed again meanwhile loses nothing. One a hand changed a file of since is
    left as every file holds it, out of the log. A discard, an edit that kept no change, and one that takes a file away,
    as a folder move does, are taken back, since nobody was told they were made. An edit another running process makes in the same log is left to it
    (``ChangeLog.left_halfway``)."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        self._finished = False

    @property
    def finished_any(self) -> bool:
        """Whether settled left an edit to be finished from the change log, which the graph's replay writes."""
        return self._finished

    def settled(self) -> list[Path]:
        """Settle each such edit, the last edit first, and answer the files it wrote, for the graph to read as they are.
        An edit, but for a discard, whose every file holds what it wrote last is kept in its files, and the chat that
        asked for it is told so; one that made a change and takes no file away is finished from the log, or refused when
        a hand changed one of its files, each told to that chat. Any other has each file hold what it did before it; a file another hand changed
        since is left as it is and named to that chat, or in the server's log: nothing here keeps a server from starting.
        Changes a synch was writing as its server was killed wait in the log as before it, so nobody is told of those but
        for a file left."""
        files: list[Path] = []
        log = self._graph.changes
        for edit in log.left_halfway:
            files.extend(self._on_disk(file) for file, _ in edit.files)
            if self._is_written_whole(edit):
                self._kept(edit)
                continue
            if edit.undoes is None and edit.changes and not _takes_a_file_away(edit):
                self._settled_forward(edit)
                continue
            # What is put back is an edit of its own, so a server killed in the middle of that puts the rest back too, and
            # a file the system will not write waits to be put back.
            with log.edit_whole(edit.chat, edit.branch):
                left = self._files_taken_back(edit)
            log.taken_back(edit)
            if edit.positions or edit.undoes is not None or left:
                self._graph.failures_told.taken_back(self._said(edit, left), edit.chat)
        return files

    def _settled_forward(self, edit: EditInLog) -> None:
        """Finish edit from the change log (``_finished_from_log``), or, when a hand changed a file of it since, leave every
        file as it is and take its changes out of the log (``_refused``)."""
        for file, _ in edit.files:
            # Killed as it swapped the file in, the server left the text staged beside it, never swapped in.
            FileSwap(self._on_disk(file)).clear_left_behind()
        held = {file: self._held_in(file, writes) for file, writes in edit.files}
        if _HAND in held.values():
            self._refused(edit, held)
        else:
            self._finished_from_log(edit, held)

    def _held_in(self, file: str, writes: list[FileWrite]) -> str:
        """What file holds of the edit that made writes: the edit, its text before the edit, or what another hand wrote."""
        text = text_on_disk(self._on_disk(file))
        if same_text(text, writes[-1].after):
            return _HOLDS
        if any(same_text(text, each.before) for each in writes):
            return _NOT_REACHED
        return _HAND

    def _finished_from_log(self, edit: EditInLog, held: dict[str, str]) -> None:
        """Have each format whose every file of edit holds it take its changes (``ChangeLog.took``), then answer the edit
        with its changes kept (``ChangeLog.kept_to_finish``), so the replay writes them in each format that does not hold
        them, and none twice; the took lines come first, so a server killed between the two takes nothing again."""
        log, reached = self._graph.changes, [file for file, holds in held.items() if holds == _HOLDS]
        for written in self._formats_holding(held):
            for change in edit.changes:
                if written.writes(change):
                    log.took(written, change.position)
        log.kept_to_finish(edit, reached)
        self._finished = True
        unreached = sorted(file for file in held if file not in reached)
        said = (f"The cdd server ended in the middle of an edit, before it answered: it is finished from the change log when "
                f"the graph is next read, which writes it in {', '.join(unreached) or 'no file'}; "
                f"{', '.join(sorted(reached)) or 'no file'} {'hold' if len(reached) > 1 else 'holds'} it already")
        self._graph.failures_told.taken_back(said, edit.chat)

    def _formats_holding(self, held: dict[str, str]) -> list:
        """Each active fidelity's format that declares a file of the edit and whose every such file holds the edit."""
        declaring: dict = {}
        formats = {each.format for each in self._graph.active_fidelity_formats}
        active = set(self._graph.active_fidelity_formats)
        for file, holds in held.items():
            for format in formats:
                for written in self._graph.fidelity_formats_declaring(file, format):
                    if written in active:
                        declaring.setdefault(written, []).append(holds)
        return [written for written, holds in declaring.items() if all(each == _HOLDS for each in holds)]

    def _refused(self, edit: EditInLog, held: dict[str, str]) -> None:
        """Leave every file of edit as it is, a hand having changed one since, take its changes out of the log, and tell
        its chat one line for each file."""
        self._graph.changes.taken_back(edit)
        lines = "".join(f"\n{file}: {held[file]}" for file in sorted(held))
        said = ("The cdd server ended in the middle of an edit, before it answered, and another hand changed a file of it "
                f"since, so it was not finished: its change is out of the change log and every file is left as it is{lines}")
        self._graph.failures_told.taken_back(said, edit.chat)

    def _is_written_whole(self, edit: EditInLog) -> bool:
        """Whether edit, which makes a change rather than discarding one, wrote every file it began to, each holding on
        disk what it wrote there last."""
        return edit.undoes is None and bool(edit.writes) and all(same_text(text_on_disk(self._on_disk(file)), writes[-1].after) for file, writes in edit.files)

    def _kept(self, edit: EditInLog) -> None:
        """Keep edit in its files, with nothing left staged beside them, its changes out of the log, and tell its chat."""
        for file, _ in edit.files:
            FileSwap(self._on_disk(file)).clear_left_behind()
        self._graph.changes.taken_back(edit)
        files = sorted(file for file, _ in edit.files)
        many = len(files) > 1
        said = (f"The cdd server ended in the middle of an edit, after writing it and before it answered: {', '.join(files)} "
                f"{'hold' if many else 'holds'} what it wrote, read into the graph as {'they are' if many else 'it is'}; "
                f"call graph.synch to bring the other formats to it")
        self._graph.failures_told.taken_back(said, edit.chat)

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


def _takes_a_file_away(edit: EditInLog) -> bool:
    """Whether edit takes a file away, as a folder it moves or a file it removes does. Such an edit cut halfway is taken
    back rather than finished: its replay moves or removes the whole of what it names, and refuses a folder it began to
    move, which is there already, so finishing it would leave the folder split between its two places."""
    return any(write.after is None for write in edit.writes)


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
