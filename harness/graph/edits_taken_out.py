"""EditsTakenOut, EditsTakenOutTold. The edits somebody's save of an old copy of a file took out again, found as the graph
reads the file and told to the chat once (card 8821c7a75dd6)."""

from __future__ import annotations

import os
import threading
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.file_lines import long_path
from harness.graph.files_waiting import text_on_disk
from harness.graph.lines_of_edits import LinesOfEdit
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.change_log import ChangeLog
    from harness.graph.graph import Graph


@dataclass(frozen=True)
class EditsTakenOutTold:
    """What the chat is told of the files saved over edits, all in one message: each edit that is gone from them."""

    edits: tuple[LinesOfEdit, ...]

    @property
    def said(self) -> str:
        """Every file saved over, then each edit gone, in the order the log made them, with the files it is gone from by
        name: the order the log wrote one edit in its files says nothing to the person reading."""
        files, by_edit = sorted({each.file for each in self.edits}), {}
        for each in sorted(self.edits, key=lambda each: (each.at, each.file)):
            by_edit.setdefault(each.edit, []).append(each)
        gone = "; ".join(f"{each[0].said} in {', '.join(sorted(made.file for made in each))}" for each in by_edit.values())
        return f"{', '.join(files)} {'were' if len(files) > 1 else 'was'} saved outside this session without edits made there in the last day, as an editor does that had the file open since before them. Gone from {'them' if len(files) > 1 else 'it'}: {gone}"

    @property
    def way_out(self) -> str:
        return "The files are left as they were saved, and every screen shows them so. Make each edit still wanted again, by the same tool call, and leave out any that somebody took out on purpose."


class EditsTakenOut:
    """Looks, each time the graph has read a file tools edited within a day and somebody else has written since, for the
    edits that save took out (*LinesOfEdits*). Nobody can tell an old copy from an edit somebody undid on purpose, so the
    file stays as it was saved, and the chat is told each edit once. Once one file has lost an edit every other file is
    looked at too, so files saved together are told together. While an edit is being made nothing is looked at: what it
    has written so far is in no line of the log yet."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        self._one_at_a_time = threading.Lock()
        # The files read since they were last looked at.
        self._read: set[str] = set()
        # The time and size of each file as it was last looked at.
        self._looked_at: dict[str, tuple[int, int] | None] = {}

    def were_read(self, files: Iterable[Path]) -> None:
        """Look at each of files tools edited, now or once the edit being made is over."""
        log = self._log
        edited = set(log.files_with_lines) if log is not None else set()
        if edited:
            self._read |= edited.intersection(self._graph.file_in_log(whole_path(file)) for file in files)
            self.told()

    def every_file_told(self) -> None:
        """Look at every file tools edited, as the graph opens: one saved while no server ran is read like any other."""
        log = self._log
        if log is not None:
            self._read.update(log.files_with_lines)
            self.told()

    def after_edit(self) -> None:
        """Look at each file tools edited that changed since it was last looked at, once an edit is over: nothing reads
        an old copy saved beside it until a screen shows the file, and a chat editing on hears of it now."""
        log = self._log
        if log is not None:
            self._read.update(file for file in log.files_with_lines if self._stamp_of(file) != self._looked_at.get(file))
            self.told()

    def told(self) -> None:
        """Tell the chat the edits taken out of the files read since."""
        log = self._log
        if log is None or not self._read or log.is_editing or not self._one_at_a_time.acquire(blocking=False):
            return
        try:
            files, self._read = self._read, set()
            out = self._taken_out_of(log, files)
            if out:
                out += self._taken_out_of(log, set(log.files_with_lines) - files)
                log.told_taken_out(out)
        finally:
            self._one_at_a_time.release()
        if out:
            self._graph.failures_told.edits_taken_out(EditsTakenOutTold(tuple(out)))

    def _taken_out_of(self, log: ChangeLog, files: set[str]) -> list[LinesOfEdit]:
        out, branch, waiting = [], self._graph.files_waiting.branch, log.files_waiting
        for file in sorted(files - set(waiting)):
            try:
                self._looked_at[file] = self._stamp_of(file)
                now = text_on_disk(self._on_disk(file))
            except PermissionError:
                # Another program holds it open: it is looked at with the next file read.
                self._read.add(file)
                continue
            if now is not None:
                out += log.taken_out_of(file, now, branch)
        return out

    def _on_disk(self, file: str) -> Path:
        return Path(os.path.normpath(Path(self._graph.scope.folder) / file))

    def _stamp_of(self, file: str) -> tuple[int, int] | None:
        try:
            status = os.stat(long_path(self._on_disk(file)))
        except OSError:
            return None
        return status.st_mtime_ns, status.st_size

    @property
    def _log(self) -> ChangeLog | None:
        """The log, for the graph its files wait for: the one that checks the whole reads the same files beside it."""
        return self._graph.change_log_opened if self._graph.files_waiting.graph is self._graph else None
