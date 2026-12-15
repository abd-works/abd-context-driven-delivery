"""DrawingsCaughtUp. A drawing format behind on the Change Log, brought up to date by one draw of each drawing."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.change_log import DrawingUndone, FidelityFormat, NodeChange
from harness.graph.drawn_again import DrawnAgain, DrawnBefore
from harness.graph.file_texts import FileChangedOutside
from harness.graph.graph_reads import GraphLetGo
from harness.graph.practice_drawings import PracticeDrawings
from harness.graph.write_failures import FailedWrite, HandEdit
from harness.markdown.format import Format
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.graph import Graph
    from harness.graph.graph_synch import GraphSynch


class DrawingsCaughtUp:
    """*DrawingsCaughtUp* brings one fidelity's drawing format (written) up to date with the changes it waits for, as
    graph.synch and the replay as a graph loads have it: each drawing a waiting change reaches is drawn once, from the
    model as the graph holds it, rather than once for each change. A drawing says what the model is now, so the states
    between mean nothing to it, and a format switched on after a time off was replayed change by change: 913 changes in
    each of two UX formats, over 20 minutes, with every later drawing behind them (card d8a4494eed73).

    Every change the draw shows counts as written. One made while it is drawn comes after it, and its own write draws
    it. A drawing a person changed by hand is told and left as it is, and a draw that fails is told: the changes of that
    drawing wait, and every other drawing is drawn. A change no drawing shows, as a scenario's step, or one of a file that
    has no drawing yet, has nothing to draw and passes. A drawing that still shows an edit graph.discard undid
    (*DrawingUndone*) is drawn the same way, first, with every change it waits for."""

    def __init__(self, graph: Graph, written: FidelityFormat, synch: GraphSynch) -> None:
        self._graph = graph
        self._written = written
        self._synch = synch
        # The drawings each waiting change has yet to be drawn in, with the file each is drawn from, by its position.
        self._to_draw: dict[int, dict[Path, Path]] = {}
        # Where each file a change names is on disk, and the drawings beside the files of one change.
        self._places: dict[str, Path | None] = {}
        self._beside: dict[tuple[Path, ...], dict[Path, Path]] = {}

    def draw_next(self) -> bool:
        """Pass each change waiting that no drawing shows, then draw the first drawing waiting; whether another one
        waits. The changes are read from the log each time, so a change made since the last draw is drawn too."""
        if self.draw_next_undone():
            return bool(self._waiting or self._undone)
        log = self._graph.changes
        with log.passes_held(lambda passed, position: None):
            for change in self._waiting:
                self._passed_once_drawn(change)
            waiting = self._waiting
            if not waiting:
                return False
            self._drawn_for_all(*next(iter(self._left_to_draw(waiting[0]).items())))
        return bool(self._waiting)

    def draw_next_undone(self) -> bool:
        """Draw the first drawing that still shows an edit undone, and that did not fail in this synch, as after the
        answer to graph.discard; whether one did. One taken away since shows nothing any more."""
        log, undone = self._graph.changes, self._undone
        if not undone:
            return False
        drawing = whole_path(self._root / undone[0].drawing)
        if not drawing.is_file():
            log.drawn_without(undone[:1])
            return True
        with log.passes_held(lambda passed, position: None):
            for change in self._waiting:
                self._passed_once_drawn(change)
            self._drawn_for_all(drawing, whole_path(self._root / str(undone[0].before["file"])))
        return True

    def _drawn_for_all(self, drawing: Path, file: Path) -> None:
        """Draw drawing, from the model of file, for every change that waits for it and every edit undone it shows."""
        log, shown = self._graph.changes, [change for change in self._waiting if drawing in self._left_to_draw(change)]
        undone = [each for each in log.undone_drawings(self._written) if whole_path(self._root / each.drawing) == drawing]
        # The graph holds every change made before the draw, and none made after it begins.
        at = log.last_position
        if not self._drawn_or_told(drawing, file, shown, undone):
            return
        self._synch.drawn[drawing] = at
        if undone:
            log.drawn_without(undone)
            self._synch.moved_on()
        for change in shown:
            self._passed_once_drawn(change)

    @property
    def _undone(self) -> list[DrawingUndone]:
        """Each drawing in the format that still shows an edit undone, whose draw did not fail in this synch."""
        return [each for each in self._graph.changes.undone_drawings(self._written) if (self._written.key, each.change.position) not in self._synch.failed]

    @property
    def _waiting(self) -> list[NodeChange]:
        """Each change the format waits for whose draw did not fail in this synch."""
        return [change for change in self._graph.changes.waiting_for(self._written) if (self._written.key, change.position) not in self._synch.failed]

    def _passed_once_drawn(self, change: NodeChange) -> None:
        """Pass change when no drawing is left to draw it in; a change whose drawings cannot be found is told and waits."""
        try:
            is_drawn = not self._left_to_draw(change)
        except Exception as raised:  # noqa: BLE001 - told as the format's failed write, so every other change is drawn
            self._told_failed(change, change.file, f"{type(raised).__name__}: {raised}")
            self._synch.failed.add((self._written.key, change.position))
            return
        if is_drawn:
            self._graph.changes.wrote(self._written, change.position)
            self._synch.moved_on()

    def _left_to_draw(self, change: NodeChange) -> dict[Path, Path]:
        """The drawings that show what change was made on and were not drawn since it, each with the file it is drawn
        from. A drawing two fidelities keep is drawn for the first of them."""
        if change.position not in self._to_draw:
            self._to_draw[change.position] = self.drawings_of(change)
        return {drawing: file for drawing, file in self._to_draw[change.position].items() if self._synch.drawn.get(drawing, 0) < change.position}

    def drawings_of(self, change: NodeChange) -> dict[Path, Path]:
        """The drawings in the format beside the files change was made in, each with the file it is drawn from, looked for
        once for all the changes made in the same files: 900 changes of one UX map looked for its drawing 900 times, 9 s
        with every edit waiting."""
        files = tuple(self._files_of(change))
        if files not in self._beside:
            self._beside[files] = self._drawings_beside(files)
        return self._beside[files]

    def _drawings_beside(self, files: tuple[Path, ...]) -> dict[Path, Path]:
        """The drawings in the format beside files, each with the file it is drawn from, which is one of files: a drawing
        drawn from another, as a module's class model beside the code of a class it does not card, shows nothing of
        them."""
        fidelity = next((each for each in self._practice.fidelities if each.name == self._written.fidelity), None)
        if fidelity is None or not self._drawings.draws_again(fidelity, self._written.format):
            return {}
        drawn = list(dict.fromkeys(each for file in files for each in self._practice.reading.files_drawn_with(file)))
        found = {file: self._drawing_of(file, fidelity) for file in drawn}
        return {drawing: source for file, drawing in found.items() if drawing is not None and (source := self._drawings.drawn_from(drawing, file)) in drawn}

    def _drawing_of(self, file: Path, fidelity: object) -> Path | None:
        """The drawing of file in the format, or where its first one goes when its practice draws one without being asked
        to render it; none for a file that has none."""
        drawing = self._drawings.beside(file, self._written.format, [fidelity])
        return drawing if drawing is not None or not self._practice.reading.draws_first(file) else self._drawings.place_of(file, self._written.format, fidelity)

    def _files_of(self, change: NodeChange) -> list[Path]:
        """The files that wrote the node change was made on, then and once change moved it to another file, those on disk
        still; the file the node is in now in place of one that is gone, as when its folder was renamed since."""
        graph, kind = self._graph, self._kind_of(change)
        moved = kind.moved_to_file(change, graph, change.file) if kind is not None else None
        named = dict.fromkeys((change.file, *change.held_in.values(), *([moved[0]] if moved is not None else [])))
        files = [self._on_disk(file, change) for file in named]
        if None in files and (now := graph.where_since(change.node_path, change.file, change.position - 1)) is not None:
            files.append(self._on_disk(now[1], change))
        return list(dict.fromkeys(file for file in files if file is not None))

    def _on_disk(self, file: str, change: NodeChange) -> Path | None:
        """file, as change names it, where it is on disk, looked for once; none when it is not there."""
        if file not in self._places:
            path = self._graph.file_on_disk(replace(change, file=file))
            self._places[file] = whole_path(path) if path.is_file() else None
        return self._places[file]

    @staticmethod
    def _kind_of(change: NodeChange) -> type | None:
        # The persistent node is a model node, whose module imports the graph's.
        from harness.graph.persistent_node import PersistentNode

        return PersistentNode.kinds.get(change.node_type)

    def _drawn_or_told(self, drawing: Path, file: Path, shown: list[NodeChange], undone: list[DrawingUndone]) -> bool:
        """Draw drawing from the model the graph holds of file, once for shown, the changes it waits for, and undone, the
        edits undone it still shows; whether it was drawn. A hand edit of it, or a draw that fails, is told once, at the
        first of them, and all of them wait."""
        graph, format = self._graph, self._written.format
        try:
            if undone:
                graph.reads.open_files([file])
            for change in {(each.node_path, each.file): each for each in shown}.values():
                graph.files_reached_by(change, self._written)
            again = DrawnAgain(graph.render_stamps, drawing, Format(format), self._drawings.rendered_by(drawing))
            missed = [kept for change in shown for kept in self._drawn_before(change, drawing)]
            if not undone and len(missed) == len(shown) and all(change.operation == "remove" for change in shown) and all(kept.draws_its_node for kept in missed):
                # Removals alone take their own cells off, every other line as it was, with nothing rendered.
                for kept in missed:
                    again.taken_out(kept, [file])
                return True
            missed = sorted([*missed, *(DrawnBefore.from_said(each.before) for each in undone)], key=lambda before: before.at)
            if again.caught_up(self._drawings.formats_of(drawing), graph, [file], missed):
                return True
            self._told_not_drawn(drawing, f"the graph holds no model of {file.name} to draw", shown, undone)
        except GraphLetGo:
            # The graph's holder let go of it while the drawing rendered: the changes wait for the graph it makes next.
            raise
        except FileChangedOutside as refused:
            edit = HandEdit.of(shown[0] if shown else undone[0].change, refused, format)
            if shown:
                graph.changes.failed(format, edit.said, refused.path, shown[0].position)
            for each in undone:
                graph.changes.undone_not_drawn(each, edit.said)
            graph.failures_told.hand_edit(edit)
        except Exception as raised:  # noqa: BLE001 - told as the format's failed write, so every other drawing is drawn
            self._told_not_drawn(drawing, f"{type(raised).__name__}: {raised}", shown, undone)
        self._synch.failed.update((self._written.key, change.position) for change in (*shown, *(each.change for each in undone)))
        return False

    def _told_not_drawn(self, drawing: Path, why: str, shown: list[NodeChange], undone: list[DrawingUndone]) -> None:
        """Keep why drawing was not drawn, for the first change it waits for and each edit undone it shows, and tell it
        once."""
        for each in undone:
            self._graph.changes.undone_not_drawn(each, why)
        if not undone:
            self._told_failed(shown[0], drawing, why)
            return
        if shown:
            self._graph.changes.failed(self._written.format, why, drawing, shown[0].position)
        self._graph.failures_told.failed(FailedWrite(undone[0].change, self._written.format, str(drawing), f"the change was discarded, and the drawing still shows it: {why}"))

    def _told_failed(self, change: NodeChange, file: Path | str, why: str) -> None:
        """Keep and tell that the format could not write change in file, and why."""
        failed = FailedWrite(change, self._written.format, str(file), why)
        self._graph.changes.failed(failed.format, failed.said, self._graph.file_on_disk(replace(change, file=failed.file)), change.position)
        self._graph.failures_told.failed(failed)

    def _drawn_before(self, change: NodeChange, drawing: Path) -> list[DrawnBefore]:
        """What change kept of what drawing drew before it (*DrawnBefore*), none when it kept nothing of it."""
        places, root = change.written_at, self._root
        kept = [places.drawings.get(self._written.format), *(drawn.get(self._written.format) for drawn in places.other_drawings.values())]
        found = [DrawnBefore.from_said(said) for said in kept if said is not None]
        # One kept before drawings kept the log's position stands at the change before its own.
        return [before if before.at is not None else replace(before, at=change.position - 1) for before in found if whole_path(root / before.drawing) == whole_path(drawing)]

    @property
    def _practice(self):
        return self._graph.practices.named(self._written.practice)

    @property
    def _root(self) -> Path:
        return Path(self._practice.reading.in_graph.source_root)

    @property
    def _drawings(self) -> PracticeDrawings:
        return PracticeDrawings(self._practice, self._root)
