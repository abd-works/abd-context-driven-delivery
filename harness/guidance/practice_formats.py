"""The formats one practice reads and writes, each through its adapter, and the render that converts between them."""
from __future__ import annotations

import copy
import importlib
import inspect
import json
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any, NamedTuple, Protocol, Self

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED
from harness.guidance.documents import document_in
from harness.guidance.cells_placed import CellsPlaced, PlacesGathered
from harness.guidance.rewritten_lines import RewrittenLines
from harness.guidance.unjoined_nodes import UnjoinedNodes
from harness.guidance.worked_session import NamedPaths, WorkedSession
from harness.installation.data_class import data_field, data_of
from harness.markdown.format import Format, SourceDocument
from harness.process.texts_waiting import read_as_text, text_waiting

if TYPE_CHECKING:
    from harness.guidance.declared_outputs import DeclaredOutputs
    from harness.guidance.guidance import FidelityGuidance, PracticeGuidance

# Text or data a format's adapter parses: a document's text, a code format's tree of files by path, or nothing.
TextOrData = str | bytes | dict[str, Any] | list[Any] | None


class DrawnPart(NamedTuple):
    """One part of a model as its drawings show it: the path the knowledge graph holds its node at, its name, and
    everything else of it a drawing shows, such as a story's kind and its actor (``PracticeFormats.drawn_parts``)."""

    path: str
    name: str
    shown: tuple[str, ...] = ()


class PartDrawnWhole(Exception):
    """A part of a model drawn alone over the drawing reads back as another part, as when a card kept where a person
    left it now sits under another bar: the drawing is drawn whole instead, which lays out again every part that reads
    back otherwise (``PracticeFormats.part_drawn_alone``)."""


class AdapterChosenByFidelity(ValueError):
    """The adapter of a format each fidelity of a practice names its own of, such as UX's ``claude_artifact``, a
    whiteboard at the information architecture and a design canvas at the mockup, was asked for with no fidelity: only
    the practice's formats at a fidelity (``PracticeFormats.at``) say which adapter draws it."""

    def __init__(self, format: str, fidelities: Iterable[str]) -> None:
        self.format = format
        self.fidelities = tuple(fidelities)
        super().__init__(f"{format} is drawn by the adapter of each fidelity ({', '.join(self.fidelities)}); ask the formats at the fidelity")


class NoFidelityDrawsFile(ValueError):
    """A file of a format each fidelity of a practice draws with an adapter of its own, such as a ``.whiteboard`` file of
    UX's Claude artifact, was asked for its adapter, and no fidelity of the practice declares it or a file of its kind,
    so nothing says whether a whiteboard or a design canvas draws it."""

    def __init__(self, file: str, format: str) -> None:
        self.file = file
        self.format = format
        super().__init__(f"No fidelity of the practice declares {file} or a file like it, so no adapter of {format} draws it")


class ObjectModel(Protocol):
    """A practice's object model, which a format's adapter reads from text and renders back to it: it names the kind of
    model it is (``semantic_type``)."""

    def semantic_type(self) -> str:
        """The kind of model this is, such as a story map or a class model."""


# Hears each file a read takes, by its path from the project, as it is read.
OnFile = Callable[[str], None] | None


@dataclass(frozen=True)
class Written:
    """What a format's adapter is handed of the file a render is written to: the file as it is now (``previous``), whose
    layout a drawing keeps and whose own words a document keeps, and the folder the files it links to are in
    (``folder``). A format written as several files, such as story tests in code, is handed each file's text by its
    path. It is the part of a *RenderRequest* an adapter is allowed to see, so no adapter is handed the fidelity. For a
    file the session's knowledge graph reads as a model, such as a UX map's board, it carries the model the graph holds
    of the file (``held``), so the adapter keeps what the file holds without reading it again."""

    previous: str | dict[str, str] = ""
    folder: Path | None = None
    held: Any = None

    def model_written_over(self, adapter: FormatAdapter) -> Any:
        """The model of the file written over: the one the knowledge graph holds of it, else, for a render made with no
        graph, such as one in no session, previous read by adapter."""
        return self.held if self.held is not None else adapter.parse(self.previous)


class FormatAdapter:
    """One format's adapter, the one contract every format of every practice meets: it reads text into the practice's
    object model (``parse``), opens a file (``read_file``), renders a model back in its format (``render``), and may
    write a render onto a file already there (``reshape``). Each practice's domain root extends it, so a format that
    cannot be opened, or renders by a shape of its own, cannot be written."""

    def parse(self, text: TextOrData, file: str = "") -> Self:
        """The model text holds; read from file, each node names that file."""
        raise NotImplementedError(f"{type(self).__name__} reads no text")

    def render(self, model: ObjectModel, written: Written = Written()) -> Any:
        """model written in this format, onto the file as written holds it."""
        raise NotImplementedError(f"{type(self).__name__} writes no text")

    def read_file(self, path: Path, project: Path, on_file: OnFile = None) -> Self:
        """The model the file at path holds, its nodes naming the file as a path from project; on_file hears the file
        as it is read. By default, the file's text parsed, then placed in the file (``placed_in``)."""
        file = named_from(project, path)
        if on_file is not None:
            on_file(file)
        waiting = text_waiting(Path(path))
        text = Path(path).read_text(encoding="utf-8") if waiting is None else read_as_text(waiting)
        return self.parse(text, file).placed_in(file, text)

    def reads_file(self, file: Path, text: str) -> bool:
        """Whether file, which holds text, is one this format writes: many files share an ending, so each format says
        which of them are its own. A format that says nothing reads none."""
        return False

    def placed_in(self, file: str, text: str) -> Self:
        """This model, read from text, the file called file, holding where it was read; a model that names no file of
        its nodes holds nothing more."""
        return self


    def reshape(self, rendered: str, existing: str) -> Reshaped | None:
        """rendered written onto existing, the text a file holds now, keeping every line it has; none for a format that
        leaves that writing to the Render action."""
        return None

    def document_kept_in(self, text: str) -> SourceDocument | None:
        """The document a file of this format holds hidden, which it was drawn from; none for a format that keeps none,
        as every format but a drawing (``harness.drawio.KeepsDocumentInDrawing``, ``harness.whiteboard.KeepsDocumentOnBoard``)."""
        return None

    def keeping(self, rendered: Any, document: SourceDocument) -> Any:
        """rendered, in this format, keeping document hidden; as it is for a format that keeps no document."""
        return rendered

    def draws_links_of(self, model: ObjectModel) -> bool:
        """Whether this format draws model with links to the files its parts are written in, which only a model drawn
        from the knowledge graph carries; a format that draws none says no."""
        return False

    def draws_links_from(self, files: list[Path]) -> bool:
        """Whether this format draws a render of files with links, so the render draws the model the knowledge graph
        holds of them; a format that draws none says no."""
        return False


def named_from(project: Path, path: Path) -> str:
    """path as a path from project, with forward slashes; as given when it is not under project."""
    resolved = Path(path).resolve()
    try:
        return resolved.relative_to(Path(project).resolve()).as_posix()
    except ValueError:
        return Path(path).as_posix()


PREVIEW_LENGTH = 40
"""How much of a render's content its ``repr`` shows: enough to tell two renders apart in a failing spec's message."""

# The format a model drawn from the knowledge graph crosses to a render's worker process in, unless its practice says
# otherwise; and the group of formats a person draws, which the graph reads from the document beside a drawing.
_DRAWN_FORMAT = Format("json")
_DIAGRAMS = "diagram"

UNLINKED = (
    "Drawn without links: every link comes from the session's knowledge graph, and it holds no node of what was "
    "rendered (a sketch, text sent inline, a render in no session, or a file the graph does not read)."
)
"""What a render that draws links says when it drew none, since no node of the knowledge graph made what it drew."""
UNLINKED_PARTS = "Drawn without links: {parts}. No node of the knowledge graph is written where each is, and every link comes from the graph."
"""What a render drawn from the knowledge graph says of the parts it drew without a link: none of its nodes is at their place."""


class Rendered:
    """What a format's adapter and a fidelity answer for a render: the content in the format written. It writes itself
    as the two fields a render has always answered, ``format`` and ``content``. A render that placed the cells of the
    drawing it is saved onto itself says so (``layout_kept``), drawn in the server or by a worker process (``answer``),
    since a save not told puts every cell back where the drawing had it. It names the nodes it wrote that joined no node
    of the file it was written over (``unjoined``), the lines of that file it wrote again in other words
    (``rewritten``), and the cards, bars and lanes it placed on a drawing (``placed``)."""

    def __init__(self, format: Format, content: Any, layout_kept: bool = False, unlinked: str = "", unjoined: tuple[str, ...] = (), rewritten: tuple[str, ...] = (), placed: CellsPlaced | None = None) -> None:
        self._format = Format(format)
        self._placed = placed
        self._content = content
        self._layout_kept = layout_kept
        self._unlinked = unlinked
        self._unjoined = tuple(unjoined)
        self._rewritten = tuple(rewritten)

    @property
    def placed(self) -> CellsPlaced | None:
        """What the adapter says of the cards, bars and lanes it placed on a drawing, which tells whoever writes it what
        of a person's places it did not keep (``harness.graph.drawn_places``); none for a format that says nothing."""
        return self._placed

    @property
    def rewritten(self) -> tuple[str, ...]:
        """Each line of the file it was written over that it wrote again in other words (``RewrittenLines``), such as
        the heading of a story renamed in a drawing: the save keeps none of them apart, since a rename is a move; and, for a
        draw.io drawing, the id of each cell it takes off."""
        return self._rewritten

    @property
    def unjoined(self) -> tuple[str, ...]:
        """The name of each node the render wrote that carries no identity and stands at no place of a node the file
        it was written over held, so it took none of that file's words (``UnjoinedNodes``); empty when every node joined."""
        return self._unjoined

    @property
    def unlinked(self) -> str:
        """Why a render that draws links drew none (``UNLINKED``), or which of them it drew without; empty for one that
        drew its links, or draws none."""
        return self._unlinked

    @property
    def layout_kept(self) -> bool:
        """Whether the render already placed each cell of the drawing it is saved onto, where that drawing had it or
        moved over to make room for a cell it added, so the save leaves each where the render put it."""
        return self._layout_kept

    @property
    @data_field
    def format(self) -> Format:
        return self._format

    @property
    @data_field
    def content(self) -> Any:
        """The text written; for a format written as several files, each file's text by its path."""
        return self._content

    @classmethod
    def from_data(cls, data: dict[str, Any]) -> Rendered:
        """A render as its two fields wrote it, with what the answer a render's worker process writes (``answer``) says
        beside them: whether it placed the drawing's cells itself, why it drew no links, the nodes it joined to nothing,
        the lines it wrote again in other words, and the cells it placed."""
        return cls(Format(data["format"]), data["content"], layout_kept=bool(data.get("layout_kept")), unlinked=str(data.get("unlinked") or ""), unjoined=tuple(data.get("unjoined") or ()), rewritten=tuple(data.get("rewritten") or ()), placed=CellsPlaced.from_data(data["placed"]) if data.get("placed") else None)

    @property
    def answer(self) -> dict[str, Any]:
        """What a render's worker process writes back: its two fields, whether it placed the drawing's cells itself, why
        it drew no links, the nodes it joined to nothing, the lines it wrote again in other words, and the cells it
        placed."""
        return {**data_of(self), "layout_kept": self._layout_kept, "unlinked": self._unlinked, "unjoined": list(self._unjoined), "rewritten": list(self._rewritten), "placed": self._placed.data if self._placed is not None else None}

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Rendered) and (self._format, self._content) == (other._format, other._content)

    def __repr__(self) -> str:
        return f"Rendered({self._format!r}, {str(self._content)[:PREVIEW_LENGTH]!r})"


class KeptMark:
    """What marks a member kept in a file though its model no longer holds it. Every format that writes a render onto a
    file already there, and the Render action, write these words and read them back, so a later render leaves the
    member be: the one definition of the words, of the test that a member is marked already, and of the marking line
    that names a member and says what to do with it."""

    WORDS = "no longer in the model"

    def marks(self, lines: Iterable[str] | str) -> bool:
        """Whether lines, the lines above a member or its text, say it is no longer in the model."""
        return self.WORDS in lines if isinstance(lines, str) else any(self.WORDS in line for line in lines)

    def line_for(self, member: str, then: str) -> str:
        """The marking line a reshaper writes above member, saying it is no longer in the model and what to do: then."""
        return f"---- {self.WORDS}: {member}. {then} ----"


KEPT_MARK = KeptMark()
"""The one mark every format and the Render action write and read."""


@dataclass(frozen=True)
class Reshaped:
    """A rendered shape written onto the text a file already holds, as a format's adapter answers it from
    ``reshape(rendered, existing)``: the text to save, which holds every line existing held, the members only the
    existing file holds, kept in the text and marked as no longer in the model (``Cart.empty``), the members only the
    render holds, added empty (``Cart.add_line``), the members whose opening line the render writes otherwise, and how
    many lines were set apart below the text, where a file whose members a render cannot place keeps what only it held.
    A format with no ``reshape`` leaves the writing to the Render action."""

    text: str
    kept: list[str]
    added: list[str]
    # Each member both hold whose opening line the render writes otherwise than the file, with the render's line
    # (``Cart.total``: ``def total(self, tax: int) -> int:``); the file's own line stays in the text.
    changed: dict[str, str] = field(default_factory=dict)
    # The lines kept below the text under one line saying they are no longer in the model.
    set_apart: int = 0
    # Each cell of a drawing already there that the render left out, since it drew the same words under another name,
    # with why: nothing the file held leaves it unnamed.
    dropped: list[str] = field(default_factory=list)

    @property
    def left_to_move(self) -> list[str]:
        """What waits in the text for a person or an agent to move: each member kept, then, when lines were set apart,
        how many."""
        return [*self.kept, *([f"{self.set_apart} line(s) set apart"] if self.set_apart else [])]


class ExistingText:
    """The text a file holds before a render is written onto it: the check that the text to save loses none of its
    lines, written once for every reshaper, and the lines only it holds set apart below a rendered shape that cannot
    place them."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.lines = text.splitlines()

    def lines_not_in(self, text: str) -> list[str]:
        """Each line this text holds, blank lines aside, that text has nowhere: the lines a render would lose. Each line
        text writes, the same or inside a longer one of its own, is one copy, so a line this text writes twice, such as
        `+ said: str` on two class cards, that text writes once is lost once, whether text writes it alone or within
        `<< composition >> + said: str`; and a bare `---` this text writes more times than text writes it, alone or in a
        table rule, is lost for each one more. A line of text this text writes the same is this text's own and holds no
        shorter line besides, so a lone `|` under a table row both write, or `+ said: str` beside the
        `<< composition >> + said: str` both write, is lost; and text is searched for a line inside a longer one only
        once every line written the same is counted, so a text the render writes again line for line costs one pass."""
        left = Counter(kept.strip() for kept in text.splitlines())
        unmatched = []
        for line in (each for each in self.lines if each.strip()):
            if left[line.strip()]:
                left[line.strip()] -= 1
            else:
                unmatched.append(line)
        return self._not_inside(unmatched, left) if unmatched else []

    def _not_inside(self, unmatched: list[str], left: Counter[str]) -> list[str]:
        """Each of unmatched, the lines of this text the other writes nowhere the same, that no line of the other left
        over holds inside it; each line left over, as many times as left counts it, holds one copy of each shorter line
        inside it."""
        inside: dict[str, int] = {}
        lost = []
        for line in unmatched:
            stripped = line.strip()
            if stripped not in inside:
                inside[stripped] = sum(count for kept, count in left.items() if count and stripped in kept)
            if inside[stripped]:
                inside[stripped] -= 1
            else:
                lost.append(line)
        return lost

    def set_apart_below(self, rendered: str, comment: str) -> Reshaped:
        """The rendered shape, then the lines only this text holds as comments under one line saying so; lines an
        earlier render set apart are carried over as they are, so a second render changes nothing."""
        marked = next((index for index, line in enumerate(self.lines) if KEPT_MARK.marks(line)), len(self.lines))
        carried = self.lines[marked + 1:]
        unplaced = ExistingText("\n".join(self.lines[:marked])).lines_not_in(rendered)
        apart = carried + [f"{comment} {line}" for line in unplaced]
        if not apart:
            return Reshaped(rendered, [], [])
        heading = f"{comment} ---- {KeptMark.WORDS}: the lines below were in this file and the render did not write them. Move each into the member it belongs to, then delete it. ----"
        return Reshaped("\n".join([*rendered.splitlines(), "", heading, *apart]) + "\n", [], [], set_apart=len(apart))


class OutlinedMember:
    """One member of a file a reshaper outlines, such as a class, an operation, a describe block, or a component's
    hook: its name, where the comments above it start (``lead``), where its own lines start and end, and its indent.
    Each reshaper reads its own language into it; the record and the marker are what they share."""

    def __init__(self, name: str, lead: int, start: int, end: int, indent: str = "") -> None:
        self.name = name
        self.lead = lead
        self.start = start
        self.end = end
        self.indent = indent


def lead_of(lines: list[str], start: int, indent: str, marks: tuple[str, ...], floor: int = 0) -> int:
    """The first of the lines written directly above the line at start, at indent, that open with one of marks, such as
    a comment or a decorator, going no higher than floor; start when none are: where an *OutlinedMember*'s lead is."""
    lead = start
    while lead > floor and lines[lead - 1].startswith(indent) and lines[lead - 1][len(indent):].startswith(marks):
        lead -= 1
    return lead


# What a render converts: text or data in a source format, an object model, or the practice itself, whose own model is
# read from the code of the session it works in.
type RenderContent = TextOrData | ObjectModel | PracticeGuidance


class NoFormatReads(ValueError):
    """A practice was asked for the model of a file none of its formats reads, such as a ``.png`` for Clean
    Engineering. Callers pick files by ``suffixes``, so a file outside them is a broken call."""

    def __init__(self, practice: PracticeGuidance, file: Path) -> None:
        super().__init__(f"No {type(practice).__name__} format reads {file.name}")
        self.file = file


class SourceFormatNotSet(ValueError):
    """A render was asked to read text or data with no format named for it, and the fidelity it works at works in
    none, so nothing says which adapter reads it."""

    def __init__(self, practice: PracticeGuidance) -> None:
        super().__init__(f"source format is not set for {type(practice).__name__}")
        self.practice = practice


@dataclass(frozen=True)
class RenderRequest:
    """One render: the format to write, the content to render and the format it is in, the target file as it is now,
    the folder the files it links to are in, and the fidelity the render works at. The formats are made once, when the
    request is. Practices are shared between the calls of a session, so the request, not the practice, carries what one
    call renders at: its fidelity names the Clean Engineering companion that writes a practice's code, and the format
    content is in when the call names none."""

    format: Format
    content: RenderContent = ""
    source: Format = Format()
    previous: str = ""
    folder: str = ""
    fidelity: FidelityGuidance | None = None
    # The model the session's knowledge graph holds of what is rendered, each part carrying its links, which the render
    # draws in place of the model content reads to; none when the graph holds no node of it, or the format draws no link.
    drawn: ObjectModel | None = None
    # The target file, whose text is previous; and the model the session's knowledge graph holds of it, which the render
    # keeps what the file holds by in place of reading it again; none when the graph reads no model from the file.
    written_over: str = ""
    held: ObjectModel | None = None

    @property
    def source_format(self) -> Format:
        """The format content is in: the one the call names, else the one the fidelity it works at works in."""
        return self.source or (self.fidelity.format if self.fidelity is not None else Format())

    @property
    def companion(self) -> FidelityGuidance | None:
        """The Clean Engineering fidelity that accompanies the fidelity this render works at; none when it has none."""
        return self.fidelity.clean_engineering if self.fidelity is not None else None

    @property
    def written(self) -> Written:
        """What the adapter that writes this render is handed: the target file as it is now and the folder the files it
        links to are in."""
        return Written(self.previous, Path(self.folder) if self.folder else None, self.held)

    @classmethod
    def from_files(cls, fidelity: FidelityGuidance, format: str, paths: NamedPaths, source: str | None = None, previous: str = "", written_over: Path | None = None) -> RenderRequest:
        """The render of the files at paths into format at fidelity, with what it converts read from them, read from the
        project of the session its practice works in, in source, else in the format the fidelity works in. previous is
        the target file as it is now, whose layout a diagram keeps, and written_over is where it is. A format that draws
        links, such as a story map linking to each story's file, draws the model the session's knowledge graph holds of
        the files, whose parts carry their links, written from the folder the first path is, or sits in; and a target the
        graph reads a model from is kept by that model (``graph_drawn``)."""
        folder = _folder_holding(paths, fidelity.practice_guidance.session)
        request = cls(Format(format), source=Format(source), previous=previous, folder=folder, fidelity=fidelity, written_over=str(written_over or ""))
        formats = fidelity.formats
        drawn = formats.graph_drawn(paths, request)
        return replace(drawn, content=formats.read(paths, drawn))

    def render(self) -> Rendered:
        """What this request renders to, through the formats of its fidelity's practice."""
        if self.fidelity is None:
            raise ValueError("a render request renders at a fidelity, and this one names none")
        return self.fidelity.formats.render(self)

    def _keeping_sketch_wording(self) -> RenderRequest:
        """This request, keeping a sketch's own wording when it renders a sketch to a document format: the sketch is the
        file as it is now. Code is never read from a sketch, so a render to code keeps the request as it is."""
        content = self.content
        from_sketch = self.source == "sketch" and isinstance(content, str) and content.strip()
        if not from_sketch or self.format.is_code:
            return self
        return replace(self, previous=self.previous or content)


class PracticeFormats:
    """The formats one practice reads and writes, each through the adapter the practice was made with. It makes each
    adapter once and keeps it, picks the format that reads a file, and turns a RenderRequest into output. A practice
    with no adapters of its own has the Clean Engineering companion of the fidelity a render works at render for it.

    A practice whose formats read or convert in a way of their own, such as DDD's map that writes itself into a class
    model, names its own kind of formats (``PracticeGuidance.formats_type``)."""

    def __init__(self, practice: PracticeGuidance, adapters: dict[str, Any]) -> None:
        self._practice = practice
        # Each adapter as the practice names it: its class, or the module and class name it is imported from on first
        # use; for a format each fidelity draws with an adapter of its own, the adapter of each fidelity by its name.
        self._named = {Format(name): adapter for name, adapter in adapters.items()}
        self._chosen_by_fidelity = frozenset(name for name, adapter in self._named.items() if isinstance(adapter, dict))
        # The fidelity these formats are drawn at (``at``); none for the practice's own formats.
        self._fidelity = ""
        # The practice's own formats, which every copy at a fidelity (``at``) was made from.
        self._whole = self
        # Each adapter imported and each made, by its format and, for a format chosen by fidelity, the fidelity: the
        # formats at each fidelity share them with the practice's own, so an adapter every fidelity shares is made once.
        self._classes: dict[tuple[Format, str], Any] = {}
        self._made: dict[tuple[Format, str], Any] = {}
        self._at: dict[str, PracticeFormats] = {}
        # The format each ending names, by the adapters' attribute that lists the endings (``_naming``).
        self._by_ending: dict[tuple[str, str], Format | None] = {}

    def at(self, fidelity: str) -> Self:
        """These formats as the fidelity named fidelity draws them: each format whose adapter each fidelity names drawn
        by that fidelity's, and left out where it names none, every other adapter the practice's own. The same formats
        each time; the practice's own formats when no format is chosen by fidelity."""
        whole = self._whole
        if not whole._chosen_by_fidelity or self._fidelity == fidelity:
            return self
        if fidelity not in whole._at:
            drawn = copy.copy(whole)
            drawn._fidelity = fidelity
            drawn._by_ending = {}
            drawn._named = {name: adapter.get(fidelity) if name in whole._chosen_by_fidelity else adapter for name, adapter in whole._named.items()
                            if name not in whole._chosen_by_fidelity or fidelity in adapter}
            whole._at[fidelity] = drawn
        return whole._at[fidelity]

    def chosen_by_fidelity(self, format: str) -> bool:
        """Whether each fidelity names its own adapter of format, such as UX's Claude artifact, drawn as the whiteboard
        at the information architecture and as the design canvas at the mockup."""
        return Format(format) in self._chosen_by_fidelity

    def writing(self, file: str) -> Self:
        """These formats as the fidelity that declares file, a path from the project's root, draws them (``at``), so a
        .whiteboard file of UX's information architecture is drawn by its whiteboard; the practice's own formats when no
        format is chosen by fidelity or no fidelity writes a file like it. A file no fidelity declares, such as a board
        saved beside its map under the map's own name, is drawn by the fidelity that declares a file of its kind, a
        .whiteboard for the IA's whiteboard."""
        if not self._chosen_by_fidelity or self._fidelity:
            return self
        fidelities = list(self._practice.fidelities)
        declaring = next((fidelity for fidelity in fidelities if fidelity.declared.includes(file)), None)
        suffix = PurePosixPath(file).suffix
        alike = declaring or next((fidelity for fidelity in fidelities for format in self._chosen_by_fidelity
                                   if any(path.endswith(suffix) for path in fidelity.declared.paths_in(format.name))), None)
        if alike is None and self.chosen_by_fidelity(Format.from_extension(suffix)):
            raise NoFidelityDrawsFile(file, Format.from_extension(suffix).name)
        return self.at(alike.name) if alike is not None else self

    def _key(self, format: Format) -> tuple[Format, str]:
        return (format, self._fidelity if format in self._chosen_by_fidelity else "")

    def _classes_of(self, format: Format) -> list[Any]:
        """Every adapter class format is drawn by: its own, or, for the practice's formats of a format chosen by
        fidelity, each fidelity's."""
        if self._fidelity or format not in self._chosen_by_fidelity:
            return [self.adapter_class(format)]
        return [self.at(fidelity).adapter_class(format) for fidelity in self._named[format]]

    def __contains__(self, format: str) -> bool:
        return Format(str(format)) in self._named

    def __iter__(self) -> Iterator[Format]:
        return iter(self._named)

    def __len__(self) -> int:
        return len(self._named)

    @property
    def supported(self) -> frozenset[Format]:
        """The formats its adapters read and write; none for a practice that has no adapters of its own."""
        return frozenset(self._named)

    def lacking(self, declared: DeclaredOutputs) -> list[str]:
        """What these formats lack of the outputs a fidelity declares, each named, such as ``drawio: no adapter``: a
        declared format with no adapter, or with an adapter that reads no text or writes none. An output named for
        what it holds, such as the story map's ``thin_slice``, is asked for the format of each of its files
        (``thin_slice (whiteboard): no adapter``). A fidelity that declares a format nothing reads and writes offers a
        person a choice that answers nothing, so the gap is named before anyone picks it."""
        found: list[str] = []
        for output in declared.outputs:
            if output in self or Format(output).is_offered:
                found += [f"{output}: {gap}" for gap in self._gaps_of(Format(output))]
            else:
                found += [f"{output} ({format}): {gap}" for format in declared.formats_written_in(output) for gap in self._gaps_of(format)]
        return found

    def _gaps_of(self, format: Format) -> list[str]:
        """What the adapter of format cannot do: nothing is there, it reads no text, or it writes none."""
        if format not in self:
            return ["no adapter"]
        adapter = self.adapter_class(format)
        made_as = adapter if inspect.isclass(adapter) else type(adapter)
        reads = getattr(made_as, "parse", FormatAdapter.parse) is not FormatAdapter.parse
        writes = getattr(made_as, "render", FormatAdapter.render) is not FormatAdapter.render
        return [gap for gap, held in (("its adapter reads no text", reads), ("its adapter writes no text", writes)) if not held]

    def adapter_class(self, format: str) -> type[FormatAdapter] | FormatAdapter:
        """The adapter of format as the practice names it, imported once; raises ValueError for a format it has none
        for."""
        format = Format(format)
        if format not in self._named:
            raise ValueError(f"Unsupported format {str(format)!r}. Choose from: {sorted(self._named)}")
        if format in self._chosen_by_fidelity and not self._fidelity:
            raise AdapterChosenByFidelity(format, self._named[format])
        key = self._key(format)
        if key not in self._classes:
            named = self._named[format]
            self._classes[key] = getattr(importlib.import_module(named[0]), named[1]) if isinstance(named, tuple) else named
        return self._classes[key]

    def adapters_of(self, format: str) -> list[FormatAdapter]:
        """Every adapter that draws format: its one adapter, or, for a format each fidelity draws with an adapter of its
        own, the adapter of each fidelity that names one."""
        format = Format(format)
        if self._fidelity or not self.chosen_by_fidelity(format):
            return [self.adapter(format)]
        return [self.at(fidelity).adapter(format) for fidelity in self._named[format]]

    def adapter(self, format: str) -> FormatAdapter:
        """The adapter of format, made once on first use and kept: every render and every read through it uses the
        same one."""
        format = Format(format)
        key = self._key(format)
        if key not in self._made:
            self._made[key] = self._made_adapter(format)
        return self._made[key]

    @property
    def adapter_settings(self) -> dict[str, Any]:
        """What an adapter's constructor is handed when it takes it: the folder the practice writes its tests under."""
        return {"tests_root": self._practice.default_workspace_folder}

    def reading(self, file: Path) -> Format | None:
        """The format whose adapter reads the file's extension, such as ``python`` for ``cart_spec.py``; none when none
        does. A format whose adapter names no ``suffixes`` reads no file by its extension."""
        return self._naming(file, "suffixes")

    def _naming(self, file: Path, endings: str) -> Format | None:
        """The first format an adapter of which lists file's extension among its endings, an attribute of it. Worked out
        once for each extension: one edit of a class asks it of every node of the graph, and asking each adapter again
        took a fifth of the edit (card 33c0429ed024)."""
        asked = (endings, file.suffix.lower())
        if asked not in self._by_ending:
            self._by_ending[asked] = next((name for name in self._named if any(asked[1] in getattr(adapter, endings, ()) for adapter in self._classes_of(name))), None)
        return self._by_ending[asked]

    def written_with(self, file: Path) -> Format | None:
        """The format whose documents are written with the file's extension: the one that reads it by its extension
        (``reading``), else one whose adapter names the extension among its ``document_suffixes``, the endings of the
        files a practice finds by their path rather than by scanning for every file with that ending, as UX finds its
        map at ux.json rather than reading every .json file; none when no format does."""
        return self.reading(file) or self._naming(file, "document_suffixes")

    def reading_with(self, file: Path, others: Iterable[PracticeGuidance]) -> Format | None:
        """The format these formats write the file with (``written_with``), else the one among the formats of others, in
        their order, that reads it: a Stories acceptance test in ``.ts`` is read by no Stories format, but by another
        practice's TypeScript model. None when no practice reads it. The graph names a node's file language by it, so a
        UX node read from ux.json is placed under ``json``, and the catalog an example's."""
        found = (practice.formats.reading(file) for practice in others)
        return self.written_with(file) or next((name for name in found if name is not None), None)

    def for_file(self, file: Path) -> FormatAdapter:
        """A new model of the format that reads file (``reading``). Raises *NoFormatReads* when none of them reads it."""
        name = self.reading(file)
        if name is None:
            raise NoFormatReads(self._practice, file)
        return self.adapter_class(name)()

    @property
    def suffixes(self) -> frozenset[str]:
        """Every file extension one of these formats reads, such as ``.py`` and ``.ts``: the files the practice's graph
        reading reads, the same table ``for_file`` picks a format from."""
        return frozenset(suffix for name in self._named for adapter in self._classes_of(name) for suffix in getattr(adapter, "suffixes", ()))

    # Whether a render written over a file whose whole model the graph's reading holds keeps what the file holds by that
    # model (``Written.held``) rather than by reading the file again, as UX's map does. The graph holds the model of a
    # fidelity's current format alone (CDR 0006), so a target in a render format is read from disk.
    keeps_target_by_graph = False
    # Whether the graph's reading of this practice keeps the whole model code files write, their classes, members,
    # signatures and relationships, so a render of code takes that model and never reads the code itself.
    graph_holds_code = False
    # Whether a drawing of this practice, drawn again after a rename or a removal, is rendered onto the drawing as it is,
    # its adapter finding each cell a person placed by the id the drawing gives it (*DrawnPaths* ``held_id``), as Clean
    # Engineering's class diagrams keep each card's place and each arrow's route; else onto no drawing, as for UX, whose
    # render onto a drawing keeps each screen, region and control only the drawing holds, so the old name would stay
    # drawn beside the new (card 7d05ab79fe6c).
    draws_over_drawing = False

    def graph_drawn(self, paths: NamedPaths, request: RenderRequest) -> RenderRequest:
        """request, drawing the model the session's knowledge graph holds of the files at paths, each part carrying the
        links its node gives it (``drawn_in``), for a format that draws links of them or whose whole model the graph
        holds; and, for a practice that keeps a target by the graph (``keeps_target_by_graph``), keeping what the file
        it is written over holds by the model the graph holds of that file (``held``). Nothing is drawn in no session,
        for a drawing read back, a render format the graph holds nothing of (CDR 0006), so the render reads the
        drawing, or when the graph holds nothing of the files. The graph is refreshed
        with exactly those files and the target, and the files its practices read together with them, such as a story
        map's story files, as they are now: a drawing of one file never makes the whole graph current, which with no
        saved graph to use reads every practice over the whole working copy (defect #118); nor is it refreshed when a
        refresh would give it nothing (``GraphReads.holds_none_of``), as for a file no practice reads, which a refresh
        would make a chat wait on a worker build for (card 16954ff0f043). The model is drawn while the graph's reads are
        held, the refresh's and the drawing's together."""
        session = self._practice.session
        if session is None or request.format not in self:
            return request
        drawn = self._drawn_files([session.paths.path_named(str(entry)) for entry in ([paths] if isinstance(paths, str) else paths or [])], request)
        target = [session.paths.path_named(request.written_over)] if request.written_over and self.keeps_target_by_graph else []
        kept = target if target and self.graph_holds_whole_model(target) else []
        if not drawn and not kept:
            return request
        read = [*drawn, *kept]
        # Drawn while the reads the refresh took are still held, so a read on another thread, such as the read of every
        # file, which gives way between its steps, never shows a class read again and not yet joined to its card (card
        # 5133940082ce).
        with session.graph.reads.taken():
            if not session.graph.reads.holds_none_of(read):
                session.graph.refresh([str(file) for file in read], CALLS_BEING_ANSWERED.current)
            return replace(request, drawn=self.drawn_for(request.format, session.graph, drawn) if drawn else None, held=self.drawn_in(session.graph, kept) if kept else None)

    def _drawn_files(self, files: list[Path], request: RenderRequest) -> list[Path]:
        """files, when request draws the model the graph holds of them; else none."""
        read_back = request.source_format.group == _DIAGRAMS
        return files if files and not read_back and self.draws_from_graph(request.format, files) else []

    def draws_from_graph(self, format: Format, files: list[Path]) -> bool:
        """Whether a render of files into format takes the model the session's knowledge graph holds of them: when
        format draws links of them, which only that model carries, or when the graph's reading of this practice holds
        the whole model the files write (``graph_holds_whole_model``), so the files are read once, by the graph."""
        return self.adapter(format).draws_links_from(files) or self.graph_holds_whole_model(files)

    def graph_holds_whole_model(self, files: list[Path]) -> bool:
        """Whether the graph's reading of this practice keeps the whole model files write, as it read them: code files,
        for a practice whose reading keeps the whole model of code (``graph_holds_code``); else none, so a render into a
        format that draws no link reads the files itself."""
        return self.graph_holds_code and self.are_code(files)

    def are_code(self, files: list[Path]) -> bool:
        """Whether every one of files is code, by its extension."""
        return bool(files) and all(Format.from_extension(Path(file).suffix).is_code for file in files)

    def drawn_in(self, graph: Any, files: list[Path]) -> ObjectModel | None:
        """The model graph, the session's knowledge graph, holds of files, each part carrying the links its node gives
        it; none for a practice whose formats draw no link, as here."""
        return None

    def drawn_for(self, format: Format, graph: Any, files: list[Path]) -> ObjectModel | None:
        """The model graph holds of files as a render into format draws it: the model ``drawn_in`` gives, here, for a
        practice that draws every render of the files alike."""
        return self.drawn_in(graph, files)

    def drawn_apart(self, drawn: ObjectModel) -> PracticeFormats | None:
        """These formats as they render drawn, a model ``drawn_for`` made from the graph, while other edits of the graph
        are made: with adapters of their own, since an adapter keeps the model it last read or rendered, when drawn is a
        copy no edit of the graph changes; none, as here, for a practice whose model may stand on the graph's nodes, which
        is rendered while the graph is held."""
        return None

    def with_adapters_of_their_own(self) -> Self:
        """These formats, with no adapter made yet: each render through them makes its own (``adapter``)."""
        apart = copy.copy(self)
        apart._made = {}
        return apart

    def drawn_parts(self, drawn: ObjectModel) -> tuple[DrawnPart, ...] | None:
        """Every part of drawn, a model drawn from the graph, as a drawing of it drawn alone shows it, in the order it is
        drawn, so a rename that changed nothing else is drawn by the part that holds the renamed node alone
        (``part_drawn``); none, as here, for a practice whose drawings may write a node's name, or lay it out, on the
        cells of other nodes, each drawn again whole."""
        return None

    def part_drawn(self, drawn: ObjectModel, path: str) -> ObjectModel:
        """The part of drawn, a model ``drawn_parts`` reads, that holds the node at path: that node with every node under
        it, and the nodes above it, each drawn as a render of the whole model draws it but for where it stands."""
        raise NotImplementedError(f"{type(self).__name__} reads the parts of a model it draws and must draw one alone")

    def part_drawn_alone(self, drawn: ObjectModel, path: str) -> ObjectModel | None:
        """The part of drawn, a model ``drawn_parts`` reads, at path, a part at the top of it, as a render draws it alone
        over the drawing: only the cells of that part and of every part under it, each placed where a render of the
        whole of drawn places it, so an edit inside one part draws that part over its own cells rather than the whole
        model (*DrawnAgain*). A render of it that reads back as another part raises *PartDrawnWhole*. None, as here, for
        a practice whose drawings place a part by what the other parts hold, each drawn again whole."""
        return None

    def read_back_by(self, format: Format, cell: str) -> bool:
        """Whether a drawing in format is read back by where the cell with that id stands, so a part drawn alone must
        stand clear of it (*DrawnIds* ``stands_clear``); every cell is, as here, for a practice that draws nothing a
        reading passes over."""
        return True

    def unlinked_parts(self, model: ObjectModel) -> list[str]:
        """The parts of model, drawn from the graph, that carry no link, since no node is written at their place; none
        for a practice whose parts each carry the links of the node they were made from, as here."""
        return []

    def drawn_order(self, model: ObjectModel) -> str:
        """model, drawn from the graph, as a render's worker process is handed it: in this practice's JSON format, which
        carries each part's links."""
        return self.adapter(_DRAWN_FORMAT).render(model)

    def drawn_from_order(self, text: str, request: RenderRequest) -> ObjectModel:
        """The model drawn from the graph that text, a render order's, hands a worker process, for request to draw."""
        return self.parse(_DRAWN_FORMAT, text)

    def read_from_drawing(self, model: ObjectModel) -> bool:
        """Whether model was read from a drawing: it is the model of one of these formats a person draws, such as a
        drawio or a whiteboard."""
        return any(isinstance(model, adapter) for name in self._named if name.group == _DIAGRAMS for adapter in self._classes_of(name))

    def read(self, paths: NamedPaths, request: RenderRequest) -> RenderContent:
        """What request converts from the files at paths: their text, one after another, read from the project of the
        session the practice works in. Code whose whole model the graph drew (``graph_holds_code``) is not read: the render converts
        that model (``request.drawn``).

        The text is read for format conversion alone, where no reading of the graph holds the model a view would show:
        beside a model the graph drew, it is the document a drawing keeps or the file written over, whose lines no node
        holds (front matter, prose) come back with the render (``_document_drawn_from``, ``_document_of``); a worker
        process, which holds no graph, reads it in the same format classes the graph's reading uses and takes each part's
        place from the order it is handed (``drawn_from_order``); and it is parsed only for a source the graph reads no
        model from: in-process text an action was handed, a render in no session, a sketch, a UX front-end view converted to the other view format, or a
        Claude Design canvas's pages beside its canvas.json (``UxFormats.read``). The CDD architecture pattern lists the
        same reads (``cdd_architecture.md``, Reads of a model's text that stay)."""
        if self.graph_holds_code and request.drawn is not None and request.source_format.is_code:
            return request.drawn
        return document_in(self._practice.session, "", paths)

    def render(self, request: RenderRequest) -> Rendered:
        """What request renders to; a request with no content renders the practice's own model. With no adapters of its
        own, the practice has the Clean Engineering companion of the fidelity the request works at render it, at that
        companion fidelity."""
        if request.content in ("", None):
            request = replace(request, content=self._practice)
        source = request.source_format or self._practice.format
        if not self._named:
            return self._companion_render(request, source)
        model = request.drawn if request.drawn is not None else self._object_model(request.content, source)
        target = self.adapter(request.format)
        drawn_from = self._document_drawn_from(request.content, source)
        written = request._keeping_sketch_wording().written
        if drawn_from is not None and drawn_from.format == request.format and not written.previous:
            written = replace(written, previous=drawn_from.text)
        with UnjoinedNodes.gathering() as unjoined, RewrittenLines.gathering() as rewritten, PlacesGathered.gathering() as placed:
            rendered = target.render(self.model_for(target, model), written)
            kept = drawn_from or self._document_of(request.content, source)
            content = target.keeping(rendered, kept) if kept is not None else rendered
        return Rendered(request.format, content, unlinked=self._unlinked(request, target, model), unjoined=tuple(unjoined), rewritten=tuple(rewritten), placed=placed[-1] if placed else None)

    def _unlinked(self, request: RenderRequest, target: FormatAdapter, model: ObjectModel) -> str:
        """Why target, which drew model for request, drew links of none of it, or of some of its parts; empty when it
        drew every link, or draws none."""
        if not target.draws_links_of(model):
            return ""
        if request.drawn is None:
            return UNLINKED
        parts = self.unlinked_parts(model)
        return UNLINKED_PARTS.format(parts=", ".join(parts)) if parts else ""

    def _document_drawn_from(self, content: RenderContent, source: Format) -> SourceDocument | None:
        """The document content, a drawing in source, keeps hidden, which it was drawn from: a render back into that
        document's format writes over it, as the file it replaces, so the words the drawing cannot show come back; none
        for content that is no drawing, or keeps no document."""
        if not isinstance(content, str) or source not in self:
            return None
        return self.adapter(source).document_kept_in(content)

    def _document_of(self, content: RenderContent, source: Format) -> SourceDocument | None:
        """content as the document a drawing rendered from it keeps: text in source; none for an object model, guidance,
        or the files of a code format."""
        if not isinstance(content, str) or not content.strip() or not source or source.is_code:
            return None
        return SourceDocument(source, content)

    def parse(self, format: Format, content: TextOrData) -> ObjectModel:
        """The model format's adapter reads from content. A model that says it holds only classes, such as a DDD map
        with no aggregate in it, is read by the formats of the practice this one extends, through that practice's own
        adapter."""
        parsed = self.adapter(format).parse(self._incoming(format, content))
        extended = self._practice.working_set.extended
        if extended is not None and getattr(parsed, "holds_classes_only", False):
            return extended.formats.parse(format, content)
        return parsed

    def model_for(self, target: FormatAdapter, model: ObjectModel) -> ObjectModel:
        """The object model in the form target renders; formats that read another practice's model convert it here."""
        return model

    def _companion_render(self, request: RenderRequest, source: Format) -> Rendered:
        companion = request.companion
        owner = companion.practice_guidance if companion is not None else None
        if owner is None or owner.formats is self:
            return Rendered(source or request.format, request.content)
        return owner.formats.render(replace(request, fidelity=companion))

    def _object_model(self, content: RenderContent, source: Format) -> ObjectModel:
        """content as an object model: itself when it is one; read from text or data in source; or, for guidance, read
        from the code of the session it works in."""
        if self._is_object_model(content):
            return content
        if not self._is_text_or_data(content):
            return self._model_of_code(content, source)
        if not source:
            raise SourceFormatNotSet(self._practice)
        return self.parse(source, content)

    def _is_object_model(self, content: RenderContent) -> bool:
        return not self._is_text_or_data(content) and callable(getattr(content, "semantic_type", None))

    def _is_text_or_data(self, content: RenderContent) -> bool:
        """Whether content is text or data an adapter parses, rather than an object model or guidance."""
        return content is None or isinstance(content, (str, bytes, dict, list))

    def _model_of_code(self, guidance: PracticeGuidance, source: Format) -> ObjectModel:
        """The model guidance's own code holds: the model the knowledge graph of the session guidance works in holds of
        the files in the format under the session's root, read again first as they are now (``drawn_for``), each opened on
        a graph opened by names; an empty model of the format when it works in no session, the graph holds none, or the
        format is not code."""
        format = source or guidance.format or self._practice.format
        session = guidance.session
        if not format.is_code or session is None:
            return self.parse(format, "") if not format.is_code else self.adapter(format).parse(self.no_code)
        root, graph = session.work_root, session.graph
        graph.current(CALLS_BEING_ANSWERED.current)
        loaded = graph.practices.loaded(type(self._practice))
        files = [file for file in loaded.reading.candidate_files(root) if Format.from_extension(file.suffix) == format] if loaded is not None else []
        graph.reads.open_files(files)
        drawn = self.drawn_for(format, graph, files) if files else None
        return drawn if drawn is not None else self.adapter(format).parse(self.no_code)

    @property
    def no_code(self) -> TextOrData:
        """What a code format of the practice reads as no code at all."""
        return ""

    def _made_adapter(self, format: Format) -> FormatAdapter:
        """The format's adapter, made the way its class says: through its own ``create``, with the settings its
        constructor takes (``adapter_settings``), or bare. An adapter whose constructor needs more is used as its class,
        whose operations read and write the format."""
        adapter = self.adapter_class(format)
        if not inspect.isclass(adapter):
            return adapter
        create = getattr(adapter, "create", None)
        if callable(create) and self._takes_no_arguments(create):
            return create()
        taken = inspect.signature(adapter).parameters
        settings = {name: value for name, value in self.adapter_settings.items() if name in taken}
        if settings:
            return adapter(**settings)
        return adapter() if self._takes_no_arguments(adapter) else adapter

    def _takes_no_arguments(self, operation: Callable[..., object]) -> bool:
        required = (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY)
        return all(
            parameter.default is not inspect.Parameter.empty or parameter.kind not in required
            for parameter in inspect.signature(operation).parameters.values()
        )

    def _incoming(self, format: Format, content: TextOrData) -> TextOrData:
        """content as format's adapter reads it: a code format reads a tree of files, so JSON text of one is read."""
        if format.is_code and isinstance(content, str) and content.strip()[:1] in ("{", "["):
            return json.loads(content)
        return content


def _folder_holding(paths: NamedPaths, session: WorkedSession | None) -> str:
    """The folder the files at paths sit in, where a renderer finds the files they link to: the first path when it is a
    folder, else its parent. A path is read from the project of session, as the files are, so a path named from the
    project's root never finds the folder of that name in whatever folder the process runs in."""
    first = paths[0] if isinstance(paths, (list, tuple)) and paths else paths
    if not first or not isinstance(first, str):
        return ""
    path = session.paths.path_named(first) if session is not None else Path(first)
    if path.is_dir():
        return str(path)
    return str(path.parent) if path.parent.is_dir() else ""
