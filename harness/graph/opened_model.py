"""OpenedModel. The file a practice's model was opened from in a session, and how an edit of it is saved: on the own
lines of the nodes the edit changes, in each file the knowledge graph read them from, with the graph taking the change
on its nodes (*MovedInGraph*) rather than reading the files again."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Generic, NoReturn, TypeVar

from harness.graph.drawn_again import DrawnAgain
from harness.graph.file_lines import long_path, text_at
from harness.graph.file_texts import FileChangedOutside
from harness.graph.location import Location
from harness.graph.moved_in_graph import MovedInGraph
from harness.graph.node_lines import NodeLines
from harness.markdown.format import Format
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.change_log import EditTurn
    from harness.graph.graph import Graph, Node
    from harness.guidance.guidance import FidelityGuidance, PracticeGuidance

# The model a practice opens from one file, such as a map or a class model, which a save answers.
Model = TypeVar("Model")


class EditKind(Enum):
    """The one way an edit changes a model, its every other part staying as it was."""

    RENAME = "rename"
    ADDITION = "addition"
    REMOVAL = "removal"
    # What the part's own heading says of it, such as a story's actor or kind.
    HEADING = "heading"
    # A move of the part among the parts beside it, under the same parent, so its path and every other stay as they were.
    MOVE = "move"


@dataclass(frozen=True)
class LinesEdit:
    """An edit written on the own lines of the nodes the graph holds of part: write writes it on each node's lines,
    change has the knowledge graph take it on its nodes (*MovedInGraph*), and also, when given, is another file and what
    writes the edit there, such as another file that names the node by the name an edit changed."""

    part: Any
    nodes: list[Node]
    write: Callable[[NodeLines, Node], bool]
    change: Callable[[MovedInGraph], bool]
    also: tuple[Path, Callable[[], bool]] | None = None
    # Each heading that another file, in the format of the nodes' own lines, writes one of the nodes under, paired
    # with the write of the edit there.
    headings: list[tuple[Location, Callable[[], bool]]] = field(default_factory=list)
    # The one way the edit changes the model when it only renames, adds, removes or moves part among the parts beside
    # it, or says something else of it on its heading (*EditKind*): the model shown then takes the edit in place (``OpenedModel._shown_after``). None for
    # any other edit.
    kind: EditKind | None = None


class FileOfNoFidelity(LookupError):
    """A file asked for as a practice's model that no fidelity of the practice declares, lists or was placed at."""

    def __init__(self, file: str, practice: str) -> None:
        super().__init__(f"FileOfNoFidelity: {file} is a file of no fidelity of the {practice} practice, so it holds no model of it to open")


class OpenedModel(ABC, Generic[Model]):
    """*OpenedModel* is where one practice's model was opened in a session: the file, the session's practice that reads
    and writes it, and the session whose knowledge graph holds the model a view and an agent edit. It owns the writes of
    that file and of the drawings beside it.

    An edit is saved on the own lines of the nodes it changes (*LinesEdit*), in this file and each other file the
    knowledge graph reads them from, and the graph takes the change on its nodes (``moved_in_graph``); an edit no node's
    lines write is refused (``_refused_off_own_lines``), every file left as it was. A practice opens its model as a
    subclass, which says how its model is shown from the graph, how a node's lines are written in each of its files,
    and why an edit is refused."""

    # The edit of the knowledge graph's nodes a save makes once their lines are written; a practice whose reading
    # records more than its parts under each other names its own.
    moved_in_graph: type[MovedInGraph] = MovedInGraph
    # The format of the files an edit writes on a node's own lines; the formats beside them write the node themselves.
    lines_format = Format("markdown")

    def __init__(self, path: Path, session: Any, practice: PracticeGuidance) -> None:
        self._path = whole_path(path)
        self._session = session
        # The session's own practice, the one its graph holds, reads and writes the file.
        self._practice = practice
        # The model last shown, which the tools edit and a save writes; none until it is shown.
        self._model: Model | None = None

    @property
    def graph(self) -> Graph:
        """The session's knowledge graph, whose change log keeps every edit made on the model."""
        return self._session.graph

    @property
    def _taking_turns(self) -> EditTurn:
        """The lock edits of the session's graph take turns by, from keeping a change to writing it, which a model is
        shown under so it is never shown half written."""
        return self._session.graph.changes.taking_turns

    @property
    def file(self) -> str:
        """The file, as a path from the top of the session's checkout, the way its tools name it."""
        return self._session.paths.named_by_tools(self._path)

    @property
    def path(self) -> Path:
        """The file, as a path on disk."""
        return self._path

    @property
    def fidelity(self) -> FidelityGuidance:
        """The fidelity of the session's practice that declares the file. A session that moved the practice's root
        (outputs.<practice>.root) puts the file under that root, so a fidelity whose files the session lists there
        declares it too. A file the session's knowledge graph read the model from is at the fidelity the graph placed
        it at, wherever it lies. A file none of them declares, such as a robot brief asked for as a story map, is
        refused by name (*FileOfNoFidelity*)."""
        # The graph's placement is worked out only when a fidelity's own declaration does not name the file first:
        # working it out reads every node of the practice.
        declaring = (fidelity for fidelity in self._practice.fidelities if fidelity.declared.includes(self.file) or self._lists(fidelity) or fidelity.name == self._placed_at)
        found = next(declaring, None)
        if found is None:
            raise FileOfNoFidelity(self.file, self._practice.key)
        return found

    @property
    def _placed_at(self) -> str:
        """The fidelity the session's knowledge graph placed the file at; empty when it placed it at none."""
        return self._practice.files.fidelity_of(self._path)

    def _lists(self, fidelity: FidelityGuidance) -> bool:
        """Whether the session lists the file among the fidelity's files, which are paths from the project."""
        return any(Path(entry.path).as_posix() == Path(self.file).as_posix() for entries in fidelity.session_output.written.files().values() for entry in entries)

    @property
    def own_format(self) -> Format:
        """The format the file is written in, which reads its extension."""
        return Format(self._practice.formats.reading(self._path))

    @property
    def refusal(self) -> str:
        """Why an edit is not saved; empty when it is."""
        return ""

    @abstractmethod
    def _refused_off_own_lines(self, why: str = "") -> NoReturn:
        """Refuse an edit no file's own lines write yet, leaving every file as it was, by name, saying why when it is
        known: which of a node's lines and the graph did not take it."""

    @abstractmethod
    def _shown_as_held(self) -> Model:
        """The model as the session's knowledge graph holds its file now, without making the graph current first: what
        an edit just made on the graph reads back as, since the graph took the edit in place."""

    def _shown_after(self, edit: LinesEdit) -> Model:
        """The model as the graph holds its file once it took edit, made on the model last shown: made from the graph
        again (``_shown_as_held``), unless a practice has the model shown take an edit that changes only a few parts."""
        return self._shown_as_held()

    def _taken_in_batch(self, edit: LinesEdit, edited: Model) -> Model:
        """The model a batch's edit but its last stands for, edited, as no answer is sent for it: a practice whose model
        shown takes an edit in place keeps it for the next edit of the batch, so that edit's load does not make the
        model from the graph again."""
        return edited

    def _lines_of(self, node: Node) -> NodeLines:
        """The lines node is written on, as its file's format writes them."""
        return NodeLines(node, self._session.graph.file_texts)

    def _save_on_own_lines(self, edit: LinesEdit) -> Model:
        """Write each of the edit's nodes' own lines (its write), and the lines its also writes in another file, such as
        a line naming the node by a name the edit changed, and have the knowledge graph take its change on its nodes rather
        than read the files again; answer the model edited, which the graph now holds, without reading the files back.
        When a node's lines do not write the edit, or the graph cannot take it, every file is put back as it was and
        the edit refused (``_refused_off_own_lines``). A failure met on the way, such as the graph failing as it takes
        the change, puts every file back too before it is passed on: a file left holding an edit no format passed would
        take it again from every replay of the change log (issue #181)."""
        edited, texts = self._model, self._session.graph.file_texts
        with self._taking_turns:
            self._refuse_changed_by_hand()
            paths = self._paths_written(edit)
            before = {path: "".join(texts.of(path)) for path in paths}
            try:
                written = self._written_on_lines(edit)
                if written and self._taken_in_graph(edit, paths):
                    # An edit of a batch but its last sends no answer, so the model is not built again for one: the model
                    # edited stands for it (``_taken_in_batch``).
                    return self._taken_in_batch(edit, edited) if self.graph.answers_put_off else self._shown_after(edit)
            except BaseException:
                self._put_back(before)
                raise
            self._put_back(before)
        self._model = edited
        self._refused_off_own_lines("the knowledge graph could not take the change on its nodes" if written else "a node's own lines did not take the edit")

    def _put_back(self, before: dict[Path, str]) -> None:
        """Write each file of before back as the text it held, and have the graph read them again."""
        texts = self._session.graph.file_texts
        for path, text in before.items():
            texts.write(path, text.splitlines(keepends=True))
        self._session.session_graph.read_again(list(before))

    def _paths_written(self, edit: LinesEdit) -> list[Path]:
        """The files the edit writes: each of its nodes', and its other file."""
        root = Path(self._practice.reading.in_graph.source_root)
        return sorted({whole_path(root / node.source.file) for node in edit.nodes} | {whole_path(root / place.file) for place, _ in edit.headings} | ({edit.also[0]} if edit.also is not None else set()))

    def _written_on_lines(self, edit: LinesEdit) -> bool:
        """Write the edit on each of its nodes' lines and in its other file; whether every one wrote it. Refused when a
        file changed outside since it was kept."""
        wrote = [edit.write(self._lines_of(node), node) for node in edit.nodes] + [write() for _, write in edit.headings] + ([edit.also[1]()] if edit.also is not None else [])
        return all(wrote)

    def _taken_in_graph(self, edit: LinesEdit, paths: list[Path]) -> bool:
        """Have the knowledge graph take the edit's change on its nodes; whether it could."""
        in_graph = self.moved_in_graph(self._practice.reading.in_graph, self._file_in_graph)
        return self._session.session_graph.changed_in_place(paths, lambda: edit.change(in_graph))

    def _file_rewritten(self, path: Path, text: str) -> None:
        """Write path as text through the lines the knowledge graph keeps of the file (*NodeLines* ``rewrite_file`` on
        its File node), so the graph's nodes read from it below the change move with it."""
        texts = self._session.graph.file_texts
        held = self._practice.reading.in_graph.file_node(self._named_in_graph(path))
        if held is None:
            texts.write(path, text.splitlines(keepends=True))
            return
        NodeLines(held, texts).rewrite_file(text)

    def _refuse_changed_by_hand(self) -> None:
        """Refuse the edit when the file changed by hand since the knowledge graph read it (*FileChangedOutside*): the
        model the edit was made on does not hold that change, so writing it would undo it. The node that persists the
        edit tells the chat the hand edit, and the change waits in the log for graph.synch."""
        graph = self._session.graph
        if graph.manifest is not None and graph.manifest.file_key.changed_since_read(self._path) and not graph.files_waiting.edited_as_read(self._path, graph.file_texts.kept_text(self._path)):
            raise FileChangedOutside(self._path, [], text_at(self._path).splitlines(keepends=True))

    @property
    def _file_in_graph(self) -> str:
        """The file as the session's knowledge graph names it (``_named_in_graph``)."""
        return self._named_in_graph(self._path)

    def _named_in_graph(self, path: Path) -> str:
        """path as the session's knowledge graph names a file: a path from the practice's source root."""
        return path.relative_to(whole_path(self._practice.reading.in_graph.source_root)).as_posix()

    def _nodes_read_here(self, part: Any) -> list[Node]:
        """The knowledge graph's node at part's path read from this file, when its own lines are written in it
        (``_nodes_on_own_lines``); none otherwise."""
        return [node for node in self._nodes_on_own_lines(part) if node.source.file == self._file_in_graph]

    def _nodes_on_own_lines(self, part: Any) -> list[Node]:
        """The knowledge graph's nodes at part's path read from a file in the format a node's own lines are written in
        (``lines_format``), as the practice's formats read each file, such as one node's heading in each of two
        documents that hold it; the drawings and code written beside them write it there themselves. None when an edit is
        refused here or part was read at no path."""
        if self.refusal or not part.read_path:
            return []
        return [node for node in self._graph_nodes(part) if node.source is not None and self._holds_own_lines(node.source.file)]

    def _holds_own_lines(self, file: str) -> bool:
        """Whether file, as the knowledge graph names it, is in the format a node's own lines are written in
        (``lines_format``), as the practice's formats read it."""
        return Format(self._practice.formats.reading(Path(self._practice.reading.in_graph.source_root, file))) == self.lines_format

    def _graph_nodes(self, part: Any) -> list[Node]:
        """The knowledge graph's nodes of part, one for each file it is written in: those at the path the model shown
        read it at."""
        return self._practice.reading.in_graph.nodes_at_path(part.read_path)

    def draws_in(self, format: str) -> bool:
        """Whether the session keeps a drawing of the file in format beside it."""
        return long_path(self._drawing_in(format)).is_file()

    def _drawn_over(self, drawing: Path, format: Format, drawn: object, source: Path) -> None:
        """Draw drawn, a model the graph holds of source, the file drawing is drawn from, over drawing in format,
        through the practice's formats, keeping what only the drawing held and the document source is now."""
        graph = self._session.graph
        DrawnAgain(graph.render_stamps, drawing, format).drawn(self._practice.formats, drawn, graph, [source])

    def _drawing_in(self, format: str) -> Path:
        """The drawing in format the session keeps beside the file: where the fidelity declaring the file places it
        (``saved_beside``), else beside the file under its own name in format."""
        placed = self.fidelity.session_output.written.saved_beside(self._path, format)
        return placed if placed is not None else self._path.with_suffix(Format(format).extension)
