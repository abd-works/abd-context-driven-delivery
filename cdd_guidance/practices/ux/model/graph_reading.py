"""How UX takes part in the graph: each file a UX map is written in (its drawing, its board, its JSON, the mockup page
that carries it, its UX context) is read by its format into a map, whose screens, regions, controls, interactions,
transitions, content types, nav components, and context are added to the graph that holds UX as they are; then each
screen and each control is linked to the stories, scenarios, and steps it serves, and each screen to the domain classes
its domain terms name."""

from __future__ import annotations

import html
import json
import os
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Iterator

from harness.agent_tools.progress import report_progress
from harness.graph.documents_read import DocumentsRead
from harness.graph.graph import Node
from harness.graph.location import Location
from harness.graph.model_node import schema_sync_paused
from harness.graph.schema_conformance import EXEMPT_FACT
from harness.graph.skipped_folders import skips_folder
from harness.markdown.format import Format
from harness.graph.practice_node_types import PracticeNodeTypes
from harness.graph.practice_reading import PracticeReading, files_read_under
from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

from cdd_guidance.practices.ux.model.nodes import Interaction, NavComponent, Screen, Transition
from cdd_guidance.practices.stories.model.term_links import ModelHeadings
from cdd_guidance.practices.stories.model.story_tree import KEY_SEPARATOR, StoryTree, WrittenStoryNodes
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice, is_graph_slice
from cdd_guidance.practices.ux.model.shown_places import RUN_BY, step_state_facts
from cdd_guidance.practices.ux.model.story_link import StepPlaceOutOfRange, StoryLink, StoryLinkWithoutTarget
from cdd_guidance.practices.ux.model.ux_map import ScreenNotOnMap, UxMap
from cdd_guidance.practices.ux.model.ux_node import UxNode

if TYPE_CHECKING:
    from harness.guidance.guidance import PracticeGuidance

# Documents sit in a folder's `.context`, which a scan of code never enters; a UX map's drawing and context are there.
_CONTEXT_FOLDER = ".context"
# The fact the practice's root keeps of each UX file it could not read as a map, with the reason.
UNREAD_FILES_FACT = "unread_files"
# How a file writes a node's own name: a JSON record's name field, the text of a drawing's cell, plain or bold, or the
# words of a board's section or the first line of its card.
_NAME_MARKS = ('"name": "{}"', 'value="{}"', 'value="&lt;b&gt;{}&lt;/b&gt;"', '"text": "{}"', '"text": "**{}**')
# An aggregate groups the classes it holds and is named for its root, so a domain term names the root, not the group.
_GROUP_TYPES = frozenset({"Aggregate"})
# What joins the parts of a bound field's path: `order.shippingAddress.city`.
_PATH_SEPARATOR = "."
# The kind of story node a screen or a control serves under each of its edges, and the fact that keeps what it serves
# as its file writes it.
_SHOWN = (("Story", "shows", "story_keys"), ("Scenario", "showsScenarios", "scenario_keys"), ("Step", "showsSteps", "step_keys"))
# The fact a screen or control keeps of each step it keeps a state at, as its file writes them.
_STEP_STATES_FACT = "step_states"
# The names a UX map file kept as the knowledge graph's slice goes by.
_SLICE_FILE_NAMES = ("ux.json", "ux-map.json")
# The node types that serve stories: a screen, and each kind of control on it.
_SERVING_TYPES = ("Screen", "Control", "StoryDemoControl")


class UxNodeTypes(PracticeNodeTypes):
    """UX's node types: a schema's ``map`` is a ``UxMap``, and a map lists its screens and a step its ``ands``."""

    schema_node_types = {"map": "UxMap"}
    child_lists = frozenset({"screens", "ands"})
    edge_order = {"screens": 1, "ands": 9}


class UxReading(PracticeReading):  # id:cl-63opam
    """How UX takes part in the graph: it reads each file a UX map is written in, after the practices its screens link
    to, adds the map's nodes to its graph, and links each screen and control to the stories, scenarios, and steps it
    serves and each screen to the domain classes its domain terms name. It checks its screen rules on those nodes."""

    reads_after = (Stories, CleanEngineering, Ddd)
    types = UxNodeTypes()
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
        """Whether file, a drawing or a board under the root, holds no UX map, as the map the reading keeps of it says
        (``maps``), read again once it was written since: every practice draws its model in those formats, so a drawing
        or board that draws no UX screen is another practice's, such as a story map in an epic's ``.context``. A page,
        a canvas or a document is UX's by where it is written, since a story canvas or a hand-written mockup page holds
        no map. A drawing that holds a map the format cannot read is not answered so, since it is kept among the files
        that could not be read."""
        map_files = _UxMapFiles(self)
        drawn = Format.from_extension(file.suffix).group in Format.WRITTEN_TOGETHER
        if self.in_graph is None or not drawn or file.suffix.lower() not in map_files.suffixes:
            return False
        root, resolved = self.root.resolve(), file.resolve()
        if root not in resolved.parents:
            return False
        try:
            return self.maps.of(resolved.relative_to(root).as_posix()) is None
        except map_files.not_a_map_failures:
            return False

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
        _ServedStoryLinks(self).link()
        _DomainTermLinks(self).link()
        _StoryDemoControlLinks(self).link()


    def _restore_slices(self, slices: list[tuple[str, str]]) -> None:
        """Restore each UX map kept as the knowledge graph's slice: every slice's nodes, then their edges, which point
        into the practices read before UX."""
        restorer = UxGraphSlice(self.graph)
        held = [(relative, restorer.restore_nodes(relative, text)) for relative, text in slices]
        for relative, saved in held:
            restorer.restore_links(relative, saved)


class _UxMapFile:
    """One file a UX map is written in: where it is, its text, and the format that reads it."""

    def __init__(self, relative: str, text: str, format: UxMap) -> None:
        self.relative = relative
        self.text = text
        self.format = format
        self._lines = text.splitlines()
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

    def _line_holding(self, spellings: list[str], after: int) -> int:
        """The number of the first line past line number after that holds one of spellings; 0 when none does."""
        return next(
            (number for number, line in enumerate(self._lines[after:], start=after + 1) if any(spelling in line for spelling in spellings)),
            0,
        )


class _UxMapFiles:
    """The files under a UX reading's root that hold a UX map: on a load of the whole folder, every file one of the
    practice's formats says is its own, in the folders a scan enters and in each folder's `.context`; on a load of
    edited files or a refresh, those among the files named."""

    def __init__(self, reading: UxReading) -> None:
        self._reading = reading
        self._formats = [
            adapter
            for adapter in (reading.practice.formats.adapter(name) for name in reading.practice.formats)
            if isinstance(adapter, UxMap) and adapter.map_file_suffixes
        ]

    @property
    def suffixes(self) -> set[str]:
        """The endings of the files the practice's map formats read."""
        return {suffix for format in self._formats for suffix in format.map_file_suffixes}

    @property
    def not_a_map_failures(self) -> tuple[type[Exception], ...]:
        """What reading a UX file that is not a map after all fails with: what each format says its own reading fails
        with for text that is not its format, a link to a screen the map lacks, and a link to a story, scenario or step
        that names neither its heading nor its identity."""
        return (*(failure for format in self._formats for failure in format.not_a_map_failures), ScreenNotOnMap, StoryLinkWithoutTarget, StepPlaceOutOfRange)

    def slices(self) -> list[tuple[str, str]]:
        """Each UX map file under the root kept as the knowledge graph's slice, named from the root, with its text."""
        root = self._reading.root.resolve()
        found = []
        for path in self._candidates(root):
            if path.name not in _SLICE_FILE_NAMES:
                continue
            try:
                text = path.read_text(encoding="utf-8")
                if is_graph_slice(json.loads(text)):
                    found.append((path.relative_to(root).as_posix(), text))
            except (OSError, ValueError):
                continue
        return found

    def found(self) -> Iterator[_UxMapFile]:
        root = self._reading.root.resolve()
        for path in self._candidates(root):
            format = self.format_of(path)
            if format is not None:
                yield _UxMapFile(path.relative_to(root).as_posix(), format[1], format[0])

    def map_file(self, path: Path) -> _UxMapFile | None:
        """The UX map file at path, named from the root; none for a file no format reads as a map, or not there."""
        format = self.format_of(path)
        if format is None:
            return None
        return _UxMapFile(os.path.relpath(path.resolve(), self._reading.root.resolve()).replace("\\", "/"), format[1], format[0])

    def _candidates(self, root: Path) -> list[Path]:
        """Each file under root, or under the folders the reading takes files from, with an ending some format reads,
        in a fixed order."""
        suffixes = self.suffixes
        scope = self._reading.scope
        edited = scope.edited_files
        if edited is not None:
            named = (path.resolve() for path in edited)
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
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None
        suffix = path.suffix.lower()
        reader = next((format for format in self._formats if suffix in format.map_file_suffixes and format.reads_file(path, text)), None)
        return None if reader is None else (reader, text)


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
                graph.edges.relate(kind, node, target)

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
            return [(kind, screen) for kind, screen in (("from", node.from_screen), ("to", node.to_screen)) if screen is not None]
        if isinstance(node, Interaction):
            return [("destination", node.destination)] if node.destination is not None else []
        if isinstance(node, NavComponent):
            return [("destinations", screen) for screen in node.destinations]
        if isinstance(node, Screen):
            return [("chromeOf", node.chrome_of)] if node.chrome_of is not None else []
        return []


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


class _LinksAcrossPractices:
    """The edges one kind of UX node has to the nodes of the other practices its graph reads, made for one UX reading."""

    def __init__(self, reading: UxReading) -> None:
        self._reading = reading
        self._graph = reading.graph
        # The story map the graph reads beside UX, found once and handed to each link; none while it reads no Stories.
        self._story_tree = StoryTree.of_graph(reading.graph)


class _ServedStoryLinks(_LinksAcrossPractices):
    """The edges from UX's screens and controls to the stories, scenarios, and steps each serves, each of which is
    shown on that screen or control. An association written as a link is followed to the file its target names, the
    path taken from the folder of the UX file it is written in (and, for a file in a `.context`, the folder that `.context` belongs to), then from the folders the graph reads, and to the node
    read from the heading the target names; one written as a key alone leads to the node with that key. A graph that
    reads no Stories, or not the file a link names, gets no edge. They are read from the facts every screen and control
    saves with the graph, so a node kept from an earlier read, a plain node in a worker process, links the same way as
    one just parsed."""

    @cached_property
    def _written(self) -> WrittenStoryNodes | None:
        """Where each link's target leads on this graph, read once for every screen and control."""
        return self._story_tree.written_nodes() if self._story_tree is not None else None

    def link(self) -> None:
        for node_type in _SERVING_TYPES:
            for node in self._reading.in_graph.nodes(node_type):
                self._link_served(node)

    def _link_served(self, node: Node) -> None:
        folders = self._folders_written_from(node)
        states = {kept["step"]: kept for kept in node.get_fact(_STEP_STATES_FACT) or []}
        for kind, edge, fact in _SHOWN:
            for written in node.get_fact(fact) or []:
                link = StoryLink.from_shown(kind, written)
                shown = link.found_in(self._written, folders) if self._story_tree is not None else None
                if shown is not None:
                    facts = self._state_facts(shown, states[written]) if kind == "Step" and written in states else None
                    self._graph.edges.relate(edge, node, shown, facts)
                    self._graph.edges.relate("shownOn", shown, node, facts)

    def _state_facts(self, step: Node, kept: dict) -> dict:
        """The facts a step's edges keep of the state kept for it: its own, and each example row's, kept by the row's node
        id, for a row among the examples of the step's scenario; a row is never found by its name."""
        scenario = self._story_tree.scenario_of(step)
        rows = {edge.child.node_id for edge in self._graph.edges.from_parent("examples", scenario)} if scenario is not None else set()
        examples = {row: state for row, state in (kept.get("examples") or {}).items() if row in rows}
        return step_state_facts(kept.get("state"), examples)


    def _folders_written_from(self, node: Node) -> list[Path]:
        """The folders a link on node may be written from: the folder of node's file, and, for a file in a `.context`,
        the folder that `.context` belongs to, since a drawing or a board saved there keeps the links of the mockup
        beside it, which were written from that folder."""
        if node.source is None or not node.source.file:
            return []
        folder = (self._reading.root / node.source.file).parent
        return [folder, folder.parent] if folder.name == _CONTEXT_FOLDER else [folder]


class _DomainTermLinks(_LinksAcrossPractices):
    """The edges from UX's screens to the domain model: a screen's domain term, written as a link to a class's heading
    in a model document (``[Book](../.context/domain-model.md#book-entity)``), leads to the class read from that heading
    (*ModelHeadings*), as a step's terms do. A term written without a link leads to no class, though a class has its
    name. They are read from the facts every screen saves with the graph, as what it serves is."""

    def link(self) -> None:
        for screen in self._reading.in_graph.nodes("Screen"):
            for term in screen.get_fact("domain_terms") or []:
                for linked in self._classes_linked(screen, term):
                    self._graph.edges.relate("domainTerms", screen, linked)
                    self._graph.edges.relate("domainTerms", linked, screen)

    def _classes_linked(self, screen: Node, term: str) -> list[Node]:
        """The classes the links term writes lead to: of the first practice, DDD then Clean Engineering, whose
        documents hold the heading each link names."""
        for practice in self._domain_practices():
            reading = practice.reading
            kinds = {kind for kind in reading.class_types if kind not in _GROUP_TYPES}
            headings = ModelHeadings(Path(self._reading.root), reading)
            found = [node for link in headings.links_in(screen, term) for node in headings.nodes_at(link) if node.type in kinds]
            if found:
                return found
        return []

    def _domain_practices(self) -> list[PracticeGuidance]:
        """The practices open in the graph whose classes a domain term can name: DDD first, then Clean Engineering."""

        loaded = (self._graph.practices.loaded(kind) for kind in (Ddd, CleanEngineering))
        return [practice for practice in loaded if practice is not None]


class _StoryDemoControlLinks(_LinksAcrossPractices):
    """The edges from UX's Story Demo controls to the other practices: a control runs the story steps whose text it
    holds, each of which records ``runBy`` the control back, and shows the property its bound field names. They are read from the facts every control saves with the
    graph, as a screen's links are."""

    def link(self) -> None:
        for control in self._reading.in_graph.nodes("StoryDemoControl"):
            for label in control.get_fact("story_step_labels") or []:
                for step in self._steps_reading(label, control):
                    self._graph.edges.relate("storySteps", control, step)
                    self._graph.edges.relate(RUN_BY, step, control)
            bound = self._property_at(control.get_fact("bound_field") or "")
            if bound is not None:
                self._graph.edges.relate("boundField", control, bound)

    def _steps_reading(self, label: str, control: Node) -> list[Node]:
        """The steps whose text is label: those of the stories the control's screen shows, when it shows any that have
        one; else every such step when only one story has it."""

        if self._story_tree is None:
            return []
        steps = self._story_tree.steps_saying(label)
        shown = {StoryLink.from_shown("Story", written).key for written in self._screen_of(control).get_fact("story_keys") or []}
        on_screen = [step for step in steps if StoryTree.key_of(step).split(KEY_SEPARATOR)[0] in shown]
        return on_screen or (steps if len(steps) == 1 else [])

    def _screen_of(self, control: Node) -> Node:
        """The screen whose region holds control."""
        return self._graph.edges.nearest_of_type(control, "Screen") or control

    def _property_at(self, path: str) -> Node | None:
        """The property a bound field's path ends on: the Clean Engineering property called by the path's last part on
        the class called by the part before it, as ``book.title`` is ``title`` on ``Book``. A path of one part, or one
        no single property answers, leads to none."""

        clean = self._graph.practices.loaded(CleanEngineering)
        parts = [part for part in path.split(_PATH_SEPARATOR) if part]
        if clean is None or len(parts) < 2:
            return None
        owner, name = parts[-2].replace("_", "").casefold(), parts[-1]
        found = [
            member
            for member in clean.reading.in_graph.nodes("Property")
            if member.name == name and str(member.get_fact("owner") or "").replace("_", "").casefold() == owner
        ]
        return found[0] if len(found) == 1 else None
