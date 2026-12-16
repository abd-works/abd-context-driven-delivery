"""The file a render to a diagram or a document saves beside the source it read."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.actions.render.kept_line_ending import write_keeping_line_ending
from harness.guidance.kept_document import KeptDocument
from cdd_guidance.actions.render.render_result import DroppedCell, KeptMember, Migration, PlaceNotKept, SavedBoard, SavedFile, SavedFiles, UnjoinedNode
from harness.guidance.practice_formats import Rendered, Reshaped
from cdd_guidance.actions.render.rendered_code import RenderHasNoDeclaredPlace
from harness.graph.drawn_places import DrawnPlaces
from harness.graph.saved_graph import SavedGraph
from harness.guidance.declared_outputs import RenderPlacement
from harness.guidance.worked_session import WrittenOutput
from harness.markdown.format import Format
from harness.whiteboard import Whiteboard

if TYPE_CHECKING:
    from harness.guidance.guidance import FidelityGuidance

# The format a Claude Whiteboard board's file is written in, which goes on its board in Claude once written.
CLAUDE_ARTIFACT = "claude_artifact"
# The groups of formats a render saves itself: a diagram, such as a draw.io file or a whiteboard, and markdown. Code goes into the module it
# belongs to, which only the agent knows, so a render to code answers with the code.
SAVED_GROUPS = ("diagram", "markdown")
# The group of formats whose documents are cut at their headings, one file for each section.
_MARKDOWN_GROUP = "markdown"
# The format a sketch is written in: a sketch is no file its fidelity declares, yet it renders to the fidelity's own file.
_SKETCH = "sketch"


class NothingToRender(ValueError):
    """A render was asked to save the file made from a source that holds no text: the file it would save holds
    nothing either, and written over a drawing or a document a person made, it loses their work."""

    def __init__(self, source: Path) -> None:
        super().__init__(f"{source} is empty, so there is nothing to render from it; name the file that holds the content")
        self.source = source


class RenderedSections:
    """The files a render of one of a fidelity's own files saves when the fidelity writes the format as one file for
    each named part (``RenderPlacement.writes_by_section``), such as the modules drawing rendered back to markdown, which
    the modules fidelity writes as one ``{module}/.context/module-context.md`` for each module. The rendered document is
    cut at its top-level headings, ``# src/catalogue``, each heading naming its piece, and each section is saved in the
    file of the fidelity already there that holds that heading, since a folder that only groups modules is carded in its
    parent's file, else at the declared path the heading fills, under the fidelity's root. What only a file already
    there held is kept in it (*KeptDocument*)."""

    @staticmethod
    def cuts(format: Format) -> bool:
        """Whether a render into format can be cut into sections: markdown, whose top-level headings name its pieces. A
        drawing has no headings, so it is saved as one file."""
        return format.group == _MARKDOWN_GROUP

    def __init__(self, root: Path, placement: RenderPlacement, format: Format, written: list[Path]) -> None:
        self._root = root
        self._placement = placement
        self._format = format
        # The fidelity's files in format already there, each with its text, which the render is written onto.
        self._before = {file: file.read_text(encoding="utf-8") for file in written if self._is_declared(file)}

    @property
    def previous(self) -> str:
        """Every file already there, one after another, which the render keeps what people wrote of: a card's own words
        that the drawing does not hold, such as each term's definition."""
        return "\n\n".join(text.rstrip("\n") for text in self._before.values())

    def save(self, rendered: Rendered) -> SavedFiles:
        """Write each section of rendered into its file and answer the files, with what only a file already there held
        kept in it and named as ``migrate``. Every section is placed before any is written, so a render with a section no
        declared path places saves nothing (*RenderHasNoDeclaredPlace*)."""
        placed: dict[Path, list[str]] = {}
        for heading, text in self._sections(str(rendered.content)):
            placed.setdefault(self._file_of(heading), []).append(text)
        migrate: list[Migration] = []
        for file, texts in placed.items():
            kept = KeptDocument(self._format).onto(self._before.get(file, ""), "\n".join(texts))
            file.parent.mkdir(parents=True, exist_ok=True)
            write_keeping_line_ending(file, kept.text)
            migrate += [KeptMember.from_added(file, each, kept.added) for each in kept.kept]
        return SavedFiles(rendered, list(placed), migrate)

    def _is_declared(self, file: Path) -> bool:
        resolved = file.resolve()
        root = self._root.resolve()
        return root in resolved.parents and self._placement.declares(resolved.relative_to(root).as_posix(), self._format)

    def _sections(self, text: str) -> list[tuple[str, str]]:
        """Each top-level heading of text with its section, the lines before the first heading going with the first."""
        lines = text.splitlines()
        starts = [index for index, line in enumerate(lines) if line.startswith("# ")]
        if not starts:
            raise RenderHasNoDeclaredPlace("a document with no heading", self._format, self._placement.paths_in(self._format), "no heading names the piece it is")
        starts[0] = 0
        ends = [*starts[1:], len(lines)]
        return [(self._heading_of(lines[start:end]), "\n".join(lines[start:end]).rstrip("\n") + "\n") for start, end in zip(starts, ends)]

    def _heading_of(self, lines: list[str]) -> str:
        return next(line[2:].strip() for line in lines if line.startswith("# "))

    def _file_of(self, heading: str) -> Path:
        """The file a section headed heading is saved in: the file already there that holds that heading, else the
        declared path the heading fills, under the root."""
        held = next((file for file, text in self._before.items() if f"# {heading}" in text.splitlines()), None)
        if held is not None:
            return held
        place = self._placement.section_place([heading.strip("/")], self._format)
        if place is None:
            raise RenderHasNoDeclaredPlace(f"the section {heading}", self._format, self._placement.paths_in(self._format), "none of them has one named part for the heading to fill")
        return place.under(self._root)


class RenderedFile:
    """The file one render saves: where the fidelity declares the format for a source that is one of its own files, in
    a session; else beside the source, under the name the fidelity writes the format to, or the source's own name in
    the format. It reads the file as it is before the render, so a diagram keeps
    the layout people gave it and a document keeps the words its source does not hold, and it writes the render there. A whiteboard saved this way also answers with the writes
    that put it on its board in Claude."""

    def __init__(self, path: Path, format: Format, source: Format = Format()) -> None:
        self.path = path
        self.format = format
        # The format the render reads, which says whether a document already there is handed to the render.
        self._source = source
        # What the file held before the render, which a diagram keeps the layout of and a whiteboard's writes are made
        # against.
        self._before = path.read_text(encoding="utf-8") if path.is_file() else ""

    @property
    def previous(self) -> str:
        """The file as it was, which the render keeps what people gave of: a diagram's layout, and a document's own
        words that its source does not hold, such as a story map's title and scope when it is written back from its
        drawing. None for a document rendered from a sketch, which is written from the sketch alone, so the sketch's
        wording is never lost to the document it replaces."""
        return "" if self._source.name == _SKETCH and self.format.group != "diagram" else self._before

    @classmethod
    def from_sources(cls, sources: list[Path], source: Format, format: Format, placement: RenderPlacement, written: WrittenOutput | None = None) -> RenderedFile | None:
        """The file a render of sources, written in source, into format saves. For a first source that is one of the
        fidelity's own files, in a session, it is the file the fidelity declares in format for it, where the fidelity
        declares it (``WrittenOutput.saved_beside``, what the fidelity has written in the session): one drawing of every
        module is saved in the root's ``.context``, not in the first module's folder. Otherwise it is beside the first
        source, under the name placement gives it (``RenderPlacement.name_beside``). None for a format a render does
        not save, for a source that is data rather than a document, such as a saved graph, or when no name can be
        given to it without writing over a source. An empty source file raises *NothingToRender*."""
        if format.group not in SAVED_GROUPS or not sources:
            return None
        first = sources[0]
        empty = next((file for file in sources if file.is_file() and not file.read_text(encoding="utf-8", errors="replace").strip()), None)
        if empty is not None:
            raise NothingToRender(empty)
        placed = written.saved_beside(first, format.name) if written is not None and placement.owns(first, source) and first.is_file() else None
        name = placement.name_beside(first, source, format)
        if placed is None and not name:
            return None
        target = placed or (first if first.is_dir() else first.parent) / name
        return None if target in sources else cls(target, format, source)

    @classmethod
    def from_graph(cls, graph_file: Path, fidelity: FidelityGuidance, format: Format) -> RenderedFile:
        """The file a render of a saved graph into a document saves: the path the fidelity declares for format, its one
        named part, such as the realization's ``{scope}``, named for what the graph was read from
        (``SavedGraph.scope_name``). A graph that holds no file of the practice names no scope, and a fidelity that
        declares no such path names no file: both are refused with *RenderHasNoDeclaredPlace*."""
        placement = fidelity.declared.placement
        piece = f"a document from the saved graph {graph_file.name}"
        if not placement.scoped_paths(format) or not fidelity.session_output.roots:
            raise RenderHasNoDeclaredPlace(piece, format, placement.paths_in(format), "none of them names one file with one named part, in a session")
        root = fidelity.session_output.root
        scope = SavedGraph.from_file(graph_file).scope_name(fidelity.practice_guidance.key, placement, root)
        if not scope:
            raise RenderHasNoDeclaredPlace(piece, format, placement.scoped_paths(format), f"the graph holds no file of {fidelity.practice_guidance.key}, so nothing names what fills its named part")
        return cls(placement.place_for_scope(scope, format).under(root), format, Format("graph"))

    def save(self, rendered: Rendered, places: DrawnPlaces | None = None) -> SavedFile:
        """Write the render into the file, and answer with the file rather than its text, so the agent has nothing to
        place; a whiteboard is titled after the file (``Whiteboard.titled_for``), answers with its board and the writes
        that put it there, and keeps in the file the address of the board in Claude the file already there was published
        to under this CDD home, whatever the format's adapter drew; a copy of a published file read under another CDD home,
        such as a test sandbox's, keeps no address, so it is published as a board of its own (``Whiteboard.board_in``).
        What only the file already there held is put back first (*KeptDocument*), and named in the answer as
        ``migrate``, each with the file, for whoever decides where it belongs, with each node the render wrote that joined
        no node of the file (``Rendered.unjoined``), and each card or bar whose place a person gave the render did not
        keep, as places, which keep where each was last drawn, tell it (*DrawnPlaces*); a render in no session has no
        such record."""
        kept, text = self._kept_onto_before(rendered)
        on_a_board = self._is_board_file
        board = Whiteboard.board_in(self._before, self.path) if on_a_board else ""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        write_keeping_line_ending(self.path, text)
        put_back = (places or DrawnPlaces()).redrawn(self.path, self._before, text, rendered.placed)
        migrate: list[Migration] = [*(KeptMember.from_added(self.path, each, kept.added) for each in kept.kept), *(DroppedCell(self.path, each) for each in kept.dropped), *(UnjoinedNode(self.path, name) for name in rendered.unjoined), *(PlaceNotKept(self.path, each) for each in put_back)]
        if not on_a_board:
            return SavedFile(rendered, self.path, migrate)
        return SavedBoard(rendered, self.path, migrate, board, self._board_writes(board, text), Whiteboard.title_of(self.path))

    @property
    def _is_board_file(self) -> bool:
        """Whether the file is a Claude Whiteboard board's: a Claude artifact kept as a .whiteboard file, which goes on
        its board in Claude once written."""
        return self.format.name == CLAUDE_ARTIFACT and self.path.suffix == Whiteboard.SUFFIX

    def _board_writes(self, board: str, content: str) -> list:
        """The store writes that turn the board kept for the file into the board just saved: against the file as it was
        when a board is kept, since that is what the board last had from it; the whole board for a new one."""
        before = Whiteboard.from_text(self._before) if board and self._before else None
        return Whiteboard.from_text(content).batches(before)

    def written_text(self, rendered: Rendered) -> str:
        """The text a save of rendered writes into the file (``save``), worked out without writing it: what a render
        is compared with before it is let draw over a drawing no tool marked (card 31469da3fb10)."""
        return self._kept_onto_before(rendered)[1]

    def _kept_onto_before(self, rendered: Rendered) -> tuple[Reshaped, str]:
        """rendered with what only the file already there held put back, and the text that is written: a whiteboard
        titled after the file and keeping the board it was published to."""
        kept = KeptDocument(self.format, rendered.layout_kept, self.path, rewritten=rendered.rewritten).onto(self._before, str(rendered.content))
        if not self._is_board_file:
            return kept, kept.text
        titled = Whiteboard.titled_for(kept.text, self.path)
        return kept, Whiteboard.published_to(titled, Whiteboard.board_in(self._before, self.path))

