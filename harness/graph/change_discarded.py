"""ChangeDiscarded, ChangeNotDiscarded. An edit that waits in the change log, undone whole: in the files that wait for it
and in those it was written in already (card 9e638dacde0f)."""

from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from harness.agent_tools.tool_call import ToolCall
from harness.graph.change_log import DrawingUndone, FidelityFormat, NodeChange
from harness.graph.drawings_caught_up import DrawingsCaughtUp
from harness.graph.drawn_again import DrawnAgain, DrawnBefore
from harness.graph.drawn_ids import DrawnKeys
from harness.graph.edit_in_log import EditInLog, FileWrite, same_text, text_mark, with_endings_of
from harness.graph.edits_left_halfway import holds_still
from harness.graph.files_of_edit import FilesOfEdit, edit_whole
from harness.graph.edit_held import EditHeld
from harness.graph.files_waiting import is_held_by_a_hand, waits_with, joined_or_why, text_on_disk
from harness.graph.graph_reads import GraphLetGo
from harness.graph.graph_synch import GraphSynch
from harness.graph.practice_drawings import PracticeDrawings
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER, WritesAfterAnswer
from harness.markdown.format import Format
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.graph import Graph


class FilesLetGo(NamedTuple):
    """What a discard in one format let go of: each file that stopped waiting, as it is, and each other file that waited
    only with one of them, which the next synch writes."""

    stopped_waiting: list[str] = []
    written_by_synch: list[str] = []


class ChangeNotDiscarded(Exception):
    """A change that cannot be discarded, with the reason: nothing was written and the change log is as it was."""

    def __init__(self, position: int, why: str) -> None:
        super().__init__(f"Change {position} was not discarded, and nothing was written: {why}")


class ChangeDiscarded:
    """The discard of the change at position of a graph's change log (``Graph.discard``): of the whole edit that made it,
    with every change of one batch, or of the change in one format alone.

    Each file the edit wrote is put back as it was before the edit, one that holds it and one that waits for it alike, as
    one edit of its own: either all are, or none (*FilesOfEdit*). So each is looked at first, and one whose words a later
    edit or somebody outside the session wrote since refuses the discard, by its name. What was written outside the session
    in other lines of a file stays, the edit taken out beside it (*JoinedText*). A file that waits and holds
    somebody else's words, or was taken away, stays as it is: it only stops waiting."""

    def __init__(self, graph: Graph, position: int) -> None:
        self._graph = graph
        self._log = graph.changes
        self._position = position
        # The text each file changed outside since the edit is put back with, what was changed there kept, by its name
        # in the log, beside the text it held when that was worked out.
        self._joined: dict[str, tuple[str, str]] = {}

    def in_format(self, format: str) -> FilesLetGo:
        """Have format alone stop waiting for the change, writing no file: each fidelity that waits for it there holds it
        from now on, and each file of format that waits for the edit that made it, because somebody else wrote there
        outside the session, waits no more and is read as it is, once its text holds the edit (*EditHeld*), since the
        hand that changed it wrote the edit there too (card 1b8045e1e563). A file of format that lacks the edit, or was
        taken away, refuses the discard by its name, nothing changed, so no edit is lost without a word (card
        7f62f1f11f3e). Answer the files that stopped waiting and the other files that waited only with them, which the
        next synch writes."""
        edit = self._log.edit_held(self._position)
        with self._graph.synch_turn():
            waiting = [each for each in self._waiting_formats(self._position) if each.format == format]
            held = [file for file, why in (edit.waits.items() if edit is not None else ()) if is_held_by_a_hand(why) and Format.from_extension(Path(file).suffix).name == format]
            if not waiting and not held:
                raise self._refused(f"{format} does not wait for it. {self._what_waits}")
            lacking = [file for file in held if not self._holds(edit, file)]
            if lacking:
                raise self._refused(f"{', '.join(lacking)} {'does' if len(lacking) == 1 else 'do'} not hold the edit's words, or {'was' if len(lacking) == 1 else 'were'} taken away, so {'it' if len(lacking) == 1 else 'they'} would never get the edit: put the edit's words there and discard it again, or discard the edit in every format, with no format named. {self._what_waits}")
            together = [file for file, why in (edit.waits.items() if edit is not None else ()) if file not in held and any(waits_with(why, each) for each in held)]
            for each in waiting:
                self._log.wrote(each, self._position)
            for file in held:
                self._log.stops_waiting(file, edit)
        self._read_as_they_are(held)
        return FilesLetGo(held, together)

    def _holds(self, edit: EditInLog, file: str) -> bool:
        """Whether file, as the disk has it, holds what edit wrote there."""
        writes = dict(edit.files).get(file, [])
        return bool(writes) and EditHeld(writes[0].before, writes[-1].after, file).is_in(text_on_disk(self._on_disk(file)))

    def _read_as_they_are(self, files: list[str]) -> None:
        """Have the graph read files again as the disk has them."""
        paths = [self._on_disk(file) for file in files]
        for path in paths:
            self._graph.file_texts.forget(path)
        if paths:
            self._graph.reads.refresh([str(path) for path in paths], checks=False)

    def whole(self, call: ToolCall) -> None:
        """Undo the whole edit, take its changes out of the log, read its files again, and have each drawing that shows
        it drawn again after the answer."""
        graph = self._graph
        if self._log.edit_made_here is not None:
            raise self._refused("graph.discard undoes an edit as one of its own, so call it by itself, not in a graph.batch")
        edit = self._log.edit_held(self._position)
        if edit is None:
            raise self._refused(self._why_not_held)
        with graph.reads.unchanging(list(dict.fromkeys(change.practice for change in edit.changes if change.practice)) or None):
            with edit_whole(graph, tries_waiting=False) as undoing:
                self._refuse_unless_all_go_back(edit)
                drawings = _DrawingsUndone(graph, edit, call)
                undoing.undoes = (edit.id, edit.positions)
                try:
                    with FilesOfEdit(graph).or_taken_back():
                        for file, writes in edit.files:
                            self._put_back(edit, file, writes)
                    drawings.kept()
                except BaseException:
                    undoing.undoes = None
                    raise
            files = [self._on_disk(file) for file, _ in edit.files]
            for file in files:
                graph.file_texts.forget(file)
            folders = {file.parent for file, (_, writes) in zip(files, edit.files) if None in (writes[0].before, writes[-1].after)}
            graph.reads.refresh([str(path) for path in (*files, *sorted(folder for folder in folders if folder.is_dir()))], checks=False)
        drawings.drawn_after_answer()

    ## whether every file can be put back

    def _refuse_unless_all_go_back(self, edit: EditInLog) -> None:
        branch = self._graph.files_waiting.branch
        for file, writes in edit.files:
            now, waits = text_on_disk(self._on_disk(file)), file in edit.waits
            if edit.branch != branch and not waits and not edit.leaves(file, now):
                raise self._refused(f"it was made on the branch {edit.branch}, and {file} on {branch or 'the branch checked out'} does not hold it: check {edit.branch} out, then discard it")
            if not _is_one_chain(writes) or edit.later.get(file) not in (None, *(text_mark(text) for text in _texts(writes))):
                raise self._refused(f"{self._later_change_of(file, edit)} wrote {file} after it, on its words: discard that one first, or undo this one with the node tools")
            if not waits and not any(same_text(now, text) for text in _texts(writes)):
                joined, why_not = joined_or_why(self._on_disk(file), writes[-1].after, writes[0].before, now)
                if joined is not None:
                    self._joined[file] = with_endings_of(joined.text, now), now
                    continue
                raise self._refused(f"{file} was changed outside this session since it was written there, {why_not}: undo it there with the node tools, or put the file back as the edit left it and discard it again")

    def _later_change_of(self, file: str, edit: EditInLog) -> str:
        path = self._on_disk(file)
        for change in reversed(self._log.after(edit.positions[-1])):
            if any(whole_path(self._graph.file_on_disk(replace(change, file=each))) == path for each in (change.file, *change.held_in.values())):
                return f"Change {change.position} ({change.operation} on {change.node_path})"
        return "A later edit"

    ## putting them back

    def _put_back(self, edit: EditInLog, file: str, writes: list[FileWrite]) -> None:
        path, texts = self._on_disk(file), _texts(writes)
        if file in self._joined:
            text, made_from = self._joined[file]
            self._graph.file_texts.write_now(path, text, made_from=made_from)
            return
        if file in edit.waits:
            now = text_on_disk(path)
            if now is None or not any(same_text(now, text) for text in texts):
                # Somebody else's words, or those of an earlier edit that waits too: the file only stops waiting for this one.
                return
        made = next((write.folder_made for write in writes if write.folder_made), "")
        held = holds_still(self._graph.file_texts, path, writes[0].before, texts, self._on_disk(made) if made else None)
        if held:
            raise self._refused(f"{file} could not be put back and {held}")

    def _on_disk(self, file: str) -> Path:
        return whole_path(os.path.normpath(Path(self._graph.scope.folder) / file))

    ## why it is refused

    def _refused(self, why: str) -> ChangeNotDiscarded:
        return ChangeNotDiscarded(self._position, why)

    @property
    def _why_not_held(self) -> str:
        if not any(change.position == self._position for change in self._log.after(self._position - 1)[:1]):
            return f"the change log holds no such change. {self._what_waits}"
        waiting = list(dict.fromkeys(each.format for each in self._waiting_formats(self._position)))
        if not waiting:
            return f"every file and format holds it, so undo it with the node tools. {self._what_waits}"
        named = ", ".join(waiting)
        return f"only {named} waits for it, and the log does not keep what its files held before it: undo it with the node tools, or name the format, such as format=\"{waiting[0]}\", to have that one stop waiting for it"

    @property
    def _what_waits(self) -> str:
        """Each change that waits, with where, as the person chooses one to discard."""
        waiting: dict[int, tuple[NodeChange, dict[str, None]]] = {}
        for edit in self._log.edits_held:
            for change in edit.changes:
                waiting.setdefault(change.position, (change, {}))[1].update(dict.fromkeys(edit.waits))
        for each in self._graph.active_fidelity_formats:
            for change in self._log.waiting_for(each):
                waiting.setdefault(change.position, (change, {}))[1][each.format] = None
        if not waiting:
            return "No change waits"
        return "These wait: " + "; ".join(f"{at} ({change.operation} on {change.node_path}) for {', '.join(where)}" for at, (change, where) in sorted(waiting.items()) if where)

    def _waiting_formats(self, position: int) -> list[FidelityFormat]:
        return [each for each in self._graph.active_fidelity_formats if any(change.position == position for change in self._log.waiting_for(each))]


class _DrawingsUndone:
    """The drawings that show an edit about to be undone, each with the ids its cells have while the graph holds the
    edit, so a cell a person placed stays there once it is drawn without the edit. The change log keeps them with the
    discard (*DrawingUndone*), so one that cannot be drawn after the answer, or whose server ends first, is drawn by
    graph.synch or as the graph loads next (*DrawingsCaughtUp*)."""

    def __init__(self, graph: Graph, edit: EditInLog, call: ToolCall) -> None:
        # The persistent node is a model node, whose module imports the graph's.
        from harness.graph.persistent_node import DRAWN_FORMATS

        self._graph, self._edit, self._call = graph, edit, call
        self._drawn: dict[Path, DrawingUndone] = {}
        for written in graph.active_fidelity_formats:
            changes = [change for change in edit.changes if written.writes(change)] if written.format in DRAWN_FORMATS else []
            drawings = DrawingsCaughtUp(graph, written, GraphSynch(graph, call, True))
            for change in changes:
                graph.files_reached_by(change, written)
                for drawing, file in drawings.drawings_of(change).items():
                    if drawing not in self._drawn:
                        before = DrawnBefore(self._from_root(drawing, written), self._from_root(file, written), self._ids(written, drawing, file).moved(self._path_before), at=graph.changes.last_position)
                        self._drawn[drawing] = DrawingUndone(written, edit.changes[0], before.said())

    def kept(self) -> None:
        """Keep in the change log that each of them shows the edit, until it is drawn without it."""
        self._graph.changes.drawings_show_undone(list(self._drawn.values()))

    def drawn_after_answer(self) -> None:
        if self._drawn:
            WRITES_AFTER_ANSWER.of(self._graph.changes).add(self._draw)

    def _draw(self) -> None:
        reads, synch = self._graph.reads, GraphSynch(self._graph, self._call, True)
        unchanging = reads.unchanging_after_answer if WritesAfterAnswer.draws_after_answers() else reads.unchanging
        for written in dict.fromkeys(each.written for each in self._drawn.values()):
            with unchanging([written.practice]):
                drawings = DrawingsCaughtUp(self._graph, written, synch)
                while drawings.draw_next_undone():
                    pass

    def _from_root(self, file: Path, written: FidelityFormat) -> str:
        root = Path(self._graph.practices.named(written.practice).reading.in_graph.source_root)
        return whole_path(file).relative_to(whole_path(root)).as_posix()

    def _ids(self, written: FidelityFormat, drawing: Path, file: Path) -> DrawnKeys:
        """The ids the drawing's cells have now; none for one that cannot be drawn, which is told once it is drawn."""
        try:
            return self._again(written, drawing).ids(self._drawings(written).formats_of(drawing), self._graph, [file])
        except GraphLetGo:
            raise
        except Exception:  # noqa: BLE001 - a drawing nobody can read never keeps an edit from being undone
            return DrawnKeys()

    def _path_before(self, path: str) -> str:
        """The path the node at path had before the edit."""
        for change in reversed(self._edit.changes):
            after = change.path_after(change.node_path)
            if after is not None and (path == after or path.startswith(f"{after}/")):
                path = change.node_path + path[len(after):]
        return path

    def _again(self, written: FidelityFormat, drawing: Path) -> DrawnAgain:
        return DrawnAgain(self._graph.render_stamps, drawing, Format(written.format), self._drawings(written).rendered_by(drawing))

    def _drawings(self, written: FidelityFormat) -> PracticeDrawings:
        practice = self._graph.practices.named(written.practice)
        return PracticeDrawings(practice, Path(practice.reading.in_graph.source_root))


def _texts(writes: list[FileWrite]) -> list[str | None]:
    """Each text writes found or left in their file."""
    return [text for write in writes for text in (write.before, write.after)]


def _is_one_chain(writes: list[FileWrite]) -> bool:
    """Whether each of writes was made on the text the one before it left, so no other edit wrote the file in between."""
    return all(same_text(one.after, other.before) for one, other in zip(writes, writes[1:]))
