"""FilesOfEdit, EditPartlyTakenBack. The files one edit writes, such as a class's code, each file that
names it and its card: all of them hold the edit, or each is as it was before it, when the edit fails (cards f70a15909df9
and e8ba6f4fecb3), as when the server is killed in the middle of it
(*EditsLeftHalfway*, card 9e638dacde0f)."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED
from harness.graph.edits_left_halfway import EditsLeftHalfway, each_held, holds_still
from harness.graph.file_texts import FilesNoted
from harness.graph.graph_reads import GraphLetGo
from harness.graph.write_failures import EditNotSaved, EditWaitsInChangeLog, FailedWrite
from harness.markdown.format import Format
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.change_log import NodeChange
    from harness.graph.edit_in_log import EditInLog
    from harness.graph.graph import Graph


class EditPartlyTakenBack(RuntimeError):
    """An edit failed partway, and some of the files it wrote could not be put back as they were: changed by another hand
    since the edit wrote them, or refused by the system. It names each with what it holds now, and what the edit failed
    with."""

    def __init__(self, failure: BaseException, files: dict[Path, str]) -> None:
        if isinstance(failure, EditPartlyTakenBack):
            failure = failure.failure
        # What an edit that was not saved says of itself, that nothing changed, is not so here.
        said = failure.failure.said if isinstance(failure, EditNotSaved) else str(failure)
        super().__init__(f"{said}; the edit was not made and every other file is as it was before it, but these could not be put back, so look at each: {each_held(files)}")
        self.failure = failure
        self.files = list(files)


@contextmanager
def edit_whole(graph: Graph, tries_waiting: bool = True) -> Iterator[EditInLog]:
    """Keep what this thread writes while the block runs as one edit's in graph's change log (``ChangeLog.edit_whole``),
    asked for by the chat of the call being answered. An edit another server was killed in the middle of since the graph
    opened, as one still ending while this one started, is settled first (*EditsLeftHalfway*), one finished from the log
    written by the graph's replay before this edit is made, and each file that waits is written when it can be
    (*FilesWaiting*), unless tries_waiting is false, as for one that undoes the edit they wait for. Once the edit is over,
    or failed, each file of it that waits is said on the call, for its answer, and each file changed outside that it was
    made in is joined with what was written there, and read as it is then; the chat is told each file that waits since
    this edit, and each edit a file saved outside took out (*EditsTakenOut*). Each markdown and code format that has not
    written a change of it is kept with it, so the log holds it until they have (``ChangeLog.edit_held``)."""
    log, waiting = graph.changes, graph.files_waiting
    if log.edit_made_here is not None:
        yield log.edit_made_here
        return
    halfway = EditsLeftHalfway(graph)
    read_again = [*halfway.settled(), *(waiting.tried() if tries_waiting else ())]
    if read_again:
        graph.reads.refresh([str(path) for path in read_again], checks=False)
    if halfway.finished_any:
        graph.replayed_from_log()
    call = CALLS_BEING_ANSWERED.current
    try:
        with log.edit_whole(call.chat_id if call is not None else "", waiting.branch) as edit:
            try:
                yield edit
            finally:
                waiting.written_together()
                edit.left = _formats_behind(graph, edit)
    except BaseException:
        _read_again(graph, waiting.edit_over())
        raise
    _read_again(graph, list(dict.fromkeys([*waiting.joined_since(edit), *waiting.edit_over()])))
    waiting.tell_those_of(edit)
    if call is not None:
        call.files_not_written += waiting.not_written_of(edit)
    graph.edits_taken_out.after_edit()


def _read_again(graph: Graph, paths: list[Path]) -> None:
    """Have graph read the files and folders at paths again; nothing once its holder let go of it meanwhile, since the one
    it makes next reads them as they are."""
    if not paths:
        return
    try:
        graph.reads.refresh([str(path) for path in paths], checks=False)
    except GraphLetGo:
        return


def _formats_behind(graph: Graph, edit: EditInLog) -> list[str]:
    """The key of each fidelity's format active in graph, but the drawings', that has not written a change of edit."""
    # The persistent node is a model node, whose module imports the graph's.
    from harness.graph.persistent_node import DRAWN_FORMATS

    if not edit.changes:
        return []
    return [each.key for each in graph.active_fidelity_formats if each.format not in DRAWN_FORMATS and any(each.writes(change) and not graph.changes.holds(each, change.position) for change in edit.changes)]


class FilesOfEdit:
    """*FilesOfEdit* runs an edit that writes several files, and takes it back when it fails partway: each file holds
    what it did before, and the knowledge graph reads it again. The graph's texts note each file as it is written, moved
    or taken away (``FileTexts.noted``), so an edit need not say which it changes; files are those it wants refused
    before any is written when a hand changed one since the graph read it (*FileChangedOutside*), and folders those a
    read makes nodes of that it changes."""

    def __init__(self, graph: Graph, files: Iterable[Path] = (), folders: Iterable[Path] = ()) -> None:
        self._graph = graph
        # The folders a read makes nodes of that the edit changes, read again with the files put back.
        self._folders = list(folders)
        self._texts = graph.file_texts
        self._named = [whole_path(path) for path in dict.fromkeys(files)]
        for path in self._named:
            self._texts.of(path)

    @contextmanager
    def or_taken_back(self, but_for: tuple[type[Exception], ...] = (), is_read_again: bool = True) -> Iterator[None]:
        """Run the edit; when it fails, put back each file it wrote, and take the changes it kept out of the log, an
        edit of several changes having kept the earlier ones, then raise its failure again, or *EditPartlyTakenBack* when
        a file could not be put back. A failure of but_for, and an edit that waits in the log (*EditWaitsInChangeLog*),
        puts nothing back. The graph reads the files again but when is_read_again is false, for a write of an edit it
        keeps. Until the edit is over the log holds each file's text before and after (``ChangeLog.edit_whole``), so the
        next server takes it back when this one is killed (*EditsLeftHalfway*)."""
        log, is_part_of_another = self._graph.changes, self._texts.is_noting
        with edit_whole(self._graph), self._texts.noted() as noted, log.appended_here() as appended:
            self._texts.note_folders(self._folders)
            try:
                yield
                if not is_part_of_another:
                    self._written_together(noted, appended)
                return
            except (EditWaitsInChangeLog, *but_for):
                raise
            except BaseException as failed:
                failure = failed
            for change in reversed(appended):
                if not log.is_withdrawn(change):
                    log.withdraw(change)
            left = self._taken_back(noted, is_read_again)
        if left:
            raise EditPartlyTakenBack(failure, left) from failure
        raise failure

    def _written_together(self, noted: FilesNoted, appended: list[NodeChange]) -> None:
        """Write the edit's code files (*FilesWaiting* ``written_together``). One the system refuses fails the edits made
        inside this one as it fails one alone: they were not saved."""
        try:
            self._graph.files_waiting.written_together(noted)
        except OSError as refused:
            if not appended:
                raise
            file = getattr(refused, "filename", "") or appended[-1].file
            raise EditNotSaved(FailedWrite(appended[-1], Format.from_extension(Path(file).suffix).name, file, str(refused))) from refused

    def _taken_back(self, noted: FilesNoted, is_read_again: bool) -> dict[Path, str]:
        """Have each file the edit wrote hold what it did before it; answer those left as they are, each with what it
        holds. A file whose write was refused is read again too, since its nodes may have the edit."""
        left = {}
        for path in reversed(list(noted.wrote)):
            if holds := holds_still(self._texts, path, noted.before[path], [noted.wrote[path]], noted.folders_made.get(path)):
                left[path] = holds
        if is_read_again:
            _read_again(self._graph, [*dict.fromkeys([*self._named, *(path for path in noted.before if self._is_read(path))]), *noted.folders])
        return left

    def _is_read(self, path: Path) -> bool:
        """Whether the graph holds the file at path: one opened by names holds only those its calls opened."""
        reads = self._graph.reads
        return not reads.opened_by_names or reads.has_read(path)
