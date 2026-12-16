"""Format alignment - whether the formats a session chose for each fidelity say the same thing, and bringing them in step.

A fidelity is written in several formats: a story map as markdown, as a draw.io drawing and as a whiteboard. A person or
an agent changes one of them and the others fall behind. *SessionAlignment* goes through the session's guidance
selection (the stages and practices selected, and the formats chosen for each fidelity they cover), reads each format's
file through the render action and the knowledge graph, and answers every gap in plain words (``diagnose``); ``align``
then renders the format that lacks from the format that holds more.

Which format is the source when two differ:

- A chosen format with no file is rendered from the fidelity's leading format, its chosen format of the master group
  (``GuidanceSelection.leading_group``): the master a person made, the master of every fidelity, else its stage's
  (Discovery the diagram, Specification the markdown, UX's the Claude artifact, Implementation the code), when that file
  is there; else from the first chosen format whose file is there.
- Two files that differ, where one holds every node and edge the other holds and more, are aligned from the one that
  holds more to the one that lacks, unless the one that lacks is the leading format: what another format holds and the
  source no longer holds is never written back into the source by a render. It is handed to the agent, which decides by
  reading whether it moved, was merged, is no longer needed, or is still wanted with the source behind, the same pass a
  render's migrate list gets; who added or removed it plays no part.
- Two files that each hold something the other lacks are reported, naming what each holds alone, and each item one
  file holds alone goes to the agent's decide pass, with the leading format as the source; both files are left as they
  are. So is every other format of that document: while two of its files conflict, none of its files is aligned, since
  the file a render would read from may be the one that is wrong.
- Each fidelity keeps, in session.json, the master its formats were last drawn from (``FidelitySessionOutput.drawn_from``):
  kept once an alignment drew them, and before a person makes another format the master. When the master now is another,
  a file of the master that lacks what another format holds is the new source, not a leftover: every other format of the
  document is drawn again from it, what the old master held alone included, which the render keeps in the file as it
  keeps every line. With the master unchanged, nothing is drawn over a source that is behind.

Align saves through the Render action alone, so a drawing keeps the layout people gave it and a document the words its
source does not hold, as every render does. A chosen code format with no file is rendered too, from the first chosen
format whose file is there, a document before a drawing, into the files the fidelity declares for that format. A code
file already there is never replaced: the Render action writes the new shape onto it and keeps every line it held, and
each aligned file names the members that wait to be migrated in it. Code that is there is not compared with the
documents, so no gap says a code file lacks what a document holds.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Iterable

from cdd_guidance.actions.render.render import Render
from cdd_guidance.actions.render.render_result import RenderResult
from cdd_guidance.actions.render.rendered_file import SAVED_GROUPS
from harness.agent_tools import agent_toolset
from harness.agent_tools.agent_tools import agent_tool, noSessionLog, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.diagnostics.probe_outcome import raised_by_a_bug
from harness.graph.file_node import FILE_NODE_TYPE
from harness.graph.saved_graph import SavedNode, SavedPractice
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.guidance.stages import STAGES
from harness.installation.data_class import data_field, identity, language_adapter
from harness.markdown.format import Format
from harness.whiteboard import Whiteboard
from harness.mcp.mcp_annotations import idempotent, long_call, mcp
from cdd_guidance.align.callout_alignment import CalloutAlignment
from space.session.session_graph import DocumentGraph

if TYPE_CHECKING:
    from harness.guidance.guidance import FidelityGuidance, PracticeGuidance
    from space.session.session import Session

# The kinds of gap a diagnosis reports. The first two are aligned by a render; the rest wait for the agent's decide pass or a fix.
MISSING_FILE = "missing_file"
FORMAT_LACKS = "format_lacks"
FORMATS_CONFLICT = "formats_conflict"
NOT_COMPARED = "not_compared"
UNREADABLE_FORMAT = "unreadable_format"
# The kinds of failure an alignment answers.
RENDER_FAILED = "render_failed"
# What an agent does with what one file holds and the source no longer holds, the same pass a render's migrate gets.
_DECIDE_LEFTOVER = (
    "Decide each by reading it against what the source now holds: moved or merged into something else, so place it "
    "there, then delete it; no longer needed, so remove it; still wanted with the source behind, so put it back in the "
    "source; who added or removed it plays no part. Where reading does not tell you, ask the person. Until it is "
    "decided, it stays where it is."
)
# How many names a gap's message spells out before it counts the rest.
_NAMED_IN_MESSAGE = 5


class AlignmentGap:
    """One gap a diagnosis found, in plain words: its kind, the fidelity and the file it is in, the file it can be
    aligned from when a render closes it, and the nodes and edges the file lacks."""

    def __init__(self, kind: str, fidelity: str, file: str, message: str, format: str = "", source: str = "", lacks: GraphDifference | None = None) -> None:
        self._kind = kind
        self._fidelity = fidelity
        self._file = file
        self._message = message
        self._format = format
        self._source = source
        self._lacks = lacks or GraphDifference(set(), set())

    @property
    @data_field
    def kind(self) -> str:
        """What is wrong: ``missing_file``, ``format_lacks``, ``formats_conflict``, ``not_compared``,
        ``unreadable_format``, ``callout_target_missing``, ``callout_without_edge`` or ``edge_without_callout``."""
        return self._kind

    @property
    @data_field
    def fidelity(self) -> str:
        """The slug of the fidelity the gap is in, such as stories-story-map; empty for a callout's gap."""
        return self._fidelity

    @property
    @data_field
    def file(self) -> str:
        """The file the gap is in, named from the project."""
        return self._file

    @property
    @data_field
    def format(self) -> str:
        """The format of that file, which an alignment renders into; empty for a callout's gap."""
        return self._format

    @property
    @data_field
    def source(self) -> str:
        """The file an alignment renders from, named from the project; empty when the agent decides or nothing renders it."""
        return self._source

    @property
    @data_field
    def is_alignable(self) -> bool:
        """Whether a render closes the gap: it names the file the render reads from."""
        return bool(self._source)

    @property
    @data_field
    def missing_nodes(self) -> list[str]:
        """The nodes the file lacks that the other format holds, each as its type and name."""
        return self._lacks.node_names

    @property
    @data_field
    def missing_edges(self) -> list[str]:
        """The edges the file lacks that the other format holds, each as its two nodes and its kind."""
        return self._lacks.edge_names

    @property
    @data_field
    def message(self) -> str:
        return self._message

    def held_while_formats_conflict(self) -> AlignmentGap:
        """This gap with no source to align from, because another format of its document conflicts with one of them:
        it waits until the agent has decided each item the conflicting formats hold alone."""
        message = f"{self._message} It is left as it is until each item the conflicting formats of this document hold alone is decided."
        return AlignmentGap(self._kind, self._fidelity, self._file, message, self._format, lacks=self._lacks)


class AlignmentFailure:
    """One failure an alignment met, as data a Fix button sends on: its kind, the file it was writing, and what was said."""

    def __init__(self, kind: str, file: str, message: str) -> None:
        self._kind = kind
        self._file = file
        self._message = message

    @property
    @data_field
    def kind(self) -> str:
        """``render_failed``: the render raised, such as code the fidelity's declared paths cannot place, or a render
        that would lose a line a file holds."""
        return self._kind

    @property
    @data_field
    def file(self) -> str:
        return self._file

    @property
    @data_field
    def message(self) -> str:
        return self._message


class AlignedFile:
    """One file an alignment rendered: the file saved, its format, the file it was rendered from, and what is left for
    an agent to do with it, such as publishing a whiteboard to its board."""

    def __init__(self, file: str, format: str, source: str, migrate: list[str] | None = None) -> None:
        self._file = file
        self._format = format
        self._source = source
        self._migrate = list(migrate or [])

    @property
    @data_field
    def file(self) -> str:
        return self._file

    @property
    @data_field
    def format(self) -> str:
        return self._format

    @property
    @data_field
    def source(self) -> str:
        return self._source

    @property
    @data_field
    def migrate(self) -> list[str]:
        """The members the file keeps though its model no longer holds them, such as ``Cart.total``: each waits for its
        body to be moved into the member that replaced it."""
        return list(self._migrate)

    @property
    @data_field
    def follow_up(self) -> str:
        """What the render leaves to an agent: a whiteboard file is put on its board in Claude by render.publish_board,
        and a code file's members no longer in the model are migrated."""
        if self._migrate:
            return f"Migrate in {self._file}: {', '.join(self._migrate)} is kept there, though the source no longer holds it. {_DECIDE_LEFTOVER}"
        return f"Publish {self._file} to its board in Claude (render.publish_board)." if Path(self._file).suffix == Whiteboard.SUFFIX else ""


class AlignmentDiagnosis:
    """What a diagnosis found in one session: the fidelities it went through, those whose formats it compared, and every
    gap, in the order found."""

    def __init__(self, fidelities: list[str], gaps: list[AlignmentGap], compared: list[str] | None = None) -> None:
        self._fidelities = list(fidelities)
        self._gaps = list(gaps)
        self._compared = list(compared or [])

    @property
    @data_field
    def fidelities(self) -> list[str]:
        """The slugs of the fidelities checked: those the selected stages and practices cover."""
        return list(self._fidelities)

    @property
    def compared(self) -> list[str]:
        """The slugs of the fidelities whose formats it compared: a file of one format group with a file of another, in
        at least one document. Only these can be in step with a master; a fidelity written in one format compares
        nothing. An alignment reads it to keep each master; no page needs it, so it is not sent."""
        return list(self._compared)

    @property
    @data_field
    def gaps(self) -> list[AlignmentGap]:
        return list(self._gaps)

    @property
    @data_field
    def is_aligned(self) -> bool:
        return not self._gaps


class AlignmentResult:
    """What an alignment did: each file it rendered, each failure it met, and the diagnosis as it stands afterwards."""

    def __init__(self, aligned: list[AlignedFile], failures: list[AlignmentFailure], diagnosis: AlignmentDiagnosis, note: str = "") -> None:
        self._aligned = list(aligned)
        self._failures = list(failures)
        self._diagnosis = diagnosis
        self._note = note

    @property
    @data_field
    def aligned(self) -> list[AlignedFile]:
        return list(self._aligned)

    @property
    @data_field
    def failures(self) -> list[AlignmentFailure]:
        return list(self._failures)

    @property
    @data_field
    def diagnosis(self) -> AlignmentDiagnosis:
        """The gaps still there after the renders: those the agent decides, and those a failure left open."""
        return self._diagnosis

    @property
    @data_field
    def note(self) -> str:
        """What the person is told once of the stages Align now draws from another format than the markdown; none once
        told."""
        return self._note


class RendersDone:
    """The renders one alignment made, gap by gap: which fidelities a render drew and which a render failed for."""

    def __init__(self) -> None:
        self._aligned: list[AlignedFile] = []
        self._failures: list[AlignmentFailure] = []
        self._rendered: set[str] = set()
        self._failed: set[str] = set()

    def took(self, gap: AlignmentGap, done: list[AlignedFile | AlignmentFailure]) -> None:
        """Keep what the render closing gap did: the files it saved and the failures it met."""
        self._aligned += [each for each in done if isinstance(each, AlignedFile)]
        self._failures += [each for each in done if isinstance(each, AlignmentFailure)]
        if any(isinstance(each, AlignmentFailure) for each in done):
            self._failed.add(gap.fidelity)
        elif done:
            self._rendered.add(gap.fidelity)

    @property
    def aligned(self) -> list[AlignedFile]:
        return list(self._aligned)

    @property
    def failures(self) -> list[AlignmentFailure]:
        return list(self._failures)

    def drawn(self, after: AlignmentDiagnosis) -> set[str]:
        """The slugs of the fidelities now drawn from their master: those a render drew, and those the diagnosis after
        compared and finds in step; never one a render failed for or whose formats are left in conflict. A fidelity in
        step is kept too, so a master made later is seen as changed and drawn from. One whose formats were compared
        nowhere, such as one written in a single format, has nothing drawn from its master, so a format made the master
        later is compared with it and a difference reported, never drawn over it."""
        conflicted = {gap.fidelity for gap in after.gaps if gap.kind == FORMATS_CONFLICT}
        in_step = set(after.compared) - {gap.fidelity for gap in after.gaps}
        return (self._rendered | in_step) - self._failed - conflicted


class LeadingNote:
    """What an alignment tells the person, once, of the stages in view it draws from another format than the markdown,
    such as Discovery from the diagram: sessions made before each stage had a master of its own led every stage from the
    markdown, so the person may meet differences they did not before."""

    def __init__(self, leads: dict[str, set[str]], told: list[str]) -> None:
        # Each stage's title with the format groups its fidelities are drawn from, and the stage:group pairs told already.
        self._new = [(stage, group) for stage, groups in leads.items() for group in sorted(groups) if group != "markdown" and f"{stage}:{group}" not in told]
        self._told = list(told)

    @property
    def text(self) -> str:
        if not self._new:
            return ""
        named = [f"{stage} from the {group}" for stage, group in self._new]
        listed = named[0] if len(named) == 1 else f"{', '.join(named[:-1])} and {named[-1]}"
        return f"Align now draws {listed}, not from the markdown: where their formats differ, the others follow them."

    @property
    def told(self) -> list[str]:
        """The stage:group pairs the person knows of once this note is given."""
        return [*self._told, *(f"{stage}:{group}" for stage, group in self._new)]


class GraphDifference:
    """The nodes and edges one graph reading holds and another lacks, each named as a person reads it."""

    def __init__(self, nodes: Iterable[tuple[str, str]], edges: Iterable[tuple[str, str, str]]) -> None:
        self._nodes = list(nodes)
        self._edges = set(edges)

    def __bool__(self) -> bool:
        return bool(self._nodes or self._edges)

    @property
    def node_names(self) -> list[str]:
        return sorted(f"{type} '{name}'" for type, name in self._nodes)

    @property
    def edge_names(self) -> list[str]:
        return [f"{parent} {kind} {child}" for kind, parent, child in sorted(self._edges)]

    @property
    def described(self) -> str:
        """The difference in a sentence's worth of words: the first few nodes and edges by name, then how many more."""
        names = self.node_names + [f"the edge {edge}" for edge in self.edge_names]
        more = len(names) - _NAMED_IN_MESSAGE
        return ", ".join(names[:_NAMED_IN_MESSAGE]) + (f" and {more} more" if more > 0 else "")


class GraphReading:
    """What the knowledge graph reads from one document: its nodes and the edges between them. Two readings are compared
    node by node by each node's type and name, so a rename in one format reads as one node missing and one more. An edge is the same edge when it
    joins the same two nodes by the same kind, never by the lines or ids a format gives them."""

    def __init__(self, practice: SavedPractice) -> None:
        # A markdown document's File node describes the file, not the model its formats each hold, so it is left out.
        held = [node for node in practice.nodes if node.type != FILE_NODE_TYPE]
        self._nodes = {node.node_id: node for node in held}
        self._by_label: dict[tuple[str, str], list[str]] = {}
        for node in held:
            self._by_label.setdefault((node.type, node.name), []).append(node.node_id)
        joined = [edge for edge in practice.edges if edge.parent in self._nodes and edge.child in self._nodes]
        self._edges = [(edge.kind, edge.parent, edge.child) for edge in joined]
        self._edge_keys = set(self._edges)

    @property
    def is_empty(self) -> bool:
        return not self._nodes

    def lacking_from(self, other: GraphReading) -> GraphDifference:
        """What other holds that this reading lacks: its nodes this reading holds no match for, and its edges between
        nodes this reading does not join the same way."""
        matched = {node_id: self._match(node) for node_id, node in other._nodes.items()}
        missing = [(node.type, node.name) for node_id, node in other._nodes.items() if matched[node_id] is None]
        edges = {
            (kind, other._label(parent), other._label(child)) for kind, parent, child in other._edges
            if (kind, matched[parent], matched[child]) not in self._edge_keys
        }
        return GraphDifference(missing, edges)

    def _match(self, node: SavedNode) -> str | None:
        """The id of this reading's node that is node: the first of its type and name; none when this reading holds no
        such node."""
        same = self._by_label.get((node.type, node.name), [])
        return same[0] if same else None

    def _label(self, node_id: str) -> str:
        node = self._nodes[node_id]
        return f"{node.type} '{node.name}'"


class _FidelityAlignment:
    """One fidelity's chosen formats in a session, document by document: the file each format is written to, whether it
    is there, and whether the graph reads the same nodes and edges from each."""

    def __init__(self, fidelity: FidelityGuidance, session: Session, comparison: DocumentGraph) -> None:
        self._fidelity = fidelity
        self._session = session
        self._comparison = comparison
        self._output = fidelity.session_output

    def gaps(self) -> list[AlignmentGap]:
        """Every gap between this fidelity's chosen formats: for each document, a format whose file is missing, then
        each file that lacks what another holds; then a chosen code format with no file at all."""
        found = [gap for files in self._documents() for gap in self._document_gaps(files)]
        return found + self._code_formats_missing()

    @property
    def is_compared(self) -> bool:
        """Whether a diagnosis compares this fidelity's formats: in at least one document, a file of one format group
        is there beside a file of another. Only then are its formats drawn from a master."""
        return any(len({Format(name).group for name, file in files.items() if file.is_file()}) > 1 for files in self._documents())

    @property
    def _compared_formats(self) -> list[str]:
        """The chosen formats a render saves, the leading format first, then the rest as chosen."""
        return self._led([name for name in self._output.chosen_formats if Format(name).group in SAVED_GROUPS])

    def _documents(self) -> list[dict[str, Path]]:
        """Each document of the fidelity as the file every compared format writes it to, by format: the files the
        fidelity declares beside one another (``WrittenFiles.saved_beside``), found from each file that is there."""
        formats = self._compared_formats
        if len(formats) < 2:
            return []
        leading, listed = formats[0], self._output.written.files()
        there = [(name, self._session.paths.path_named(entry.path)) for name in formats for entry in listed.get(name, []) if entry.exists]
        leads = [file if name == leading else self._beside(file, leading) for name, file in there]
        documents = {lead: {leading: lead, **self._others_beside(lead, formats[1:])} for lead in dict.fromkeys(leads) if lead is not None}
        return [files for files in documents.values() if len(files) > 1]

    def _others_beside(self, lead: Path, formats: list[str]) -> dict[str, Path]:
        placed = ((name, self._beside(lead, name)) for name in formats)
        return {name: file for name, file in placed if file is not None}

    def _beside(self, file: Path, format: str) -> Path | None:
        """The file the fidelity writes format to for the document file is of, as a render of file places it: where
        the fidelity declares it, else beside file under the name the fidelity writes format to; none when it names
        none."""
        declared = self._fidelity.declared
        named = declared.file_name_beside(file.as_posix(), format)
        return self._output.written.saved_beside(file, format) or (file.parent / named if named else None)

    def _document_gaps(self, files: dict[str, Path]) -> list[AlignmentGap]:
        there = {name: file for name, file in files.items() if file.is_file()}
        source = next(iter(there.values()))
        missing = [self._missing(name, file, source) for name, file in files.items() if name not in there]
        gaps = missing + self._differences(there, placed_at=self._named(next(iter(files.values()))))
        if any(gap.kind == FORMATS_CONFLICT for gap in gaps):
            return [gap.held_while_formats_conflict() if gap.is_alignable else gap for gap in gaps]
        return gaps

    def _missing(self, format: str, file: Path, source: Path) -> AlignmentGap:
        message = f"{self._fidelity.slug} has {format} chosen, but {self._named(file)} is not there. Align renders it from {self._named(source)}."
        return AlignmentGap(MISSING_FILE, self._fidelity.slug, self._named(file), message, format, self._named(source))

    def _differences(self, there: dict[str, Path], placed_at: str) -> list[AlignmentGap]:
        """The gaps between the files that are there: each file read into a graph, then every other compared with the
        first. A file whose render fails is reported as unreadable and compared with nothing."""
        readings: dict[str, GraphReading] = {}
        gaps: list[AlignmentGap] = []
        for name, file in there.items():
            read = self._read(name, file, next(iter(there)), placed_at)
            if isinstance(read, AlignmentGap):
                gaps.append(read)
            else:
                readings[name] = read
        if len(readings) < 2:
            return gaps
        (first, leading), *others = readings.items()
        return gaps + [gap for name, reading in others for gap in self._compared(there[first], leading, there[name], reading, (first, name))]

    def _read(self, format: str, file: Path, leading: str, placed_at: str) -> GraphReading | AlignmentGap:
        """The graph's reading of file: its own text in the leading format, else its render into the leading format.
        A failure the render declares is answered as a gap; a programming error raises."""
        try:
            text = file.read_text(encoding="utf-8") if format == leading else str(self._fidelity.render_files(leading, [str(file)], format).content)
            return GraphReading(self._comparison.read_text(self._fidelity.practice_guidance, text, placed_at))
        except Exception as failure:
            if raised_by_a_bug(failure):
                raise
            message = f"{self._named(file)} cannot be read as {leading}: {type(failure).__name__}: {failure}"
            return AlignmentGap(UNREADABLE_FORMAT, self._fidelity.slug, self._named(file), message, format)

    def _compared(self, lead: Path, leading: GraphReading, other: Path, reading: GraphReading, formats: tuple[str, str]) -> list[AlignmentGap]:
        """The gap between two files of one document, if any: nothing read from either, one lacking what the other
        holds, or each holding something alone."""
        slug, lead_name, other_name = self._fidelity.slug, self._named(lead), self._named(other)
        if leading.is_empty and reading.is_empty:
            return [AlignmentGap(NOT_COMPARED, slug, other_name, f"The graph reads no node from {lead_name} or {other_name}, so they are not compared.", formats[1])]
        other_lacks, lead_lacks = reading.lacking_from(leading), leading.lacking_from(reading)
        if lead_lacks and self._is_master_changed(formats[0]):
            return [self._drawn_again(other_name, formats[1], lead_name, other_lacks, lead_lacks)]
        if other_lacks and lead_lacks:
            message = (
                f"{lead_name} and {other_name} each hold what the other lacks: only {lead_name} holds {other_lacks.described}; "
                f"only {other_name} holds {lead_lacks.described}. Both files are left as they are, and each item only {other_name} "
                f"holds goes to you, with {lead_name} as the source. {_DECIDE_LEFTOVER} Once each is decided, Align renders "
                f"{other_name} from {lead_name}."
            )
            return [AlignmentGap(FORMATS_CONFLICT, slug, other_name, message, formats[1], lacks=other_lacks)]
        if other_lacks:
            return [self._lacks(other_name, formats[1], lead_name, other_lacks)]
        return [self._source_lacks(lead_name, formats[0], other_name, lead_lacks)] if lead_lacks else []

    def _is_master_changed(self, lead: str) -> bool:
        """Whether lead is of the master now and another master was kept as the one the formats were last drawn from:
        the formats are then drawn again from the new master, whatever the old one held alone."""
        drawn_from, leading = self._output.drawn_from, self._leading_group
        return bool(drawn_from) and drawn_from != leading and Format(lead).group == leading

    def _drawn_again(self, file: str, format: str, source: str, lacks: GraphDifference, held_alone: GraphDifference) -> AlignmentGap:
        lacking = f"lacks {lacks.described} and " if lacks else ""
        message = (
            f"{file} {lacking}holds {held_alone.described}, which {source} does not. It was last drawn from {self._output.drawn_from}, "
            f"and {self._leading_group} is the master now, so Align draws {file} again from {source}."
        )
        return AlignmentGap(FORMAT_LACKS, self._fidelity.slug, file, message, format, source, lacks)

    @property
    def slug(self) -> str:
        return self._fidelity.slug

    @property
    def stage_title(self) -> str:
        """The title of the stage the fidelity is in, such as `Discovery`; its own stage name when it names no stage."""
        stage = STAGES.of(self._fidelity.stage)
        return stage.title if stage is not None else self._fidelity.stage

    @property
    def leading_group(self) -> str:
        """The format group the fidelity's formats are drawn from."""
        return self._leading_group

    def drawn(self) -> None:
        """Keep that this fidelity's formats are drawn from the master now, once an alignment drew them."""
        self._output.record_drawn_from(self._leading_group)

    def _lacks(self, file: str, format: str, source: str, lacks: GraphDifference) -> AlignmentGap:
        message = f"{file} lacks {lacks.described}, which {source} holds. Align renders {file} from {source}."
        return AlignmentGap(FORMAT_LACKS, self._fidelity.slug, file, message, format, source, lacks)

    def _source_lacks(self, file: str, format: str, holder: str, lacks: GraphDifference) -> AlignmentGap:
        """The leading format, which the others are rendered from, lacking what another holds: no render closes it,
        since whether the source is behind or the other file holds a leftover is for the agent to decide by reading."""
        message = f"{file} lacks {lacks.described}, which {holder} holds. Align does not write it into {file}. {_DECIDE_LEFTOVER}"
        return AlignmentGap(FORMAT_LACKS, self._fidelity.slug, file, message, format, lacks=lacks)

    def _code_formats_missing(self) -> list[AlignmentGap]:
        """A chosen code format with no file, in a fidelity another chosen format already has a file of: aligned from
        the first of those files, the leading format's first. A format written as a folder of code for each module
        lists only what the session's branch changed, so it is not judged."""
        listed = self._output.written.files()
        chosen = self._led(self._output.chosen_formats)
        there = [entry.path for name in chosen for entry in listed.get(name, []) if entry.exists]
        if not there:
            return []
        paths = self._output.written.output_paths()
        unsaved = [name for name in chosen if Format(name).group not in SAVED_GROUPS and not any(path.endswith("/") for path in paths.get(name, []))]
        return [self._code_missing(name, paths.get(name, []), there[0]) for name in unsaved if not any(entry.exists for entry in listed.get(name, []))]

    def _code_missing(self, format: str, declared: list[str], source: str) -> AlignmentGap:
        place = self._named(declared[0]) if declared else ""
        message = f"{self._fidelity.slug} has {format} chosen, but no {format} file is there. Align renders it from {source}, one file for each piece at {place}."
        return AlignmentGap(MISSING_FILE, self._fidelity.slug, place, message, format, source)

    def _named(self, file: Path | str) -> str:
        return self._session.paths.from_project(file)

    @property
    def leading_format(self) -> str:
        """The chosen format the others are rendered from: of the group the session's guidance selection leads this
        fidelity from (``GuidanceSelection.leading_group``), the master a person made or the stage's own, so the chip
        marked Master is the format alignment starts from. None while no format is chosen."""
        return next(iter(self._led(self._output.chosen_formats)), "")

    def _led(self, formats: list[str]) -> list[str]:
        """formats with those of the leading group first, each group in the order given."""
        leading = self._leading_group
        return sorted(formats, key=lambda name: Format(name).group != leading)

    @property
    def _leading_group(self) -> str:
        return self._session.guidance.leading_group(self._fidelity, [Format(name).group for name in self._output.chosen_formats])


class SessionAlignment:
    """The alignment of one session's formats: its diagnosis, and the renders that close the gaps a render can close.
    It holds the session, and for an alignment the call it answers, which the Render action logs its lines for."""

    def __init__(self, session: Session, call: ToolCall | None = None) -> None:
        self._session = session
        self._call = call

    def diagnose(self) -> AlignmentDiagnosis:
        """Go through every fidelity the session's selected stages and practices cover and answer each gap: a chosen
        format with no file, formats of one document the graph reads differently, and callouts that match no edge of
        the session's graph, or edges no callout shows."""
        # A diagnosis reads the files as they are now: a search made a moment ago does not hold a file written since,
        # such as one an alignment just rendered.
        self._session.session_files.file_manager.search_again()
        covered = self._session.guidance.covered
        comparison = DocumentGraph(PRACTICE_CATALOGUE.create_all())
        try:
            alignments = [_FidelityAlignment(fidelity, self._session, comparison) for fidelity in covered]
            gaps = [gap for alignment in alignments for gap in alignment.gaps()]
        finally:
            comparison.close()
        compared = [alignment.slug for alignment in alignments if alignment.is_compared]
        callouts = CalloutAlignment(self._session, self._files_of(covered), self._call)
        return AlignmentDiagnosis([fidelity.slug for fidelity in covered], gaps + [self._callout_gap(*gap) for gap in callouts.gaps()], compared)

    def align(self) -> AlignmentResult:
        """Render each file a diagnosis says a render closes, from the source the gap names, then diagnose again. Each
        failure is answered as data and the next gap is still worked. Each fidelity a render drew, or whose formats it
        compared and found in step, with no render failed and no conflict left, keeps the master its formats are now
        drawn from, so a master made since is drawn from the next time; the person is told once of the stages drawn from another format than the markdown."""
        renders = RendersDone()
        for gap in (gap for gap in self.diagnose().gaps if gap.is_alignable):
            renders.took(gap, self._rendered(gap, Render(self._session, self._call)))
        after = self.diagnose()
        drawn = renders.drawn(after)
        alignments = [_FidelityAlignment(fidelity, self._session, None) for fidelity in self._session.guidance.covered]
        for alignment in alignments:
            if alignment.slug in drawn:
                alignment.drawn()
        leading = LeadingNote(self._leads(alignments), self._session.guidance.leading_told)
        note = self._session.guidance.told_once(leading.text, leading.told)
        return AlignmentResult(renders.aligned, renders.failures, after, note)

    def _leads(self, alignments: list[_FidelityAlignment]) -> dict[str, set[str]]:
        """Each covered stage's title with the format groups its fidelities are drawn from."""
        leads: dict[str, set[str]] = {}
        for alignment in alignments:
            if alignment.leading_group:
                leads.setdefault(alignment.stage_title, set()).add(alignment.leading_group)
        return leads

    def _rendered(self, gap: AlignmentGap, render: Render) -> list[AlignedFile | AlignmentFailure]:
        """Each file the render of gap's source into its format saved, or the failure it met. A failure the render
        declares, such as an empty source or code its fidelity's declared paths cannot place, is answered; a
        programming error raises."""
        try:
            results = [result for result in render.render([gap.fidelity], gap.format, [gap.source]) if isinstance(result, RenderResult)]
        except Exception as failure:
            if raised_by_a_bug(failure):
                raise
            return [AlignmentFailure(RENDER_FAILED, gap.file, f"Rendering {gap.source} to {gap.format} failed: {type(failure).__name__}: {failure}")]
        saved = [str(path) for result in results for path in result.saved]
        waiting = [(each.file, each.member) for result in results for each in result.migrate]
        return [AlignedFile(self._session.paths.from_project(path), gap.format, gap.source, [kept for file, kept in waiting if file == path]) for path in saved]

    def _files_of(self, covered: Iterable[FidelityGuidance]) -> list[str]:
        """The files that are there of the chosen formats of the fidelities covered, each once, named from the project."""
        listed = ((fidelity.session_output.chosen_formats, fidelity.session_output.written.files()) for fidelity in covered)
        return list(dict.fromkeys(entry.path for chosen, files in listed for name in chosen for entry in files.get(name, []) if entry.exists))

    def _callout_gap(self, kind: str, file: str, message: str) -> AlignmentGap:
        return AlignmentGap(kind, "", file, message)


@identity("session_file")
@language_adapter(language="typescript")
@agent_toolset
class FormatAlignment:
    """The tools that diagnose and align the formats of the session whose session.json their ``session`` argument
    names, each asking its *SessionAlignment*. They run the Render action, so they are published here, beside the
    actions, and the session they work on imports neither."""

    def __init__(self, session: Session) -> None:
        self._session = session

    @classmethod
    @tool_subject
    def load(cls, session: str, *, call: ToolCall) -> FormatAlignment:
        """The format alignment of the session whose session.json is session, a path from the project the call names."""
        return cls(call.session_named(session))

    @property
    @data_field
    def session_file(self) -> str:
        return self._session.session_file_from_project

    @idempotent
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def diagnose_alignment(self, call: ToolCall | None = None) -> AlignmentDiagnosis:
        """Return every gap between this session's formats, changing no file: for each fidelity its selected stages and practices cover, a chosen format whose file is not there; two formats of one document the knowledge graph reads differently, naming the nodes and edges one holds and the other lacks; and, in its markdown files, a callout whose target is not there, a callout no edge of the graph matches, and an edge to another file that no callout shows. Each gap says in plain words what is wrong, and names the source file when align_formats closes it. The session's whole graph, made current, is narrowed to the files of the chosen formats, as session.graph_trees narrows it."""
        return SessionAlignment(self._session, call).diagnose()

    @long_call
    @mcp
    @agent_tool
    def align_formats(self, call: ToolCall | None = None) -> AlignmentResult:
        """Bring this session's formats in step and return what was done: render each chosen format whose file is missing, and each file that lacks nodes or edges another format of the same document holds, from the format that holds more, through the Render action, so a drawing keeps its layout and a document its own words. What another format holds and the leading format, the source, lacks is not written into the source: its gap hands it to you to decide by reading it against what the source now holds. Two files that each hold something the other lacks are left as they are, and each item one of them holds alone is handed to you the same way. Each failure a render meets is answered as kind, file and message, and the rest are still rendered; the diagnosis as it stands afterwards comes back too. A whiteboard file rendered here still has to be put on its board in Claude (render.publish_board)."""
        return SessionAlignment(self._session, call).align()
