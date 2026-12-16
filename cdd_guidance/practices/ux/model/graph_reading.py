"""How UX takes part in the graph: each file a UX map is written in (its drawing, its board, its JSON, the mockup page
that carries it, its UX context) is read by its format into a map, whose screens, regions, controls, interactions,
transitions, content types, nav components, and context are added to the graph that holds UX as they are; then each
screen and each control is linked to the stories, scenarios, and steps it serves, and each screen to the domain classes
its domain terms name, and each interaction to the When step and the Then steps that answer it, the scenario's pair
it carries out."""

from __future__ import annotations

import html
import json
import os
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterator

from harness.agent_tools.progress import report_progress
from harness.graph.documents_read import DocumentsRead
from harness.graph.earlier_reads import EarlierReads
from harness.graph.edge import NAMED_ON_FACT, EdgeFacts, EdgeType
from harness.graph.file_lines import text_at
from harness.graph.graph import Node
from harness.graph.location import Location
from harness.graph.model_node import schema_sync_paused
from harness.graph.node_creation import NodeCreation
from harness.graph.node_links import LinkText
from harness.graph.schema_conformance import EXEMPT_FACT
from harness.graph.skipped_folders import skips_folder
from harness.markdown.format import Format
from harness.graph.practice_node_types import PracticeNodeTypes
from harness.graph.practice_reading import PracticeReading, files_read_under
from harness.process.whole_path import whole_path
from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

from cdd_guidance.practices.ux.model.nodes import (
    SCREEN_REFERENCE_KINDS, Control, Interaction, NavComponent, Screen, ServesStories, StoryDemoControl, Transition, screen_reference_written,
)
from cdd_guidance.practices.stories.model.term_links import ModelHeadings, TermLink
from cdd_guidance.practices.stories.model.story_tree import StoryTree
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice, is_graph_slice
from cdd_guidance.practices.ux.model.model_links import BoundPropertyLinks, DomainTermLinks
from cdd_guidance.practices.ux.model.pair_links import PairLinks
from cdd_guidance.practices.ux.model.screen_links import ScreenLinks
from cdd_guidance.practices.ux.model.shown_links import SERVED_LINKS, SERVING_TYPES, ServedLinks, ShownStepLinks
from cdd_guidance.practices.ux.model.slice_links import SliceLinkRead, SliceLinks
from cdd_guidance.practices.ux.model.story_link import (
    PAIRED_ON, STEP_PAIR_BROKEN, THEN_STEPS, WHEN_STEP, HalfStepPair, NoStepPair, PairFit, StepPair, StepPlaceOutOfRange, StoryLink, StoryLinkWithoutTarget,
)
from cdd_guidance.practices.ux.model.ux_map import ScreenNotOnMap, UxMap
from cdd_guidance.practices.ux.model.ux_node import UxNode

if TYPE_CHECKING:
    from harness.guidance.guidance import PracticeGuidance

# Documents sit in a folder's `.context`, which a scan of code never enters; a UX map's drawing and context are there.
_CONTEXT_FOLDER = ".context"
# The fact the practice's root keeps of each UX file it could not read as a map, with the reason.
UNREAD_FILES_FACT = "unread_files"
# The fact the practice's root keeps of each link to a story, scenario or step whose path no node is at, by the file and
# line of the screen or control that writes it.
UNREACHED_LINKS_FACT = "unreached_story_links"
# The fact the practice's root keeps of each interaction's When→Then pair whose steps are on the graph but are no pair,
# by the file and line of the interaction, with why.
# The story links a screen or control writes that name no path, such as one a map wrote before links named a path,
# kept on that node so the read reports them and goes on.
LINKS_WITHOUT_PATH_FACT = "story_links_without_path"
# How a file writes a node's own name: a JSON record's name field, the text of a drawing's cell, plain or bold, or the
# words of a board's section or the first line of its card.
_NAME_MARKS = ('"name": "{}"', 'value="{}"', 'value="&lt;b&gt;{}&lt;/b&gt;"', '"text": "{}"', '"text": "**{}**')
# An aggregate groups the classes it holds and is named for its root, so a domain term names the root, not the group.
_GROUP_TYPES = frozenset({"Aggregate"})
# The names a UX map file kept as the knowledge graph's slice goes by.
_SLICE_FILE_NAMES = ("ux.json", "ux-map.json")


class UxNodeTypes(PracticeNodeTypes):
    """UX's node types: a schema's ``map`` is a ``UxMap``, and a map lists its screens and a step its ``ands``."""

    schema_node_types = {"map": "UxMap"}
    child_lists = frozenset({"screens", "ands"})
    # An interaction's pair, and the stories and scenarios a screen or a control shows, are followed by the reading from
    # the links its file writes (*_InteractionPairLinks*, *_ServedStoryLinks*).
    read_kinds = frozenset({WHEN_STEP, THEN_STEPS, *(links.relation for links in SERVED_LINKS)})
    edge_order = {"screens": 1, "ands": 9}


class UxReading(PracticeReading):
    """How UX takes part in the graph: it reads each file a UX map is written in, after the practices its screens link
    to, adds the map's nodes to its graph, and links each screen and control to the stories, scenarios, and steps it
    serves and each screen to the domain classes its domain terms name. It checks its screen rules on those nodes."""

    # The writers the UX schema's ``written:`` blocks name: for its links to the domain model's headings, to the stories,
    # scenarios and steps a screen or a control serves, to the steps of an interaction's pair, and to the screens of its map.
    link_writers = (DomainTermLinks, BoundPropertyLinks, ServedLinks, ShownStepLinks, PairLinks, ScreenLinks)

    reads_after = (Stories, CleanEngineering, Ddd)
    # Read again only because one of those was, it reads of them only which nodes they hold.
    reads_of_earlier = {Stories: EarlierReads(), CleanEngineering: EarlierReads(), Ddd: EarlierReads()}
    types = UxNodeTypes()
    # A screen and its interactions serve the steps of a story.
    linked_with = ("stories",)
    places_files_by_content = True
    node_types = (
        "UxMap",
        "Screen",
        "Region",
        "Control",
        "StoryDemoControl",
        "Interaction",
        "Transition",
        "ContentType",
        "NavComponent",
        "UxContext",
    )

    @property
    def root(self) -> Path:
        """The folder the practice reads its UX maps from."""
        return Path(self.in_graph.source_root)

    def explorer_creations(self, area: str = "") -> list[NodeCreation]:
        """A new Screen at the root, added last to the UX map by ``ux-map.new_screen`` (the person, 2026-12-16: create
        top-level nodes); one for each map, each named for its map when the project keeps more than one."""
        maps = [] if area else [node for node in self.in_graph.edge_index.direct_children(self.in_graph.root) if node.type == "UxMap"]
        named = len(maps) > 1
        return [NodeCreation(f"Screen in {map.name}" if named else "Screen", "ux-map.new_screen", {"file": map.source.file, "read_path": map.path}) for map in maps]

    @cached_property
    def maps(self) -> UxMapsRead:
        """The map each UX map file read holds, as the reading read it, which a render draws from."""
        return UxMapsRead(self)

    @property
    def not_a_map_failures(self) -> tuple[type[Exception], ...]:
        """What asking ``maps`` for a file that a format reads but cannot read as a map fails with."""
        return _UxMapFiles(self).not_a_map_failures

    def reads_map_file(self, file: Path) -> bool:
        """Whether file is one a format of the practice reads as a UX map, such as the UX context or a board of
        screens; another markdown file or board is another practice's."""
        return _UxMapFiles(self).format_of(Path(file)) is not None

    def may_read(self, files: list[Path]) -> bool:
        """Whether a read of files may change what the practice holds: a folder; or, under the folders it reads, a file
        one of its formats reads as a UX map, told by the file's name and text (``reads_map_file``), or a map's graph
        slice. A file that held a map before is read again whatever this says. Any other file, such as a session's
        grill-answers.md, it reads none of (#140)."""
        return any(Path(file).is_dir() or (self.reads(file) and (Path(file).name in _SLICE_FILE_NAMES or self.reads_map_file(Path(file)))) for file in files)

    def candidate_files(self, root: Path) -> list[Path]:
        """Every file under root, in a ``.context`` or not, with an ending one of the practice's map formats reads: each
        is read to see whether it holds a UX map."""
        return files_read_under(root, _UxMapFiles(self).suffixes)

    def holds_none_of_its_model(self, file: Path) -> bool:
        """Whether file, a drawing, a board or an HTML page under the root, holds no UX map: every practice draws its
        model in those formats, so a drawing or board that draws no UX screen is another practice's, such as a story map
        in an epic's ``.context``, and mockup's ``{epic}/{screen}.html`` names every page in an epic's folder. In a
        render format, which the graph never reads (CDR 0006), it holds none unless a render of UX's wrote it, as the
        graph's render stamps say (*RenderStamps* ``rendered_by``), so it is told without reading it. In a format UX's
        current group is written in, a drawing or board holds none when the map the reading keeps of it says so
        (``maps``), read again once it was written since; a drawing that holds a map the format cannot read is not
        answered so, since it is kept among the files that could not be read. A page in UX's current format, a canvas
        or a document is UX's by where it is written, since a story canvas or a hand-written mockup page holds no map."""
        map_files = _UxMapFiles(self)
        format = Format.from_extension(file.suffix)
        if self.in_graph is None or not format.is_drawing_board_or_page:
            return False
        root, resolved = whole_path(self.root), whole_path(file)
        if root not in resolved.parents:
            return False
        if file.suffix.lower() not in map_files.suffixes:
            return resolved not in self.graph.render_stamps.rendered_by(self.practice.key)
        if not format.is_written_with_its_group:
            return False
        try:
            return self.maps.of(resolved.relative_to(root).as_posix()) is None
        except map_files.not_a_map_failures:
            return False

    def record_as_read(self, holder: Node, read: UxNode, lines: list[str], first: int, format: UxMap) -> "UxRecordAsRead":
        """The record of holder, a node of a UX map, as its file now writes it on lines, from line first of the file on,
        and as format read it from those lines alone, read (*UxRecordAsRead*): so an edit takes or places what one
        record holds without reading the rest of the map, which took most of the time of an edit of a large map."""
        return UxRecordAsRead(self, holder, read, _UxMapFile(holder.source.file, "\n".join(lines), format, first))

    def lines_moved(self, node: Node, file: str, line_after: Callable[[int], int]) -> None:
        """Move the line each reference node makes to a screen is named on (``reference_facts``), as line_after moves a
        line, once an edit wrote lines of file, node's file (*NodeLines*): so a part put in places only itself, every
        reference after it moved by the lines it put in."""
        if node.source is None or node.source.file != file:
            return
        for edge in (edge for kind in SCREEN_REFERENCE_KINDS for edge in self.in_graph.edge_index.from_parent(kind, node)):
            named = edge.facts.get(NAMED_ON_FACT)
            if named:
                edge.facts[NAMED_ON_FACT] = [str(line_after(int(line))) for line in named]

    def files_of_names(self) -> list[Path]:
        """Each UX map kept as JSON, which names every screen; a drawing or a page of a map names the same screens."""
        return [path for path in self.candidate_files(self.root) if path.name in _SLICE_FILE_NAMES]

    def read_working_copy(self) -> None:
        """Read each UX map file under the root, or among the edited files, onto the graph, then link every screen and
        control the graph holds to what it serves, and every screen to its domain classes: a node kept from an earlier
        read links again too, since the stories it names may have been read again."""
        if not self.root.is_dir():
            return
        map_files = _UxMapFiles(self)
        files = list(map_files.found())
        unread: list[dict[str, str]] = []
        with schema_sync_paused():
            for index, file in enumerate(files, start=1):
                report_progress(f"ux · maps · {index}/{len(files)} · {file.relative}")
                try:
                    _RecordedMap(self, file).record()
                except map_files.not_a_map_failures as reason:
                    unread.append({"file": file.relative, "reason": str(reason)})
        self._restore_slices(map_files.slices())
        if unread:
            self.in_graph.root.set_fact(UNREAD_FILES_FACT, unread)
        self.in_graph.root.set_fact(UNREACHED_LINKS_FACT, [])
        _ServedStoryLinks(self).link()
        _DomainTermLinks(self).link()
        _StoryDemoControlLinks(self).link()
        _InteractionPairLinks(self).link()

    def served_linked(self, node: Node) -> None:
        """Lead node, a screen or a control, to each story and scenario its links name, as a read of its file does."""
        _ServedStoryLinks(self).link_served(node)

    def files_toward(self, node: Node, below: str) -> list[Path]:
        """What holds what lies at below, and, of a screen, a control or an interaction itself, the story files that hold
        what it and the parts under it link to: an edit of it checks and writes its stories, its scenarios and the steps
        its interactions' pairs carry out, which a graph opened by names holds only once those files are read."""
        files = super().files_toward(node, below)
        if below or node.type not in (*SERVING_TYPES, "Interaction"):
            return files
        return [*files, *_ServedStoryLinks(self).files_linked(node)]

    def part_held_under(self, part: UxNode, parent: Node, kind: str) -> None:
        """Hold part, a new node of a map, under parent in its list of kind: a model node's own list records the edge
        as it is appended, while a node the graph restored from its saved copy or a slice holds its parts only by its
        edges, so part joins the practice and its edge from parent is recorded."""
        listed = next((children for children in getattr(parent, "_child_lists", []) if children.kind == kind), None)
        if listed is not None:
            listed.append(part)
            return
        part.join(self.practice)
        self.graph.edges.record(EdgeType.from_kind(kind), parent, part)

    def pair_checked(self, where: str, pair: StepPair) -> None:
        """Refuse pair, which an edit is about to write at where (a file and the interaction), when it is no When→Then
        pair of the story map the graph reads, as a read of the file would refuse it (*NoStepPair*): a link that reaches no
        step, a When that is no When, a Then that answers another When, or a Then of its When left out. Nothing is
        checked while the graph reads no Stories, as a read links no pair then."""
        _InteractionPairLinks(self).steps_of(where, pair)

    def pair_linked(self, interaction: Node) -> None:
        """Link interaction to the When→Then pair it now writes, in place of the steps it linked before: its
        ``when`` and ``thens`` edges and each step's ``pairedOn`` back, as a read of its file links them."""
        _InteractionPairLinks(self).relinked(interaction)

    def links_without_path_kept(self, node: Node) -> None:
        """Keep on node, a screen or control whose shown links an edit changed, each it now writes that names no path, as
        a read of its file keeps them."""
        _ServedStoryLinks(self).without_path_kept(node)

    def model_links_followed(self, node: Node, field: str) -> None:
        """Link node again to what it names in the domain model, once an edit wrote field: a screen to the class each of
        its domain terms links to, a Story Demo control to the property its bound property links; nothing for a field
        that names no node of the model."""
        links = {"domain_terms": _DomainTermLinks, "bound_property": _StoryDemoControlLinks}.get(field)
        if links is not None:
            links(self).followed_again(node)

    def classes_named(self, node: Node, written: str) -> list[Node]:
        """The classes of the domain model written, a domain term node's file writes, links to."""
        return [linked for _, linked in _DomainTermLinks(self)._classes_linked(node, written)]

    def properties_named(self, control: Node, written: str) -> list[Node]:
        """The properties of the domain model written, a bound property control's file writes, links to."""
        return _StoryDemoControlLinks(self).properties_linked(control, written)

    def pair_unlinked(self, interaction: Node) -> None:
        """Drop interaction's links to its When→Then pair, and each step's ``pairedOn`` it, as it is taken out."""
        _InteractionPairLinks(self).unlinked(interaction)

    def linked_edited(self, paths: list[str]) -> None:
        """Pair each interaction whose When lies under one of paths, the scenarios a Stories tool changed the steps of,
        with every Then that now answers its When, written through its screen's or control's own tool as a pair set is
        (``ServesStories.interaction_pair_set``), its state kept; an interaction whose When is gone, or answered by no
        Then, is left as its file writes it and marked broken (``step_pair_broken``), which
        ``interaction-carries-a-whole-pair`` reports."""
        _InteractionPairLinks(self).paired_again(paths)


    def _restore_slices(self, slices: list[tuple[str, str]]) -> None:
        """Restore each UX map kept as the knowledge graph's slice: every slice's nodes, then their edges, which point
        into the practices read before UX."""
        restorer = UxGraphSlice(self.graph)
        held = [(relative, restorer.restore_nodes(relative, text)) for relative, text in slices]
        for relative, saved in held:
            restorer.restore_links(relative, saved)
        self._relink_kept_slices(restorer, {relative for relative, _ in slices})

    def _relink_kept_slices(self, restorer: UxGraphSlice, read: set[str]) -> None:
        """Record again the links of each slice whose nodes a refresh kept, as its file keeps them: a refresh of the
        story files a slice links to drops every edge into the nodes it reads again, and a slice keeps its links nowhere
        but its file, so without this a write of the slice loses each of them."""
        if self.scope.edited_files is None:
            return
        for relative in restorer.map_files_held():
            if relative in read or Path(relative).name not in _SLICE_FILE_NAMES:
                continue
            try:
                text = text_at(self.root / relative)
                slice_held = is_graph_slice(json.loads(text))
            except (OSError, ValueError):
                continue
            if slice_held:
                restorer.restore_links(relative, restorer.saved_of(relative, text))


class _UxMapFile:
    """One file a UX map is written in: where it is, its text, and the format that reads it."""

    def __init__(self, relative: str, text: str, format: UxMap, first: int = 1) -> None:
        self.relative = relative
        self.text = text
        self.format = format
        self._lines = text.splitlines()
        # The lines of the file above text, when text is one record of it: none for the whole file.
        self._above = first - 1
        # The line the node placed last is on: the file writes its nodes in the map's order, so the next is after it.
        self._placed = 0

    def parsed(self) -> UxMap:
        """The map the file holds, read by its format: detached, as every parsed map is."""
        return self.format.parse(self.text)

    @property
    def whole(self) -> Location:
        return Location(self.relative, 1, max(1, len(self._lines)))

    def place_of(self, name: str) -> Location:
        """The line that names a node called name: the first line that writes it as a node's own name, after the node
        placed before it when there is one there, since a file writes its nodes in the map's order; else the first line
        that mentions it; the whole file when no line does."""
        written = [html.escape(name), json.dumps(name)[1:-1]]
        declared = [mark.format(spelling) for spelling in written for mark in _NAME_MARKS]
        found = (
            self._line_holding(declared, self._placed) or self._line_holding(declared, 0)
            or self._line_holding([name, *written], 0)
        )
        if not name or not found:
            return self.whole
        self._placed = found
        return Location(self.relative, found, found)

    def reference_facts(self, node: Node, target: Node) -> EdgeFacts | None:
        """Where the file names target in node's record, kept on the edge from node to target as the line it is named
        on: the first line after node's own that writes target's path as a reference to it (``screen_reference_written``);
        none when the file writes no such reference, as a markdown map does."""
        line = self._line_holding([screen_reference_written(target.local_name)], node.source.start_line)
        return {NAMED_ON_FACT: [str(line)]} if line else None

    def _line_holding(self, spellings: list[str], after: int) -> int:
        """The number of the first line past line number after that holds one of spellings; 0 when none does."""
        start = max(after - self._above, 0)
        return next(
            (number for number, line in enumerate(self._lines[start:], start=self._above + start + 1) if any(spelling in line for spelling in spellings)),
            0,
        )


class _UxMapFiles:
    """The files under a UX reading's root that hold a UX map: on a load of the whole folder, every file one of the
    practice's current formats says is its own, in the folders a scan enters and in each folder's `.context`; on a load
    of edited files or a refresh, those among the files named. Only a format some UX fidelity's current group is written
    in reads a map (CDR 0006): the UX map, ux.json, at ia and mockup; a board, a drawing, a mockup page and the UX context
    are render formats, written from the graph and never read into it, so no screen is read from two files."""

    def __init__(self, reading: UxReading) -> None:
        self._reading = reading
        formats = reading.practice.formats
        current = self._current_formats()
        self._formats = [
            adapter
            for adapter in (adapter for name in formats if name in current for adapter in formats.adapters_of(name))
            if isinstance(adapter, UxMap) and adapter.document_suffixes
        ]

    def _current_formats(self) -> set[Format]:
        """Every format the current group of one of the practice's fidelities is written in, as the graph's format
        settings give it; none for a reading in no graph, which holds no map to read into."""
        if self._reading.graph is None:
            return set()
        settings = self._reading.graph.format_settings
        return {format for fidelity in self._reading.practice.fidelities.entries.values() for format in settings.current_of(fidelity).formats}

    @property
    def suffixes(self) -> set[str]:
        """The endings of the files the practice's map formats read."""
        return {suffix for format in self._formats for suffix in format.document_suffixes}

    @property
    def not_a_map_failures(self) -> tuple[type[Exception], ...]:
        """What reading a UX file that is not a map after all fails with: what each format says its own reading fails
        with for text that is not its format, a link to a screen the map lacks, and a link to a story or scenario that
        names neither its heading nor its identity. A step linked alone, half a When→Then pair, or a step past its
        scenario's end is no such failure: it stops the read, so the map is fixed rather than left out."""
        return (*(failure for format in self._formats for failure in format.not_a_map_failures), ScreenNotOnMap, StoryLinkWithoutTarget)

    def slices(self) -> list[tuple[str, str]]:
        """Each UX map file under the root kept as the knowledge graph's slice, named from the root, with its text."""
        root = whole_path(self._reading.root)
        found = []
        for path in self._candidates(root):
            if path.name not in _SLICE_FILE_NAMES:
                continue
            try:
                text = text_at(path)
                if is_graph_slice(json.loads(text)):
                    found.append((path.relative_to(root).as_posix(), text))
            except (OSError, ValueError):
                continue
        return found

    def found(self) -> Iterator[_UxMapFile]:
        root = whole_path(self._reading.root)
        for path in self._candidates(root):
            format = self.format_of(path)
            if format is not None:
                yield _UxMapFile(path.relative_to(root).as_posix(), format[1], format[0])

    def map_file(self, path: Path) -> _UxMapFile | None:
        """The UX map file at path, named from the root; none for a file no format reads as a map, or not there."""
        format = self.format_of(path)
        return None if format is None else self.map_file_reading(path, format[1])

    def map_file_reading(self, path: Path, text: str) -> _UxMapFile | None:
        """The UX map file at path, named from the root, read as text; none for a text no format reads as a map."""
        reader = self._reader_of(path, text)
        return None if reader is None else _UxMapFile(os.path.relpath(whole_path(path), whole_path(self._reading.root)).replace("\\", "/"), text, reader)

    def _candidates(self, root: Path) -> list[Path]:
        """Each file under root, or under the folders the reading takes files from, with an ending some format reads,
        in a fixed order."""
        suffixes = self.suffixes
        scope = self._reading.scope
        edited = scope.edited_files
        if edited is not None:
            named = (whole_path(path) for path in edited)
            return sorted(path for path in named if path.suffix.lower() in suffixes and root in path.parents)
        found: set[Path] = set()
        for top in scope.roots(root):
            for folder, folders, names in os.walk(top):
                folders[:] = [name for name in folders if name == _CONTEXT_FOLDER or not skips_folder(name)]
                found.update(Path(folder) / name for name in names if Path(name).suffix.lower() in suffixes)
        return sorted(found)

    def format_of(self, path: Path) -> tuple[UxMap, str] | None:
        """The format that says path is its own, with the file's text, a byte that is not UTF-8 read as a replacement
        character, so a map saved in another code page is still read, or kept among the files that could not be; none
        for a file no format reads, or one gone since the scan listed it."""
        try:
            text = text_at(path, errors="replace")
        except OSError:
            return None
        reader = self._reader_of(path, text)
        return None if reader is None else (reader, text)

    def _reader_of(self, path: Path, text: str) -> UxMap | None:
        """The format that says path, written as text, is its own; none when no format reads it."""
        suffix = path.suffix.lower()
        return next((format for format in self._formats if suffix in format.document_suffixes and format.reads_file(path, text)), None)


class _RecordedMap:
    """One UX map file's map on the graph: every node of the map named for its file and its place in the map, placed
    at the line of the file that names it, with the edges between the nodes of the map."""

    def __init__(self, reading: UxReading, file: _UxMapFile) -> None:
        self._reading = reading
        self._file = file
        self._ids: set[str] = set()

    def record(self) -> None:
        ux_map = self.parsed()
        self._reading.maps.hold(self._file.relative, ux_map)
        nodes = ux_map.subtree()
        ux_map.join(self._reading.practice)
        if not self._file.format.holds_screens:
            ux_map.set_fact(EXEMPT_FACT, ["screens"])
        self._place(ux_map, nodes)
        graph = self._reading.graph
        graph.edges.link("owns", self._reading.in_graph.root, ux_map)
        for node in nodes:
            for kind, target in self._links_of(node):
                graph.edges.relate(kind, node, target, self._file.reference_facts(node, target))

    def parsed(self) -> UxMap:
        """The file's map, each of its nodes given the node id its node on the graph has, so a map read again after the
        graph was read knows each screen as the same node."""
        ux_map = self._file.parsed()
        nodes = ux_map.subtree()
        paths = {id(ux_map): ""}
        for node in nodes[1:]:
            paths[id(node)] = ".".join(part for part in (paths.get(id(node.parent), ""), node.name) if part)
            node.node_id = self._unused_id(node, paths[id(node)])
        ux_map.node_id = self._unused_id(ux_map, ux_map.name)
        ux_map.context.node_id = self._unused_id(ux_map.context, ux_map.context.name)
        return ux_map

    def _unused_id(self, node: UxNode, path: str) -> str:
        """The id of node in this file's map: its type, the file, and its place in the map, numbered when two nodes of
        one type share a place, such as two transitions with one trigger."""
        base = f"{self._reading.practice.key}:{node.type}:{self._file.relative}:{path}"
        node_id, number = base, 1
        while node_id in self._ids:
            number += 1
            node_id = f"{base} {number}"
        self._ids.add(node_id)
        return node_id

    def _place(self, ux_map: UxMap, nodes: list[UxNode]) -> None:
        """Put the map and its context on the whole file, and each other node on the line that names it."""
        ux_map.place(self._file.whole)
        ux_map.context.place(self._file.whole)
        for node in nodes[1:]:
            node.place(self._file.place_of(node.name))

    def _links_of(self, node: UxNode) -> list[tuple[str, UxNode]]:
        """The screens node refers to without holding them, each under the relationship the schema names for it."""
        if isinstance(node, Transition):
            return [(kind, screen) for kind, screen in (("from_screen", node.from_screen), ("to_screen", node.to_screen)) if screen is not None]
        if isinstance(node, Interaction):
            return [("destination", node.destination)] if node.destination is not None else []
        if isinstance(node, NavComponent):
            return [("destinations", screen) for screen in node.destinations]
        if isinstance(node, Screen):
            return [("chrome_of", node.chrome_of)] if node.chrome_of is not None else []
        return []


class UxRecordAsRead:
    """*UxRecordAsRead* is the record of one node of a UX map, its holder, as its file writes it now, once an edit changed
    what it holds (*PartsAsRead*): the part written at a path on the knowledge graph or on a line, a new part, with what it
    holds, recorded under the holder, each node named, placed and joined to the screens it refers to as a read of the
    file does (*_RecordedMap*), and every part the graph holds under the holder placed again at the line that names it.
    Only the holder's own record is read, every other node of the file having moved by the lines the edit put in or took
    out (*NodeLines*); the map itself is the record of the whole document."""

    def __init__(self, reading: UxReading, holder: Node, read: UxNode, file: _UxMapFile) -> None:
        self._reading = reading
        self._holder = holder
        self._read = read
        self._file = file

    def part_at_line(self, line: int) -> UxNode | None:
        """The part whose own line, the one that names it, is line."""
        return next((node for node, at in self._placed_parts if at.line == line), None)

    def line_of(self, path: str) -> int:
        """The line that names the part the record writes at path, as a read places it; 0 when it writes none there."""
        return next((at.line for node, at in self._placed_parts if self._graph_path(node) == path), 0)

    @cached_property
    def _placed_parts(self) -> list[tuple[UxNode, Location]]:
        """Each part of the record, in the order a read places them, with the line that names it, found once for the line
        a path is named on, the part named on a line and the parts placed again."""
        if self._read.type != "UxMap":
            # The record's own name comes before the names of what it holds, as a read of the file places it.
            self._file.place_of(self._read.name)
        return [(node, self._file.place_of(node.name)) for node in self._read.subtree()[1:]]

    def recorded(self, part: UxNode, parent: Node) -> None:
        """Record part, with what it holds, under parent, in the list of parent that holds parts of its kind; each named
        as a read names it, placed at the line that names it, and joined to each screen of the graph it refers to. Only
        part is placed: writing its lines in moved every other node of the file by as many lines (*NodeLines*)."""
        named_on = {id(node): at for node, at in self._placed_parts}
        held = next(children for children in part.parent._child_lists if children.holds(part))
        above = [] if parent.type == "UxMap" else [str(parent.node_id).split(":", 3)[-1]]
        for node in part.subtree():
            node.node_id = f"{self._reading.practice.key}:{node.type}:{self._file.relative}:{'.'.join([*above, *self._names_down_to(node, part)])}"
            # Placed by the graph below, at the line of its file that names it, not where its parse put it.
            node.source = None
        held.remove(part)
        self._reading.part_held_under(part, parent, held.kind)
        # Each node of part was held before its edge to parent was recorded, so the path it was held at is forgotten.
        self._reading.graph.paths.placed(part)
        for node in part.subtree():
            node.place(named_on[id(node)])
        self._linked(part)

    def placed_again(self) -> None:
        """Place each node the graph holds under the holder, read from this file, at the line that names the part at its
        path, and each reference one of them makes at the line that names the screen it refers to (``reference_facts``).
        A node is found by its path, never by its name from the node placed before it, so a part the graph took in after
        its siblings is still placed on its own record. The map's context stays on the whole file, as a read places it."""
        lines: dict[str, list[Location]] = {}
        for part, at in self._placed_parts:
            lines.setdefault(self._graph_path(part), []).append(at)
        edges = self._reading.in_graph.edge_index
        pending = list(reversed(edges.direct_children(self._holder)))
        placed: list[Node] = []
        while pending:
            node = pending.pop()
            if node.type == "UxContext" or (node.source is not None and node.source.file != self._file.relative):
                continue
            held = lines.get(node.path)
            if held:
                node.place(held.pop(0))
            placed.append(node)
            pending.extend(reversed(edges.direct_children(node)))
        for node, edge in ((node, edge) for node in placed for kind in SCREEN_REFERENCE_KINDS for edge in edges.from_parent(kind, node)):
            edge.facts.pop(NAMED_ON_FACT, None)
            edge.keep_facts(self._file.reference_facts(node, edge.child) or {})

    def _linked(self, part: UxNode) -> None:
        """Join each node of part to each screen of the graph it refers to, under the relationship the schema names."""
        recorded = _RecordedMap(self._reading, self._file)
        above = self._holder.path.split("/", 1)[0]
        for node in part.subtree():
            for kind, target in recorded._links_of(node):
                screen = next((each for each in self._reading.in_graph.nodes_at_path(f"{above}/{target.local_name}") if each.source is not None and each.source.file == self._file.relative), None)
                if screen is not None:
                    self._reading.graph.edges.relate(kind, node, screen, self._file.reference_facts(node, screen))

    def _graph_path(self, node: UxNode) -> str:
        """The path on the knowledge graph of node, a part of the record, whose own path starts under the record."""
        return f"{self._holder.path}/{node.path}"

    def _names_down_to(self, node: UxNode, part: UxNode) -> list[str]:
        """The names of the nodes from part down to node, as a read keys a node's id by its names from the map down."""
        names = []
        while node is not None and node is not part.parent:
            names.append(node.name)
            node = node.parent
        return list(reversed(names))


class UxMapsRead:
    """The map each UX map file holds, as the UX reading read it, by the file's path from the reading's root: a render
    of the file, or written over it, draws from it rather than reading the file again. A refresh read in a worker
    process hands this process the map's nodes but not the map it read, and a graph read back from a saved file read no
    file here, so a file written since, or never read here, is read again (*DocumentsRead*). A file that holds no UX map
    is kept as holding none, until it is written again."""

    def __init__(self, reading: UxReading) -> None:
        self._reading = reading
        self._held: dict[str, UxMap | None] = {}
        self._read = DocumentsRead()

    def hold(self, relative: str, ux_map: UxMap | None) -> None:
        """Keep ux_map as the map the file at relative, named from the root, holds, none for a file that holds no UX
        map: the reading just read it."""
        self._held[relative] = ux_map
        self._read.read(relative, self._reading.root / relative)

    def of(self, relative: str) -> UxMap | None:
        """The map the file at relative, named from the root, holds; none for a file that holds no UX map."""
        file = self._reading.root / relative
        if relative in self._held and not self._read.is_written_since(relative, file):
            return self._held[relative]
        found = _UxMapFiles(self._reading).map_file(file)
        if found is None:
            if file.is_file():
                self.hold(relative, None)
            return self._held.get(relative)
        self.hold(relative, _RecordedMap(self._reading, found).parsed())
        return self._held[relative]


def _pair_links(interaction: Node) -> list[str]:
    """Each link of the When→Then pair interaction writes, its When first; none for any other node, or one that writes none."""
    written = (interaction.get_fact("pair") if interaction.has_fact("pair") else None) or {}
    return [written.get("when", ""), *written.get("thens", [])] if written else []


class _LinksAcrossPractices:
    """The edges one kind of UX node has to the nodes of the other practices its graph reads, made for one UX reading."""

    def __init__(self, reading: UxReading) -> None:
        self._reading = reading
        self._graph = reading.graph
        # The story map the graph reads beside UX, found once and handed to each link; none while it reads no Stories.
        self._story_tree = StoryTree.of_graph(reading.graph)
        # Each domain practice's model headings, by the practice, made once for all the links of one kind: made again
        # for each term, each resolved the project's folder and read its documents again, about a quarter of a read of
        # UX after a code file was opened on this repository.
        self._headings: dict[int, ModelHeadings] = {}


class _ServedStoryLinks(_LinksAcrossPractices):
    """The edges from UX's screens and controls to the stories, scenarios, and steps each serves, each of which is
    shown on that screen or control. An association is written as a link to the node's path (*StoryLink*), followed to
    the node at that exact path. A link whose path no node is at gets no edge, and is kept on the practice's root
    (``UNREACHED_LINKS_FACT``) with the file and line of the screen or control that writes it, so the read names every
    reference left pointing at nothing, such as one a rename made by hand left behind. A link that names no path at all,
    such as one a map wrote before links named paths, gets no edge and is kept on its own node
    (``LINKS_WITHOUT_PATH_FACT``), so one such link is reported and never stops the read. A graph that reads no Stories
    gets no edge and keeps none. They are read from the facts every screen and control saves with the graph, so a node
    kept from an earlier read, a plain node in a worker process, links the same way as one just parsed."""

    def link(self) -> None:
        for node_type in SERVING_TYPES:
            for node in self._reading.in_graph.nodes(node_type):
                self.link_served(node)

    def link_served(self, node: Node) -> None:
        for links in SERVED_LINKS:
            for written in node.get_fact(links.fact) or []:
                if not LinkText(written).is_link:
                    continue
                shown = self._followed(node, StoryLink.from_shown(links.kind, written), written)
                if shown is not None:
                    self._graph.edges.relate(links.relation, node, shown)
                    self._graph.edges.relate(links.back, shown, node)
        self.without_path_kept(node)

    def files_linked(self, node: Node) -> list[Path]:
        """The story files that hold what node and every part under it link to: the stories and scenarios each serves, and
        the steps of each interaction's pair, those that wait in a map kept as the graph's slice among them (*SliceLinks*
        ``waiting_edges``). None while the graph reads no Stories. A part under node is asked only the links it writes
        itself: one that writes none would answer node's own again (``Node.get_fact``), and the Guidance page's 456
        parts read its 315 links 287,000 times for each look-up of it (card 4a59321f0013)."""
        if self._story_tree is None:
            return []
        paths, waited, parts = [], [], [node]
        while parts:
            part = parts.pop()
            parts.extend(self._reading.in_graph.edge_index.direct_children(part))
            read = [LinkText(link) for link in self._links_written_by(part, inherited=part is node)]
            paths.extend(link.path for link in read if link.is_link)
            if part.source is not None:
                slice_read = SliceLinkRead(self._graph, part.source.file)
                waited.extend(slice_read.file_not_read(edge["child"]) for edge in SliceLinks.of_file(self._graph, part.source.file).waiting_of(part.node_id))
        return [*self._story_tree.stories.files_toward_each(paths), *(file for file in dict.fromkeys(waited) if file is not None)]

    def _links_written_by(self, part: Node, inherited: bool) -> list[str]:
        """Each story, scenario and step link part writes: with inherited, the stories and scenarios the nearest node
        above it links when it links none itself (``Node.get_fact``), else its own alone."""
        served = [link for links in SERVED_LINKS if inherited or part.has_fact(links.fact) for link in part.get_fact(links.fact) or []]
        return [*served, *_pair_links(part)]

    def without_path_kept(self, node: Node) -> None:
        """Keep on node each link it writes that names no path, a finding the read reports instead of stopping on it;
        a node whose links all name a path keeps none from an earlier read."""
        without_path = [written for links in SERVED_LINKS for written in node.get_fact(links.fact) or [] if not LinkText(written).is_link]
        if without_path or node.get_fact(LINKS_WITHOUT_PATH_FACT):
            node.set_fact(LINKS_WITHOUT_PATH_FACT, without_path)

    def _followed(self, node: Node, link: StoryLink, written: str) -> Node | None:
        """The node link's path names, else none, with written kept on the root as a link that reaches nothing, unless the
        story it lies in is not read yet (``_waits_for``), when nobody can say what it reaches. A step
        link whose place is past its scenario's last step is refused (*StepPlaceOutOfRange*), naming the file and line
        of node, which writes it, so the link is fixed there rather than lost."""
        if self._story_tree is None:
            return None
        try:
            found = link.found_in(self._story_tree)
        except StepPlaceOutOfRange as past_end:
            raise StepPlaceOutOfRange(past_end.written, past_end.steps, _written_at(node)) from None
        if found is None and not self._waits_for(link):
            self._unreached(node, written)
        return found

    def _waits_for(self, link: StoryLink) -> bool:
        """Whether link leads into a story whose files the graph has not read yet: it is followed once a node of that
        story is opened, as each read of Stories links UX again."""
        return self._story_tree.stories.waits_at(link.path)

    def _unreached(self, node: Node, written: str) -> None:
        """Keep written, a link on node whose path no node is at, on the practice's root with node's file and line."""
        root = self._reading.in_graph.root
        file = node.source.file if node.source is not None else ""
        line = node.source.start_line if node.source is not None else 0
        held = list(root.get_fact(UNREACHED_LINKS_FACT) or [])
        entry = {"file": file, "line": line, "link": written}
        if entry not in held:
            root.set_fact(UNREACHED_LINKS_FACT, [*held, entry])


class _LinksToModelHeadings(_LinksAcrossPractices):
    """Edges from UX nodes to the domain model that follow a link written to a class's heading in a model document
    (``[Book](../.context/domain-model.md#book-entity)``) to the class read from that heading (*ModelHeadings*), as a
    step's terms do. Text written without a link leads to no class, though a class has its name."""

    def _classes_linked(self, node: Node, written: str) -> list[tuple[TermLink, Node]]:
        """Each link written, text of node's file, with the class it leads to: of the first practice, DDD then Clean
        Engineering, whose documents hold the heading a link names."""
        for practice in self._domain_practices():
            reading = practice.reading
            kinds = {kind for kind in reading.class_types if kind not in _GROUP_TYPES}
            headings = self._headings.get(id(reading))
            if headings is None:
                headings = self._headings[id(reading)] = ModelHeadings(Path(self._reading.root), reading)
            found = [(link, linked) for link in headings.links_in(node, written) for linked in headings.nodes_at(link) if linked.type in kinds]
            if found:
                return found
        return []

    def _domain_practices(self) -> list[PracticeGuidance]:
        """The practices open in the graph whose classes a domain term can name: DDD first, then Clean Engineering."""

        loaded = (self._graph.practices.loaded(kind) for kind in (Ddd, CleanEngineering))
        return [practice for practice in loaded if practice is not None]


class _DomainTermLinks(_LinksToModelHeadings):
    """The edges from UX's screens to the domain model: a screen's domain term, written as a link to a class's heading,
    leads to the class read from that heading. They are read from the facts every screen saves with the graph, as what
    it serves is."""

    def link(self) -> None:
        for screen in self._reading.in_graph.nodes("Screen"):
            self._link_terms(screen)

    def _link_terms(self, screen: Node) -> None:
        for term in screen.get_fact("domain_terms") or []:
            for _, linked in self._classes_linked(screen, term):
                self._graph.edges.relate("domain_terms", screen, linked)
                self._graph.edges.relate("domain_terms", linked, screen)

    def followed_again(self, screen: Node) -> None:
        """screen's edges to its domain classes, and each class's edge back, dropped, then linked again as its domain
        terms now read."""
        edges = self._reading.in_graph.edge_index
        held = edges.from_parent("domain_terms", screen)
        for owner in {id(edge.child.practice): edge.child.practice for edge in held}.values():
            theirs = self._graph.practices.part_of(owner).edge_index
            theirs.drop_edges([back for edge in held if edge.child.practice is owner for back in theirs.from_parent("domain_terms", edge.child) if back.child is screen])
        edges.drop_edges(held)
        self._link_terms(screen)


class _StoryDemoControlLinks(_ServedStoryLinks, _LinksToModelHeadings):
    """The edges from UX's Story Demo controls to the domain model: a control shows the property its bound property
    links: the property, named by the link's term, of the class read from the heading the link names. The bound field is
    only the expose() path the Story Demo reads and links nothing. The steps a control runs are its interactions' pairs,
    linked as every interaction's are. They are read from the facts every control saves with the graph, as a screen's
    links are."""

    def link(self) -> None:
        for control in self._reading.in_graph.nodes("StoryDemoControl"):
            self._link_bound(control)

    def _link_bound(self, control: Node) -> None:
        for bound in self.properties_linked(control, control.get_fact("bound_property") or ""):
            self._graph.edges.relate("bound_property", control, bound)

    def followed_again(self, control: Node) -> None:
        """control's edge to the property it shows dropped, then linked again as its bound property now reads; a plain
        control, which shows no property, is linked to none."""
        edges = self._reading.in_graph.edge_index
        edges.drop_edges(edges.from_parent("bound_property", control))
        if control.type == "StoryDemoControl":
            self._link_bound(control)

    def properties_linked(self, control: Node, written: str) -> list[Node]:
        """The properties written, a bound property of control, links: on the class each link leads to, its property
        the link's term names."""
        return [
            member
            for link, owner in self._classes_linked(control, written)
            for member in owner.practice.reading.in_graph.nodes("Property")
            if member.name == link.term and self._graph.edges.direct_parent(member) is owner
        ]


def _written_at(node: Node) -> str:
    """The file and line that write node, as an error names where to fix it."""
    source = node.source
    return f"{source.file}:{source.start_line}" if source is not None else node.name


# The kinds an interaction is carried out on, each the class whose tools write its pair.
_SERVING_KINDS = {"Screen": Screen, "Control": Control, "StoryDemoControl": StoryDemoControl}


class _InteractionPairLinks(_ServedStoryLinks):
    """The edges from each UX interaction to the scenario's When→Then pair it carries out: to the When that sets it off
    (``when``) and to each Then that answers that When, an And or But continuing a Then among them (``thens``),
    each step recording ``pairedOn`` the interaction back. The pair is read from the links the interaction's file writes
    (``StepPair``), each followed to the step at its path, never found by its words. A link whose path no step is at is
    refused, and so is a pair whose steps are there but are no pair: a Then linked as the When, a When no Then answers,
    a Then that answers another When, or a pair that leaves out a Then of its When (*NoStepPair*, naming the
    interaction's file and line and why). A When or a Then is never linked to an interaction alone, and a broken pair is
    never dropped quietly: the read links none of its steps and keeps why on the interaction (``step_pair_broken``), which
    the rule ``interaction-carries-a-whole-pair`` reports, so one step added in one story never stops the whole graph
    build and the node tools that would fix the pair can still run. They are read from the fact every interaction saves
    with the graph, as what a screen serves is."""

    def link(self) -> None:
        if self._story_tree is None:
            return
        root = whole_path(self._story_tree.stories.in_graph.source_root)
        read_again = {file.relative_to(root).as_posix() for file in self._graph.scope.named or [] if file.is_relative_to(root)}
        for interaction in self._reading.in_graph.nodes("Interaction"):
            written = interaction.get_fact("pair") or {}
            if written and not self._is_linked(interaction, read_again):
                self._link_pair(interaction, StepPair.from_record(written))

    def _is_linked(self, interaction: Node, read_again: set[str]) -> bool:
        """Whether interaction, kept from an earlier read, still leads to each step the pair it writes names, each at
        the path its link names, in a story file that is none of read_again, the story files this refresh reads: its pair is
        then as whole as that read found it. A read that drops a step drops the edges to it, a story moved gives its
        steps other paths, and a step added to a pair is written in its When's own file."""
        edges = self._reading.in_graph.edge_index
        steps = [edge.child for kind in (WHEN_STEP, THEN_STEPS) for edge in edges.from_parent(kind, interaction)]
        if not steps or steps[0].source is None:
            return False
        links = _pair_links(interaction)
        named = {id(self._story_tree.linked_at("Step", LinkText(link).path)) for link in links}
        return named == {id(step) for step in steps} and steps[0].source.file not in read_again

    def relinked(self, interaction: Node) -> None:
        """interaction's step edges, and each step's ``pairedOn`` it, dropped, then linked again to the pair it writes."""
        self.unlinked(interaction)
        written = interaction.get_fact("pair") or {}
        if written and self._story_tree is not None:
            self._link_pair(interaction, StepPair.from_record(written))

    def unlinked(self, interaction: Node) -> None:
        """interaction's step edges, and each step's ``pairedOn`` it, dropped."""
        ux_edges = self._reading.in_graph.edge_index
        steps = [edge.child for kind in (WHEN_STEP, THEN_STEPS) for edge in ux_edges.from_parent(kind, interaction)]
        ux_edges.drop(lambda edge: edge.kind in (WHEN_STEP, THEN_STEPS) and edge.parent is interaction)
        # Each step keeps its pairedOn edge on its own practice's edges.
        for practice in {id(step.practice): step.practice for step in steps}.values():
            self._graph.practices.part_of(practice).edge_index.drop(lambda edge: edge.kind == PAIRED_ON and edge.child is interaction)

    def paired_again(self, paths: list[str]) -> None:
        """Pair each interaction whose When lies under one of paths again (``UxReading.linked_edited``)."""
        if self._story_tree is None:
            return
        for interaction in list(self._reading.in_graph.nodes("Interaction")):
            written = interaction.get_fact("pair") or {}
            try:
                pair = StepPair.from_record(written)
            except (HalfStepPair, StoryLinkWithoutTarget):
                continue
            if any(pair.when.path.startswith(f"{path}/") for path in paths):
                self._pair_answered(interaction, pair, written)

    def _pair_answered(self, interaction: Node, pair: StepPair, written: dict) -> None:
        """Write interaction's pair as its When and every Then that answers it, when that is not the pair it writes;
        relink it, marked broken, when its When is gone or no Then answers it."""
        try:
            when = pair.when.found_in(self._story_tree)
        except StepPlaceOutOfRange:
            when = None
        answers = PairFit(self._story_tree).answers_to(when) if when is not None and self._story_tree.step_phase(when) == "when" else []
        if not answers:
            self.relinked(interaction)
            return
        answered = StepPair.of(when, answers).as_record()
        if answered == written:
            return
        holder = self._reading.in_graph.edge_index.direct_parent(interaction)
        held = holder if isinstance(holder, ServesStories) else _SERVING_KINDS[holder.type].from_graph_node(holder, self._reading.practice)
        held.interaction_pair_set(held._interaction_key(interaction), answered["when"], answered["thens"], interaction.get_fact("state"))

    def steps_of(self, where: str, pair: StepPair) -> list[Node]:
        """The When then each Then pair links, each followed by its path; *NoStepPair*, naming where, when a link reaches
        no step or the steps are no When→Then pair. None while the graph reads no Stories."""
        if self._story_tree is None:
            return []
        for link in pair.links:
            self._graph.reads.open_path(self._story_tree.stories.practice.key, link.path)
        steps = [self._followed_at(where, link) for link in pair.links]
        unreached = [link.written for link, step in zip(pair.links, steps) if step is None]
        if unreached:
            raise NoStepPair(where, pair.as_record(), f"{', '.join(unreached)} reaches no step")
        why = PairFit(self._story_tree).why_not(steps[0], steps[1:])
        if why:
            raise NoStepPair(where, pair.as_record(), why)
        return steps

    def _followed_at(self, where: str, link: StoryLink) -> Node | None:
        try:
            return link.found_in(self._story_tree)
        except StepPlaceOutOfRange as past_end:
            raise StepPlaceOutOfRange(past_end.written, past_end.steps, where) from None

    def _link_pair(self, interaction: Node, pair: StepPair) -> None:
        interaction.set_fact(STEP_PAIR_BROKEN, "")
        try:
            steps = [self._followed(interaction, link, link.written) for link in pair.links]
        except StepPlaceOutOfRange as past_end:
            interaction.set_fact(STEP_PAIR_BROKEN, str(past_end))
            return
        unreached = [link.written for link, step in zip(pair.links, steps) if step is None]
        if unreached and any(self._waits_for(link) for link in pair.links):
            return
        if unreached:
            interaction.set_fact(STEP_PAIR_BROKEN, str(NoStepPair(_written_at(interaction), pair.as_record(), f"{', '.join(unreached)} reaches no step")))
            return
        when, thens = steps[0], steps[1:]
        why = PairFit(self._story_tree).why_not(when, thens)
        if why:
            interaction.set_fact(STEP_PAIR_BROKEN, str(NoStepPair(_written_at(interaction), pair.as_record(), why)))
            return
        for kind, step in ((WHEN_STEP, when), *((THEN_STEPS, then) for then in thens)):
            self._graph.edges.relate(kind, interaction, step)
            self._graph.edges.relate(PAIRED_ON, step, interaction)

