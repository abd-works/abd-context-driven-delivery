"""GraphSynch. One writing of the changes a graph's change log keeps into every active format that has not written them,
made in turns short enough that the edits of other calls go between them."""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

from harness.drawio.drawio import UnreadableDrawio
from harness.graph.explorer import FormatsSynched
from harness.graph.files_of_edit import edit_whole
from harness.graph.write_failures import FailedWrite
from harness.process.whole_path import whole_path
from harness.whiteboard.whiteboard import UnreadableBoard

if TYPE_CHECKING:
    from harness.agent_tools.tool_call import ToolCall
    from harness.graph.change_log import FidelityFormat
    from harness.graph.edit_in_log import EditInLog
    from harness.graph.graph import Graph

# How long graph.synch writes in one turn before an edit waiting for the turn is made: half the second a single edit has,
# so an edit that waits for a synch still answers within it.
SYNCH_TURN_SECONDS = 0.5


class GraphSynch:
    """One ``graph.synch``: what it has written so far, the changes whose write failed in it, and how long it writes
    before it lets the edits waiting be made (turn_seconds; none for the replay as a graph loads, made in one turn and
    reading no file again, which leaves the drawings for after the call's answer with leaves_drawings). Each file it needs is read again before it takes the turn edits take (``ChangeLog.taking_turns``),
    and never while it has it: a synch that read while it held the turn kept every edit of every practice waiting for
    over four minutes after a restart (issue #232). Between its turns each edit waiting for the turn is made, and each
    format still writes the changes in the order made, since a turn begins with the changes then waiting."""

    def __init__(self, graph: Graph, call: ToolCall, turn_seconds: float | None, leaves_drawings: bool = False) -> None:
        self.call = call
        self.leaves_drawings = leaves_drawings
        # Each change whose write failed in this synch, with the key of the fidelity's format it failed in, which it does
        # not try again, so each failure is told once; the changes of other files go on.
        self.failed: set[tuple[str, int]] = set()
        # Each drawing this synch drew, with the log's last position then, so a drawing two fidelities keep is drawn once.
        self.drawn: dict[Path, int] = {}
        self.written = 0
        # How many changes each fidelity's format took in this synch, written or passed, by its key.
        self.formats_written: dict[str, int] = {}
        # Each file this synch wrote, as the log names it, in the order first written.
        self._files_wrote: dict[str, None] = {}
        self._graph = graph
        self._turn_seconds = turn_seconds
        self._turn_began = 0.0
        self._moved_on = False

    def answered(self) -> FormatsSynched:
        """Write every change waiting, a turn at a time, and answer how many were written and what still waits."""
        self._names_left_written()
        while True:
            self._failed_files_read_again()
            practices = self._made_current()
            with self._graph.synch_turn():
                if practices and not self._graph.reads.holds_whole_read:
                    # The graph went stale while this synch waited for its turn: read it again with the turn let go of.
                    continue
                is_done = self._graph.synched_in_turn(self)
            if is_done:
                return self.formats_synched
            self._graph.changes.taking_turns.give_way()

    @property
    def is_replay_at_load(self) -> bool:
        """Whether this is the replay as the graph loads, which reads no file again."""
        return self._turn_seconds is None

    @property
    def formats(self) -> list[FidelityFormat]:
        """Each fidelity's format this synch writes: every active one, but the drawings' when it leaves them."""
        # The persistent node is a model node, whose module imports the graph's.
        from harness.graph.persistent_node import DRAWN_FORMATS

        return [each for each in self._graph.active_fidelity_formats if not (self.leaves_drawings and each.format in DRAWN_FORMATS)]

    def took(self, written: FidelityFormat, changes: int) -> None:
        """Count changes more as taken, written or passed, by a fidelity's format (written) in this synch."""
        if changes:
            self.written += changes
            self.formats_written[written.key] = self.formats_written.get(written.key, 0) + changes

    def turn_begun(self) -> None:
        self._turn_began = time.perf_counter()
        self._moved_on = False

    def moved_on(self) -> None:
        """Note that a format went on to its next change in this turn, which each turn does before it ends."""
        self._moved_on = True

    @property
    def is_turn_over(self) -> bool:
        """Whether this turn has written for as long as a turn does; never before a format went on to its next change,
        so a turn always brings the synch nearer its end."""
        return self._turn_seconds is not None and self._moved_on and time.perf_counter() - self._turn_began >= self._turn_seconds

    @property
    def formats_synched(self) -> FormatsSynched:
        """How many changes were written, the last the log keeps, and each format still behind, with the change it waits
        at and what failed there."""
        log = self._graph.changes
        behind = [(each, log.waiting_for(each)) for each in self._graph.active_fidelity_formats]
        waiting = [{"format": each.key, "position": changes[0].position, "failure": log.failure_of(each.format)} for each, changes in behind if changes]
        waiting += [{"format": each.written.key, "position": each.change.position, "failure": f"{each.said}: {why}"} for written in self._graph.active_fidelity_formats for each in log.undone_drawings(written) if (why := log.why_not_drawn(each))]
        waiting += [{"format": each.format, "position": each.change.position if each.change is not None else 0, "failure": each.said} for each in self._graph.files_waiting.failures]
        return FormatsSynched(self.written, log.last_position, waiting, self._files_written, formats_written=self.formats_written)

    @property
    def _files_written(self) -> list[str]:
        """Each file this synch wrote, then each drawing it drew, once, but one that still waits to be written."""
        graph = self._graph
        files = dict.fromkeys([*self._files_wrote, *(graph.file_in_log(drawing) for drawing in self.drawn)])
        return [file for file in files if not graph.files_waiting.is_waiting(whole_path(Path(graph.scope.folder or ".") / file))]

    @contextmanager
    def files_noted(self, edit: EditInLog) -> Iterator[None]:
        """Note each file edit, the edit a turn of this synch is kept in the log as, writes while the block runs, whose
        text the write changes."""
        begun = len(edit.writes)
        try:
            yield
        finally:
            self._files_wrote.update(dict.fromkeys(write.file for write in edit.writes[begun:] if write.before != write.after))

    def _names_left_written(self) -> None:
        """Have each code format write the names its files still give nodes as they were called before a rename the log
        keeps (``PersistentNode.names_left_written``), before any change waiting is written: a change made under the new
        name finds nothing in such a file (issue #231). A write or a read that raises is told as the format's failed
        write of the last of those renames, and the synch goes on."""
        for kind, renames, format in self._graph.renames_left():
            try:
                with self._graph.changes.writing(renames[-1].position):
                    self._written_and_read(kind.names_left_written(self._graph, renames, format))
            except Exception as raised:  # noqa: BLE001 - told as the format's failed write, so the synch goes on
                self._graph.failures_told.failed(FailedWrite(renames[-1], format, renames[-1].file, f"{type(raised).__name__}: {raised}"))

    def _written_and_read(self, writes: Iterator[list[str]]) -> None:
        """Make each of writes in a turn of its own, and read the files it answers again once the turn is let go of."""
        while True:
            with self._graph.synch_turn(), edit_whole(self._graph) as edit, self.files_noted(edit):
                files = next(writes, None)
            if files is None:
                return
            if files:
                self._graph.reads.refresh(files, checks=False)

    def _failed_files_read_again(self) -> None:
        """Read again each file a write of a format failed on that was changed since the graph read it. One that still
        cannot be read leaves that write failed, its changes waiting."""
        log, manifest = self._graph.changes, self._graph.manifest
        if manifest is None:
            return
        for each in self._graph.active_fidelity_formats:
            for position, file in log.failures_at(each.format).items():
                if (each.key, position) in self.failed or not manifest.file_key.changed_since_read(file):
                    continue
                try:
                    self._graph.reads.refresh([str(file)], checks=False)
                except (UnreadableDrawio, UnreadableBoard) as unreadable:
                    log.failed(each.format, str(unreadable), file, position)
                    self.failed.update((each.key, change.position) for change in log.waiting_for(each) if log.failure_covers(each.format, change.position))

    def _made_current(self) -> list[str]:
        """Read again, in one read of each practice, the files the changes waiting were made in, where they changed since
        the graph read them; the practices the graph then holds checked, so writing their changes reads no file."""
        waiting = self._graph.files_behind_on_log(self.failed)
        reads = self._graph.reads
        for practice, files in waiting.items():
            reads.made_current_waiting([practice], files)
        return [practice for practice in waiting if reads.holds_whole_read]
