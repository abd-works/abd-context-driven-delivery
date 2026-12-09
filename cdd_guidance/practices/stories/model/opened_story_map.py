"""The file a story map was opened from in a session, and how an edit is saved through the knowledge graph: every file
holding a node the edit changed is written, through the Render action's write path."""

from __future__ import annotations

import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Callable, NoReturn

from harness.annotations.name import Name
from harness.graph.file_lines import long_path
from harness.graph.file_texts import FileChangedOutside
from harness.graph.location import Location
from harness.graph.drawn_board import DrawnBoard
from harness.graph.node_lines import NodeLines
from harness.graph.saved_graph import WRITTEN_IN_FACT
from harness.guidance.kept_document import KeptDocument
from harness.guidance.practice_formats import Rendered, RenderRequest
from harness.markdown.format import Format
from harness.whiteboard import Whiteboard

from cdd_guidance.practices.stories.model.node_changes import FilesWritten, NodeChanges, said
from harness.graph.drawn_taken_out import DrawnTakenOut
from cdd_guidance.practices.stories.model.links_followed import LinksFollowed
from cdd_guidance.practices.stories.model.merged_line_edits import MergedLineEdits
from cdd_guidance.practices.stories.model.moved_in_graph import StoryMovedInGraph
from cdd_guidance.practices.stories.model.story_map_files import CONTEXT_FOLDER, STORY_FILE_SUFFIXES, STORY_TESTS_FOLDER, StoryMapFiles, is_story_map_file, map_files_beside

if TYPE_CHECKING:
    from harness.graph.change_log import NodeChange
    from harness.graph.graph import Node
    from harness.graph.graph import Graph
    from harness.guidance.guidance import FidelityGuidance
    from space.session.session import Session

    from cdd_guidance.practices.stories.model.project_story_files import ProjectStoryFiles
    from cdd_guidance.practices.stories.model.markdown.outline_node_lines import OutlineNodeLines
    from cdd_guidance.practices.stories.model.markdown.scenario_node_lines import ScenarioNodeLines
    from cdd_guidance.practices.stories.model.markdown.thin_slice import DeliveredLines
    from cdd_guidance.practices.stories.model.story_map import Increment, StoryMap, StoryNode
    from cdd_guidance.practices.stories.model.story_test_blocks import StoryTestBlock


# A heading of an epic, a sub-epic or a story, as a story map writes it (``# (E) ...``, ``### (S) ...``) and a scenarios
# file does (``# Sub-epic: ...``, ``## Story: ...``).
_EPIC_OR_STORY_HEADING = re.compile(r"^#{1,6}\s+(?:\((?:E|S)\)|(?:sub-)?epic:|story:)", re.IGNORECASE | re.MULTILINE)
# The kinds of node (``semantic_type``) such a heading writes.
_HEADED_KINDS = ("Epic", "Story")
# The suffix of a markdown file.
MARKDOWN_SUFFIX = ".md"
# The characters a line of a file may end with.
_LINE_ENDINGS = "\r\n"
# The drawn format a board in Claude is saved in.
WHITEBOARD = "whiteboard"


class StoryMapEditRefused(Exception):
    """An edit the story map will not save: the node cannot take it, or writing the map would change its file beyond
    the edit."""

    def __init__(self, node: StoryNode, operation: str, reason: str) -> None:
        super().__init__(f"{operation} on {node.name} refused: {reason}")
        self.node = node
        self.operation = operation
        self.reason = reason


@dataclass(frozen=True)
class LinesEdit:
    """An edit written on the own lines of the nodes the graph holds of part: write writes it on each node's lines,
    change has the knowledge graph take it on its nodes (*MovedInGraph*), and also, when given, is another file and what
    writes the edit there, such as a thin slice's bullet naming a story renamed."""

    part: StoryNode
    nodes: list[Node]
    write: Callable[[NodeLines, Node], bool]
    change: Callable[[StoryMovedInGraph], bool]
    also: tuple[Path, Callable[[], bool]] | None = None
    # Each heading another markdown file writes one of the nodes under, such as a story's heading in its scenarios
    # file, with that node, written as write writes the node's own lines.
    headings: list[tuple[Node, Location]] = field(default_factory=list)


class OpenedStoryMap:
    """*OpenedStoryMap* is where one story map was opened in a session: the file, the session's Stories practice that
    reads and writes it, and the session whose knowledge graph builds the map the Story UI and an agent edit
    (``shown``). It owns the writes of that file and of the files rendered beside it.

    An edit is saved on the own lines of the nodes it changes (*LinesEdit*), in this file and each other markdown file
    the knowledge graph reads them from, and the graph takes the change on its nodes (*MovedInGraph*); an edit no
    node's lines write is refused by name, every file left as it was. The drawings and story tests beside the file are
    written by the node's other formats (*StoryNode* ``lines_written_in``). A story test in code, which is merged onto
    its story map, is opened to be read. ``refusal`` says why an edit is refused."""

    def __init__(self, path: Path, session: Session) -> None:
        # The story map's module imports this one, so the class whose practice reads the file is imported when opened.
        from cdd_guidance.practices.stories.model.story_map import StoryMap

        self._path = Path(path).resolve()
        # Where the knowledge graph last read the file: a save that moves the file, as a rename of its sub-epic does,
        # finds the lines of its nodes where the graph read them.
        self._read_from = self._path
        self._session = session
        # The session's own Stories practice, the one its graph holds, reads and writes the file.
        self._stories = session.graph.practices.of(StoryMap.practice_class)
        # The map last shown, which the tools edit and a save writes; none until it is shown.
        self._story_map: StoryMap | None = None
        # The last change of the session graph's change log when the map was last shown: an edit on it made after
        # another edit is made on the map shown again.
        self.shown_at = 0
        # The thin slice's text as the map was last shown, so a save merges its own change to the increments into the
        # thin slice as it is then, keeping one another call saved in between.
        self._shown_slice: str | None = None
        # How many epics and stories the map last shown held, so a save can tell the headings an edit removed from
        # those the knowledge graph did not read.
        self._headed_shown = 0
        # What each part of the map last shown said, by its path: a save finds the parts the edit renamed and removed
        # from it (*NodeChanges*).
        self._parts_shown: dict[str, tuple] = {}
        # Each epic and story of the map last shown, as its kind and name, in map order: a drawing beside the file that
        # names one otherwise at its place was edited in the drawing alone.
        self._names_shown: list[tuple[str, str]] = []

    @property
    def graph(self) -> Graph:
        """The session's knowledge graph, whose change log keeps every edit made on the map."""
        return self._session.graph

    @property
    def _taking_turns(self) -> threading.RLock:
        """The lock edits of the session's graph take turns by, from keeping a change to writing it, which a map is shown
        under so it is never shown half written."""
        return self._session.graph.changes.taking_turns

    @property
    def file(self) -> str:
        """The file, as a path from the project."""
        return self._session.paths.from_project(self._path)

    @property
    def path(self) -> Path:
        """The file, as a path on disk."""
        return self._path

    @property
    def fidelity(self) -> FidelityGuidance:
        """The fidelity of the session's Stories practice that declares the file: the story map for story-map.md,
        scenarios for a scenario file, acceptance tests for a story test. A session that moved the practice's root
        (outputs.<practice>.root) puts the file under that root, so a fidelity whose files the session lists there
        declares it too. A file the session's knowledge graph read the map from is at the fidelity the graph placed it
        at, wherever it lies."""
        # The graph's placement is worked out only when a fidelity's own declaration does not name the file first, as
        # the story map's names story-map.md: working it out reads every node of the practice.
        return next(fidelity for fidelity in self._stories.fidelities if fidelity.declared.includes(self.file) or self._lists(fidelity) or fidelity.name == self._placed_at)

    @property
    def _placed_at(self) -> str:
        """The fidelity the session's knowledge graph placed the file at; empty when it placed it at none."""
        return self._stories.files.fidelity_of(self._path)

    def _lists(self, fidelity: FidelityGuidance) -> bool:
        """Whether the session lists the file among the fidelity's files, which are paths from the project."""
        return any(Path(entry.path).as_posix() == Path(self.file).as_posix() for entries in fidelity.session_output.written.files().values() for entry in entries)

    @property
    def own_format(self) -> Format:
        """The format the file is written in, which reads its extension."""
        return Format(self._stories.formats.reading(self._path))

    @property
    def keeps_increments(self) -> bool:
        """Whether the file keeps increments, in the thin slice beside it, as a markdown story map does."""
        return is_story_map_file(self._path) and self.own_format == Format("markdown")

    @property
    def refusal(self) -> str:
        """Why an edit is not saved; empty when it is. A story test in code is read, merged onto its story map, and not
        edited, since its scenarios are written in its scenarios file."""
        if self._story_files.reader_of(self._path) is None:
            return ""
        return f"{self.file} is a story test, which is read and not edited: edit the scenarios file it writes"

    def _refused_off_own_lines(self) -> NoReturn:
        """Refuse an edit no file's own lines write yet, leaving every file as it was: an edit is written on the lines
        of the nodes it changes and nowhere else, so one they cannot take is refused by name rather than written by
        rendering the whole file."""
        raise StoryMapEditRefused(self._story_map, "save", f"{self.file} cannot write this edit on its own lines yet")

    def folders_moved(self, path: str, name: str) -> None:
        """Move the folder of story files the node at path, now called name, kept them in to the folder its new path
        names, each story file named for the node renamed with it, its scenarios file and its story tests in code alike,
        and have the knowledge graph read the moved files
        where they now are: a rename is a move."""
        story_tests = self._story_tests_folder
        folder, own = (story_tests / path, path.rsplit("/", 1)[-1]) if story_tests is not None else (None, "")
        new = Name(name).kebab
        if folder is None or new == own or not folder.is_dir():
            return
        written = FilesWritten()
        written.moved(folder, folder.with_name(new), Name(own).snake, Name(name).snake, (*STORY_FILE_SUFFIXES, *(reader.story_file_suffixes[0] for reader in self._story_files.code_readers)))
        self._session.session_graph.read_again(written.moved_files)

    @property
    def _story_tests_folder(self) -> Path | None:
        """The folder this map's story files sit in, named for the map's epics: the story_tests beside the map, or beside
        the .context that keeps it; none when there is none."""
        folder = self._path.parent
        candidates = [folder / STORY_TESTS_FOLDER, *([folder.parent / STORY_TESTS_FOLDER] if folder.name == CONTEXT_FOLDER else [])]
        return next((each for each in candidates if each.is_dir()), None)

    def links_followed(self) -> LinksFollowed:
        """The paths of the map last shown, before an edit made on it, whose save rewrites each link from another
        practice's file to a path the edit changed (*LinksFollowed*)."""
        return LinksFollowed(self._story_map, self._session)

    def save_renamed(self, part: StoryNode) -> StoryMap:
        """Save the rename of part, made on the map last shown, by writing its new name in the heading of each markdown
        file the knowledge graph read a node of its path from, and of each heading a scenarios file writes it under
        (``StoriesReading.headings_of``) (*NodeLines* ``renamed``), every other line left as it was, and each bullet of the thin slice naming it when an increment
        delivers it, and having the graph call those nodes by it (*MovedInGraph* ``renamed``). Answer the map as it then
        holds it. The folder of story files its old path names moves once every format wrote the rename
        (``folders_moved``). Refused when the graph holds no node of its path in markdown, or an increment retires it."""
        nodes = self._nodes_in_markdown(part)
        if not nodes or any(part in increment.retires for increment in self._story_map.increments):
            self._refused_off_own_lines()
        old = nodes[0].name
        delivered = any(part in increment.stories for increment in self._story_map.increments)
        headings = [(node, place) for node in nodes for place in self._stories.reading.headings_of(node) if place.file.endswith(MARKDOWN_SUFFIX)]
        return self._save_on_own_lines(LinesEdit(part, nodes, lambda lines, node: lines.renamed(node.name, part.name), lambda in_graph: in_graph.renamed({part.read_path: part.name}), self._slice_renamed(old, part.name) if delivered else None, headings))

    def _nodes_in_markdown(self, part: StoryNode) -> list[Node]:
        """The knowledge graph's nodes at part's path read from a markdown file, such as the story map and a story's
        scenarios file; the formats written beside them write it there themselves."""
        if self.refusal or not part.read_path:
            return []
        return [node for node in self._graph_nodes(part) if node.source is not None and node.source.file.endswith(MARKDOWN_SUFFIX)]

    def save_actor_changed(self, story: StoryNode) -> StoryMap:
        """Save the actor change of story, made on the map last shown, by writing its heading on the story map pointing
        from its first actor (*OutlineNodeLines* ``actor_changed``), every other line left as it was, and having the
        knowledge graph read the map again; answer the map as it then holds it. Refused (``_refused_off_own_lines``) when
        the story is not written on its own lines of an outline story map."""
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.outline_node_lines import OutlineNodeLines

        root = Path(self._stories.reading.in_graph.source_root)
        nodes = [node for node in self._nodes_in_markdown(story) if is_story_map_file(root / node.source.file)]
        if not nodes:
            self._refused_off_own_lines()
        with self._taking_turns:
            self._refuse_changed_by_hand()
            wrote = [OutlineNodeLines(node, self._session.graph.file_texts).actor_changed(" ".join(story.actors[:1])) for node in nodes]
            self._session.session_graph.read_again(sorted({(root / node.source.file).resolve() for node in nodes}))
        if not all(wrote):
            self._refused_off_own_lines()
        return self.shown()

    def _slice_renamed(self, old: str, new: str) -> tuple[Path, Callable[[], bool]] | None:
        """The thin slice beside the file, and the write of it with each bullet naming the story called old naming new
        (*DeliveredLines* ``renamed``), answering whether it held such a bullet; none when the file keeps no thin
        slice."""
        return self._slice_written(lambda lines: lines.renamed(old, new))

    def _slice_undelivered(self, delivered: list[tuple[str, Increment]]) -> tuple[Path, Callable[[], bool]] | None:
        """The thin slice beside the file, and the write of it with the bullet of each story named in delivered taken
        out of the increment delivered names with it (*DeliveredLines* ``undelivered``), answering whether it writes
        each such increment once; none when the file keeps no thin slice."""
        # The thin slice's markdown imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.thin_slice import DeliveredLines

        def undelivered(lines: DeliveredLines) -> str | None:
            text = lines.undelivered(*delivered[0])
            for story, increment in delivered[1:]:
                text = DeliveredLines(text).undelivered(story, increment) if text is not None else None
            # A story removed from the map leaves no blank lines at the end of the thin slice, as its render left none.
            return text.rstrip("\r\n") + "\n" if text is not None else None

        return self._slice_written(undelivered)

    def _slice_written(self, change: Callable[[DeliveredLines], str | None]) -> tuple[Path, Callable[[], bool]] | None:
        """The thin slice beside the file, and the write of the text change makes of it, through the lines the knowledge
        graph keeps of the file (*NodeLines* ``rewrite_file`` on its File node), so the graph's nodes read from it below
        the change move with it, answering whether change made one; none when the file keeps no thin slice."""
        # The thin slice's markdown imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.thin_slice import DeliveredLines

        path, texts = self._slice_path, self._session.graph.file_texts
        if path is None:
            return None

        def write() -> bool:
            text = change(DeliveredLines("".join(texts.of(path))))
            if text is None:
                return False
            self._file_rewritten(path, text)
            return True

        return path, write

    def save_described(self, part: StoryNode) -> StoryMap:
        """Save the description edit of part, made on the map last shown, by writing the lines under its heading in this
        file (*OutlineNodeLines* ``described``), or between a scenario's heading and its first step in its scenarios
        file (*ScenarioNodeLines* ``described``), every other line left as it was, and giving the graph's node read from
        this file the description (*MovedInGraph* ``given_descriptions``); answer the map as it then holds it. An epic or
        story edited through a scenarios file keeps its description on the story map the graph read it from, so it is
        written there (``_described_on``), and one no story map holds under its heading in the scenarios file. Refused
        when the graph holds no node of part read from this file."""
        # The story map's module imports this one, and the markdown story map's module imports it.
        from cdd_guidance.practices.stories.model.markdown.outline_node_lines import OutlineNodeLines
        from cdd_guidance.practices.stories.model.story_map import Increment, Scenario

        if isinstance(part, Increment):
            return self._save_increment_described(part)
        on_map = is_story_map_file(self._path)
        holding = self._map_holding(part) if not on_map and not isinstance(part, Scenario) else None
        if holding is not None:
            return self._described_on(holding, part)
        nodes = [node for node in self._nodes_in_markdown(part) if node.source.file == self._file_in_graph] if on_map else self._nodes_read_here(part)
        if not nodes:
            self._refused_off_own_lines()
        texts = self._session.graph.file_texts
        # An epic or story no story map holds keeps its description under its heading in its scenarios file, as an
        # outline writes it.
        headed = on_map or isinstance(part, Scenario)
        return self._save_on_own_lines(LinesEdit(part, nodes, lambda lines, node: (lines if headed else OutlineNodeLines(node, texts, self._heading_lines(node))).described(part.description_text) is None, lambda in_graph: in_graph.given_descriptions({part.read_path: part.description_text})))

    def _heading_lines(self, node: Node) -> Location:
        """The heading node is read at and the lines under it up to the next heading, such as the scenarios under a
        story's heading in its scenarios file, which its description is written among."""
        lines = self._session.graph.file_texts.of(Path(self._stories.reading.in_graph.source_root, node.source.file).resolve())
        start = node.source.start_line
        end = next((at for at in range(start + 1, len(lines) + 1) if lines[at - 1].lstrip().startswith("#")), len(lines) + 1) - 1
        return Location(node.source.file, start, end)

    def _map_holding(self, part: StoryNode) -> OpenedStoryMap | None:
        """The story map the knowledge graph read part from, opened in the session; none when it read part from no
        story map."""
        root = Path(self._stories.reading.in_graph.source_root)
        held = [root / node.source.file for node in self._graph_nodes(part) if node.source is not None]
        return next((OpenedStoryMap(path, self._session) for path in held if is_story_map_file(path) and path.resolve() != self._path), None)

    def _described_on(self, holding: OpenedStoryMap, part: StoryNode) -> StoryMap:
        """Save part's description, an epic or story edited through this file, on holding, the story map that holds it,
        as an edit of that map's own node, then answer this file's map as the graph then holds it."""
        holding.shown().part_with(part.read_path).edit_description(part.description_text)
        return self.shown()

    def _save_on_own_lines(self, edit: LinesEdit) -> StoryMap:
        """Write each of the edit's nodes' own lines (its write), and the lines its also writes in another file, such as
        a thin slice's bullet naming a story renamed, draw the drawings chosen beside the file again, and have the
        knowledge graph take its change on its nodes rather than read the files again; answer the map edited, which the
        graph now holds, without reading the files back. When a node's lines do not write the edit, or the graph cannot
        take it, every file is put back as it was and the edit refused (``_refused_off_own_lines``)."""
        edited, texts = self._story_map, self._session.graph.file_texts
        with self._taking_turns:
            self._refuse_changed_by_hand()
            paths = self._paths_written(edit)
            before = {path: "".join(texts.of(path)) for path in paths}
            written = FilesWritten()
            if self._written_on_lines(edit) and self._taken_in_graph(edit, paths, written):
                # An edit of a batch but its last sends no answer, so the map is not built again for one: the map
                # edited stands for it, and the next edit shows the map again from the graph.
                return edited if self.graph.answers_put_off else self._shown_as_held()
            written.put_back()
            for path, text in before.items():
                texts.write(path, text.splitlines(keepends=True))
            self._session.session_graph.read_again([*paths, *written.paths])
        self._story_map = edited
        self._refused_off_own_lines()

    def _paths_written(self, edit: LinesEdit) -> list[Path]:
        """The files the edit writes: each of its nodes', and its other file."""
        root = Path(self._stories.reading.in_graph.source_root)
        return sorted({(root / node.source.file).resolve() for node in edit.nodes} | {(root / place.file).resolve() for _, place in edit.headings} | ({edit.also[0]} if edit.also is not None else set()))

    def _written_on_lines(self, edit: LinesEdit) -> bool:
        """Write the edit on each of its nodes' lines and in its other file; whether every one wrote it. Refused when a
        file changed outside since it was kept."""
        texts = self._session.graph.file_texts
        wrote = [edit.write(self._lines_of(node), node) for node in edit.nodes] + [edit.write(NodeLines(node, texts, place), node) for node, place in edit.headings] + ([edit.also[1]()] if edit.also is not None else [])
        return all(wrote)

    def _taken_in_graph(self, edit: LinesEdit, paths: list[Path], written: FilesWritten) -> bool:
        """Have the knowledge graph take the edit's change on its nodes; whether it could."""
        in_graph = StoryMovedInGraph(self._stories.reading.in_graph, self._file_in_graph)
        return self._session.session_graph.changed_in_place([*paths, *written.paths], lambda: edit.change(in_graph))

    def _lines_of(self, node: Node) -> NodeLines:
        """The lines node is written on, as its file's format writes them: an outline story map's
        (*OutlineNodeLines*), else a scenarios document's (*ScenarioNodeLines*)."""
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.outline_node_lines import OutlineNodeLines
        from cdd_guidance.practices.stories.model.markdown.scenario_node_lines import ScenarioNodeLines

        path = Path(self._stories.reading.in_graph.source_root) / node.source.file
        kind = OutlineNodeLines if is_story_map_file(path) else ScenarioNodeLines
        return kind(node, self._session.graph.file_texts)

    def save_moved(self, moved: StoryNode, before: StoryNode) -> StoryMap:
        """Save the move of moved to just before before, made on the map last shown, by moving the lines moved and every
        node under it are written on in this file to just before before's heading (*OutlineNodeLines* ``moved_before``),
        every other line left as it was, and having the knowledge graph make the move on its nodes (*MovedInGraph*
        ``made``); answer the map as it then holds it. A move leaves every increment as it was, so the thin slice is not
        written. Refused (``_refused_off_own_lines``) when this file is not a markdown outline or its graph holds no node
        of either read from it. An increment is moved in the thin slice beside the file (``_save_increment_moved``)."""
        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        if any(moved is increment for increment in self._story_map.increments):
            return self._save_increment_moved(moved, before)
        nodes, others = self._nodes_read_here(moved), self._nodes_read_here(before)
        if nodes and others and self._is_scenario_here(moved):
            return self._save_on_own_lines(LinesEdit(moved, nodes, lambda lines, node: lines.move_before(self._lines_of(others[0])) is None, lambda in_graph: in_graph.made(moved.read_path, before.read_path)))
        if nodes and others and self._is_step_here(moved):
            return self._save_step_moved(moved, nodes[0], others[0])
        if not nodes or not others or not is_story_map_file(self._path):
            self._refused_off_own_lines()
        return self._save_on_own_lines(LinesEdit(moved, nodes, lambda lines, node: lines.moved_before(others[0]), lambda in_graph: in_graph.made(moved.read_path, before.read_path)))

    def _is_step_left_here(self, part: StoryNode) -> bool:
        """Whether part is a step a scenario of this file opened a line with until it left its scenario's steps."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario, Step

        return isinstance(part, Step) and isinstance(part.parent, Scenario) and part not in part.parent.steps and not part.continuation and self._is_scenario_here(part.parent)

    def _is_step_here(self, part: StoryNode) -> bool:
        """Whether part is a step a scenario of this file opens a line with, not one chained onto another."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario, Step

        return isinstance(part, Step) and isinstance(part.parent, Scenario) and part in part.parent.steps and self._is_scenario_here(part.parent)

    def _save_step_moved(self, moved: StoryNode, node: Node, other: Node) -> StoryMap:
        """Move the line moved opens with, and the lines of the steps chained onto it, to just before other's line in its
        scenario (``_step_lines``), and have the knowledge graph read the scenario's steps again in their new order
        (*MovedInGraph* ``steps_read_in_order``), each keeping the places its story tests write it at."""
        texts = self._session.graph.file_texts
        return self._save_steps_again(moved, node, lambda: self._step_lines(node).move_before(NodeLines(other, texts)))

    def _save_step_removed(self, removed: StoryNode, node: Node) -> StoryMap:
        """Take out the line removed opens with, and the lines of the steps chained onto it (``_step_lines``), and have
        the knowledge graph read the scenario's steps again (*MovedInGraph* ``steps_read_in_order``)."""
        return self._save_steps_again(removed, node, lambda: self._step_lines(node).take_out())

    def _save_steps_again(self, step: StoryNode, node: Node, write: Callable[[], None]) -> StoryMap:
        """Write step's lines as write writes them, then have the graph read its scenario's steps again in the order its
        scenario now holds them, each by the path it was held at."""
        scenario = step.parent
        order = [each.read_path for each in scenario.steps]
        return self._save_on_own_lines(LinesEdit(step, [node], lambda lines, held: write() is None, lambda in_graph: in_graph.steps_read_in_order(scenario.read_path, order, self._stories)))

    def _step_lines(self, node: Node) -> NodeLines:
        """The line the step node opens with and the lines of the steps chained onto it, in its scenarios file."""
        held = [edge.child for edge in self._stories.reading.in_graph.edge_index.from_parent("ands", node)]
        last = max([node.source.start_line, *(each.source.end_line for each in held if each.source is not None)])
        return NodeLines(node, self._session.graph.file_texts, Location(node.source.file, node.source.start_line, last))

    def save_moved_under(self, moved: StoryNode, parent: StoryNode) -> StoryMap:
        """Save the move of moved to be the last epic under parent, made on the map last shown, by moving the lines moved
        and every node under it are written on in this file to the end of parent's (*OutlineNodeLines* ``moved_under``),
        each heading one level below parent's, every other line left as it was, and having the knowledge graph make the
        move on its nodes (*MovedInGraph* ``moved_under``), calling moved by the id an epic recorded where it now is
        takes; answer the map as it then holds it. Refused (``_refused_off_own_lines``) when this file is not a markdown
        outline or its graph holds no node of either read from it."""
        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        nodes, parents = self._nodes_read_here(moved), self._nodes_read_here(parent)
        if not nodes or not parents or not is_story_map_file(self._path):
            self._refused_off_own_lines()
        return self._save_on_own_lines(LinesEdit(moved, nodes, lambda lines, node: lines.moved_under(parents[0]), lambda in_graph: in_graph.moved_under(nodes[0], parents[0], moved.recorded_id)))

    @property
    def _file_in_graph(self) -> str:
        """The file as the session's knowledge graph names it (``_named_in_graph``)."""
        return self._named_in_graph(self._path)

    def _named_in_graph(self, path: Path) -> str:
        """path as the session's knowledge graph names a file: a path from the Stories practice's source root."""
        return path.relative_to(Path(self._stories.reading.in_graph.source_root).resolve()).as_posix()

    def save_removed(self, removed: StoryNode) -> StoryMap:
        """Save the removal of removed, and every node under it, made on the map last shown, by taking out the lines it
        and they are written on in this file (*OutlineNodeLines* ``taken_out_with_under``), every other line left as it
        was, and the bullet of each story removed out of the increments of the thin slice that delivered it
        (*DeliveredLines* ``undelivered``), and having the knowledge graph drop those nodes (*MovedInGraph*
        ``removed``); answer the map as it then holds it. A story's scenarios file is left as it was: what a person
        wrote of the story there is theirs to keep or delete. A scenario removed from its scenarios file has its own lines
        taken out there (*ScenarioNodeLines* ``taken_out``). Refused (``_refused_off_own_lines``) when this file is
        neither, or its graph holds no node of removed read from it. An increment is written in the thin slice
        alone (``save_sliced``)."""
        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Example, Increment

        if isinstance(removed, Increment):
            return self._save_increment_removed(removed)
        nodes = self._nodes_read_here(removed)
        if len(nodes) == 1 and isinstance(removed, Example) and not is_story_map_file(self._path):
            return self._save_example_removed(removed, nodes[0])
        if len(nodes) == 1 and self._is_step_left_here(removed):
            return self._save_step_removed(removed, nodes[0])
        if nodes and self._is_scenario_here(removed):
            return self._save_on_own_lines(LinesEdit(removed, nodes, lambda lines, node: lines.taken_out() is None, lambda in_graph: in_graph.removed(removed.read_path)))
        if not nodes or not is_story_map_file(self._path):
            self._refused_off_own_lines()
        return self._save_removed_from_map(removed, nodes)

    def _save_example_removed(self, example: StoryNode, node: Node) -> StoryMap:
        """Take the row example is written on out of its Examples table in this scenarios file (*ExampleNodeLines*), and
        have the knowledge graph drop its node (*MovedInGraph* ``removed``)."""
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.example_node_lines import ExampleNodeLines

        texts, file = self._session.graph.file_texts, Path(self._stories.reading.in_graph.source_root, node.source.file).resolve()
        return self._save_on_own_lines(LinesEdit(example, [], lambda lines, held: True, lambda in_graph: in_graph.removed(example.read_path), (file, lambda: ExampleNodeLines(node, texts).take_out() is None)))

    def _save_removed_from_map(self, removed: StoryNode, nodes: list[Node]) -> StoryMap:
        """Take out the lines removed and every node under it are written on in the story map, and each removed story's
        bullet out of the increments of the thin slice that delivered it; refused (``_refused_off_own_lines``) when the thin slice
        cannot be written."""
        changes = NodeChanges(self._parts_shown, self._story_map)
        delivered = [(story.name, increment) for increment in self._story_map.increments for story in increment.stories if story.read_path in changes.removed]
        changes.made_on_increments(self._story_map)
        also = self._slice_undelivered(delivered) if delivered else None
        if delivered and also is None:
            self._refused_off_own_lines()
        return self._save_on_own_lines(LinesEdit(removed, nodes, lambda lines, node: lines.taken_out_with_under() is None, lambda in_graph: in_graph.removed(removed.read_path), also))

    @property
    def fidelities(self) -> list[FidelityGuidance]:
        """The fidelities of the session's Stories practice, whose files write the parts of the map: the map, its
        scenarios, its story tests."""
        return list(self._stories.fidelities)

    def files_under(self, part: StoryNode, suffixes: frozenset[str]) -> list[Path]:
        """The files with one of suffixes the knowledge graph read the nodes under part from, such as the story tests
        its scenarios were read from, each found through the edges that place them under part's node: the node at the
        path its name now gives it under its parent, which a rename has just changed."""
        path = self._path_under(part.parent.read_path if part.parent is not None else "", part)
        found: set[str] = set()
        pending, seen = list(self._stories.reading.in_graph.nodes_at_path(path)), set()
        while pending:
            each = pending.pop()
            if id(each) in seen:
                continue
            seen.add(id(each))
            if each.source is not None and Path(each.source.file).suffix in suffixes:
                found.add(each.source.file)
            pending.extend(self._stories.reading.in_graph.graph.edges.direct_children(each))
        root = Path(self._stories.reading.in_graph.source_root)
        return sorted(root / file for file in found)

    def story_test_blocks(self, path: str, format: str) -> list[StoryTestBlock]:
        """The block each node the knowledge graph holds at path is written as in a story test of format, a code
        format, at the place the graph holds it at there; none when the graph holds it in no story test of format."""
        # The story test's blocks import the writing of the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.story_test_blocks import StoryTestBlock

        writing = self._stories.formats.adapter_class(format)().writing
        texts = self._session.graph.file_texts
        placed = [node for node in self._stories.reading.in_graph.nodes_at_path(path) if node.places.get(format) is not None and node.places[format].line]
        return [StoryTestBlock(node, texts, format, writing) for node in placed]

    def scenario_blocks_under(self, path: str, format: str) -> list[StoryTestBlock]:
        """The block each scenario the knowledge graph holds directly under the story at path is written as in a story
        test of format, whether or not a scenarios file names the scenario, such as a scenario written only in code."""
        scenarios = [node.path for node in self._stories.reading.in_graph.nodes("Scenario") if node.path.rpartition("/")[0] == path]
        return [block for scenario in dict.fromkeys(scenarios) for block in self.story_test_blocks(scenario, format)]

    def held_on_map(self, part: StoryNode) -> Node | None:
        """The node the knowledge graph holds of part read from a story map, at the path part's name now gives it under
        its parent (``path_now``); none when the graph holds none there."""
        root = Path(self._stories.reading.in_graph.source_root)
        held = self._stories.reading.in_graph.nodes_at_path(self.path_now(part))
        return next((node for node in held if node.source is not None and is_story_map_file(root / node.source.file)), None)

    def placed_in(self, part: StoryNode, format: str, place: Location) -> None:
        """Have the knowledge graph hold part, just written in a story test of format, written at place there, so its
        later edits find its block (``story_test_blocks``)."""
        for node in self._held_nodes(part):
            node.data[WRITTEN_IN_FACT] = {**(node.data.get(WRITTEN_IN_FACT) or {}), format: [place.file, place.line, place.end_line]}

    def _held_nodes(self, part: StoryNode) -> list[Node]:
        """The knowledge graph's nodes of part: those at the path it was read at, or for a part just added, which was
        read at none, the child at its place among its parent's children of its kind under each node of its parent."""
        edges = self._stories.reading.in_graph.edge_index
        if part.read_path:
            return self._stories.reading.in_graph.nodes_at_path(part.read_path)
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario, Step

        kind = "scenarios" if isinstance(part, Scenario) else ("ands" if part.continuation else "steps") if isinstance(part, Step) else ""
        held = part.parent.holding(part) if part.parent is not None else []
        at = next((number for number, each in enumerate(held) if each is part), None)
        children = [[edge.child for edge in edges.from_parent(kind, parent)] for parent in self._held_nodes(part.parent)] if at is not None and kind else []
        return [each[at] for each in children if at < len(each)]

    def actor_written(self, story: StoryNode, format: str) -> bool:
        """Write story's actor on the comment line its story tests in format write it on, in the comments just above the
        line that opens the story's block, as the language's writing writes both (*StoryWriting* ``story_open``); the
        line is put in under those comments when the story had no actor, and taken out when it has none now. Whether
        every story test the knowledge graph read the nodes under story from opens its block so."""
        writing = self._stories.formats.adapter_class(format)().writing
        opening = writing.story_open(story)
        marked = writing.language.comment("Actor: ").strip()
        actor = [line for line in opening if line.strip().startswith(marked)]
        texts = self._session.graph.file_texts
        files = self.files_under(story, frozenset({Format(format).extension}))
        written = [(file, _actor_written_in(texts.of(file), opening[-1].strip(), marked, actor)) for file in files]
        for file, text in written:
            if text is not None:
                self._file_rewritten(file, text)
        return all(text is not None for _, text in written)

    def _file_rewritten(self, path: Path, text: str) -> None:
        """Write path as text through the lines the knowledge graph keeps of the file (*NodeLines* ``rewrite_file`` on
        its File node), so the graph's nodes read from it below the change move with it."""
        texts = self._session.graph.file_texts
        held = self._stories.reading.in_graph.file_node(self._named_in_graph(path))
        if held is None:
            texts.write(path, text.splitlines(keepends=True))
            return
        NodeLines(held, texts).rewrite_file(text)

    def path_now(self, part: StoryNode) -> str:
        """The path the knowledge graph holds part at once an edit renamed it: the kebab case of its name under its
        parent's path."""
        return self._path_under(part.parent.read_path if part.parent is not None else "", part)

    def drawn_again(self, format: str, taken_out: DrawnTakenOut | None = None) -> None:
        """Draw the map last shown again in format, a drawing, over the drawing the session keeps beside the file
        (``_drawing_in``), through the practice's formats, keeping what only the drawing held but for the cells of a
        node removed (taken_out), and the thin slice's drawing in format beside it when there is one, as its
        increments' lanes; each written through the text the graph keeps of it, so a drawing changed by hand is refused
        (*FileChangedOutside*)."""
        self._drawn_over(self._drawing_in(format), Format(format), self._story_map, taken_out)
        self.slice_drawn_again(format, taken_out)

    def draws_in(self, format: str) -> bool:
        """Whether the session keeps a drawing of the file in format beside it."""
        return long_path(self._drawing_in(format)).is_file()

    def slice_drawn_again(self, format: str, taken_out: DrawnTakenOut | None = None) -> None:
        """Draw the increments of the map last shown again in format, a drawing, over the thin slice's drawing beside
        the file, when there is one, without the cells of a node removed (taken_out)."""
        # The Stories formats import the story map's module, which imports this one.
        from cdd_guidance.practices.stories.stories_formats import ThinSlicedMap

        drawing = self._slice_drawing(format)
        if drawing is not None:
            self._drawn_over(drawing, Format(format), ThinSlicedMap(self._story_map), taken_out)

    def slice_renamed(self, part: StoryNode, change: NodeChange, format: str) -> None:
        """Rekey the lane cards of part, renamed by change, and of every story under it on the thin slice's board in
        format beside the file, when there is one (*DrawnBoard* ``node_renamed``), so the next drawing of the slice
        finds each card where a person left it rather than keeping the old card beside a new one."""
        drawing = self._slice_drawing(format)
        if drawing is not None and format == WHITEBOARD:
            DrawnBoard(self._session.graph.file_texts, drawing).node_renamed(part, change)

    def _slice_drawing(self, format: str) -> Path | None:
        """The drawing in format of the thin slice beside the file, when there is one."""
        path = self._slice_path
        drawing = path.with_suffix(Format(format).extension) if path is not None else None
        return drawing if drawing is not None and long_path(drawing).is_file() else None

    def _drawn_over(self, drawing: Path, format: Format, drawn: object, taken_out: DrawnTakenOut | None = None) -> None:
        texts = self._session.graph.file_texts
        held = "".join(texts.of(drawing))
        before = taken_out.from_drawing(format, held) if taken_out is not None else held
        # Handed as the model the graph drew, which a thin slice must be to be drawn as its increments' lanes.
        rendered = self._stories.formats.render(RenderRequest(format, previous=before, drawn=drawn))
        kept = KeptDocument(format, rendered.layout_kept, drawing, rewritten=rendered.rewritten).onto(before, str(rendered.content)).text
        # A board keeps its title and the address it was published to, as the Render action saves it.
        text = Whiteboard.published_to(Whiteboard.titled_for(kept, drawing), Whiteboard.board_in(before, drawing)) if format.name == WHITEBOARD else kept
        texts.write(drawing, text.splitlines(keepends=True))

    def _drawing_in(self, format: str) -> Path:
        """The drawing in format the session keeps beside the file: where the fidelity declaring the file places it
        (``saved_beside``), else beside the file under its own name in format."""
        placed = self.fidelity.session_output.written.saved_beside(self._path, format)
        return placed if placed is not None else self._path.with_suffix(Format(format).extension)

    def _nodes_read_here(self, part: StoryNode) -> list[Node]:
        """The knowledge graph's node at part's path read from this file, a markdown file; none otherwise."""
        if self.refusal or not part.read_path or self.own_format != Format("markdown"):
            return []
        return [node for node in self._graph_nodes(part) if node.source is not None and node.source.file == self._file_in_graph]

    def _graph_nodes(self, part: StoryNode) -> list[Node]:
        """The knowledge graph's nodes of part, one for each file it is written in: those at the path the map shown read
        it at."""
        return self._stories.reading.in_graph.nodes_at_path(part.read_path)

    def save_added(self, added: StoryNode, parent: StoryNode) -> StoryMap:
        """Save added, an epic, sub-epic or story the edit put under parent (the map itself for an epic), made on the map
        last shown, by putting in only its heading, through the lines of the node written just
        above it (*OutlineNodeLines* ``heading_put_after``): after the sibling before it and every node under that
        sibling, else after parent's own lines for a first story, or after parent and every node under it for a first
        sub-epic; every other line left as it was. The knowledge graph takes the addition on its nodes (*MovedInGraph*
        ``added``) and answers the map as it then holds it. A new node is delivered by no increment and has no scenarios
        file, so neither is written. Refused (``_refused_off_own_lines``) when this file is not a markdown outline, or no
        node above it is read from this file, as for the first epic of a map."""
        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        if added in self._story_map.increments:
            return self._save_increment_added(added)
        if self._is_scenario_here(added) or self._is_scenario_here(parent):
            return self._save_added_to_scenarios(added, parent)
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Epic, Story

        if isinstance(parent, Story) and parent.scenarios == [added] and is_story_map_file(self._path):
            return self._save_first_scenarios_file(parent)
        if not isinstance(added, (Epic, Story)):
            self._refused_off_own_lines()
        return self._save_added_to_map(added, parent)

    def _save_added_to_map(self, added: StoryNode, parent: StoryNode) -> StoryMap:
        """Put in added's heading, an epic or story, after the lines of the node written just above it on the story map;
        refused (``_refused_off_own_lines``) when no node above it is read from this file."""
        added.read_path = self._path_under(parent.read_path, added)
        siblings = parent.holding(added)
        place = next(at for at, each in enumerate(siblings) if each is added)
        above = siblings[place - 1] if place else (None if parent is self._story_map else parent)
        nodes = self._nodes_read_here(above) if above is not None else []
        if not nodes or not is_story_map_file(self._path):
            self._refused_off_own_lines()
        under = None if parent is self._story_map else parent.read_path
        is_sibling, is_epic = above is not parent, added in getattr(parent, "epics", [])

        def put(lines: OutlineNodeLines, node: Node) -> bool:
            lines.heading_put_after(added, lines.level + (0 if is_sibling else 1), is_sibling or is_epic)
            return True

        return self._save_on_own_lines(LinesEdit(added, nodes, put, lambda in_graph: in_graph.added(added.read_path, under, self._stories)))

    def _path_under(self, parent: str, added: StoryNode) -> str:
        """The path the knowledge graph will hold added at once its lines are put in under the node at path parent: the
        kebab case of its name, in the folder the Stories schema names for its type (``path: increments``)."""
        schema = self._stories.reading.in_graph.root.schema
        folder = schema.declaring(added.recorded_type, "path") if schema is not None else None
        local = f"{folder.field('path')}/{Name(added.name).kebab}" if folder is not None else Name(added.name).kebab
        return "/".join(level for level in (parent, local) if level)

    def save_example_written(self, example: StoryNode) -> StoryMap:
        """Save a field of example edited, or its rename, made on the map last shown, by writing its row over its own in
        its scenarios file (*ExampleNodeLines* ``row_written``), every other line left as it was, and having the
        knowledge graph take the example as its row now reads (*MovedInGraph* ``example_written``). Refused
        (``_refused_off_own_lines``) when this file is not a scenarios document or the graph holds no node of the example read from
        it."""
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.example_node_lines import ExampleNodeLines

        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        nodes = self._nodes_read_here(example) if not is_story_map_file(self._path) else []
        if len(nodes) != 1:
            self._refused_off_own_lines()
        texts = self._session.graph.file_texts
        return self._save_on_own_lines(LinesEdit(example, [], lambda lines, node: True, lambda in_graph: in_graph.example_written(example.read_path), (Path(self._stories.reading.in_graph.source_root, nodes[0].source.file).resolve(), lambda: ExampleNodeLines(nodes[0], texts).row_written(example))))

    def save_step_said(self, step: StoryNode) -> StoryMap:
        """Save what step now says, made on the map last shown, by writing its line in its scenario's lines in its
        scenarios file (*ScenarioNodeLines* ``step_said``), every other line left as it was, and having the knowledge
        graph take the step as its lines now read (*MovedInGraph* ``step_read_again``, or ``continuations_read_again`` for
        what is chained onto it). Refused
        (``_refused_off_own_lines``) when the step is not a scenario's, or the graph holds no node of its scenario read from this
        file."""
        return self._save_step_lines(step, lambda lines, at: lines.step_said(at, step), True)

    def save_continued(self, continued: StoryNode) -> StoryMap:
        """Save continued, an And or But chained onto a step, made on the map last shown, by putting in its line after
        the line above it (*ScenarioNodeLines* ``continuation_put_after``) and having the graph take the steps chained
        onto that step as they now read, as ``save_step_said`` saves a step."""
        return self._save_step_lines(continued, lambda lines, at: lines.continuation_put_after(at - 1, continued), False)

    def _save_step_lines(self, step: StoryNode, write: Callable[[ScenarioNodeLines, int], bool], whole: bool) -> StoryMap:
        """Write step's lines in its scenario's, as write writes them at step's place among the scenario's step lines,
        and have the graph read the step it is, or continues, again, whole or only what is chained onto it."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario, Step

        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        top = _first_of_chain(step, Step)
        scenario = top.parent
        nodes = self._nodes_read_here(scenario) if isinstance(scenario, Scenario) and self._is_scenario_here(scenario) else []
        if not nodes:
            self._refused_off_own_lines()
        at = _place_among(step, [each for first in scenario.steps for each in (first, *first.ands)])
        place = _place_among(top, scenario.steps)
        return self._save_on_own_lines(LinesEdit(step, nodes, lambda lines, node: write(lines, at), lambda in_graph: (in_graph.step_read_again if whole and step is top else in_graph.continuations_read_again)(scenario.read_path, place, self._stories)))

    def _save_added_to_scenarios(self, added: StoryNode, parent: StoryNode) -> StoryMap:
        """Save a scenario added to a story by putting in its heading after the story's scenario
        before it (*ScenarioNodeLines* ``scenario_put_after``), or a step added to a scenario by putting in its line after
        the scenario's last step (``step_put_after_its_steps``), and having the knowledge graph take it on its nodes
        (*MovedInGraph* ``scenario_added``, ``step_added``). Refused (``_refused_off_own_lines``) when the graph holds no
        node read from this file to put it after, as for a story's first scenario."""
        siblings = parent.holding(added)
        place = next(at for at, each in enumerate(siblings) if each is added)
        if self._is_scenario_here(parent):
            nodes = self._nodes_read_here(parent)
            put, change = (lambda lines, node: lines.step_put_after_its_steps(added) is None), (lambda in_graph: in_graph.step_added(parent.read_path, place, self._stories))
        else:
            added.read_path = self._path_under(parent.read_path, added)
            nodes = self._nodes_read_here(siblings[place - 1]) if place and parent.read_path else []
            put, change = (lambda lines, node: lines.scenario_put_after(added) is None), (lambda in_graph: in_graph.scenario_added(added.read_path, parent.read_path, self._stories))
        if not nodes:
            self._refused_off_own_lines()
        return self._save_on_own_lines(LinesEdit(added, nodes, put, change))

    def _save_first_scenarios_file(self, story: StoryNode) -> StoryMap:
        """Save the first scenario of story, a story of this map with no scenarios file, by writing its scenarios file in
        the story's own folder under story_tests (``{epic}/{sub-epic}/{story}/{story_snake}_story.test.md``), the story
        map left as it was, and having the knowledge graph read that one file. Refused (``_refused_off_own_lines``) when a
        file is already there, since it holds what the graph did not read as this story's."""
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStory

        file = self._session.paths.path_named(self.story_file_of(story.name, story.parent))
        if file.exists():
            self._refused_off_own_lines()
        with self._taking_turns:
            file.parent.mkdir(parents=True, exist_ok=True)
            long_path(file).write_text(MarkdownStory.copy_of(story).scenarios_text(), encoding="utf-8")
            try:
                self._session.session_graph.read_again([file])
            except Exception:
                file.unlink()
                raise
        return self.shown()

    def story_file_of(self, name: str, parent: StoryNode) -> str:
        """The scenarios file a story called name under parent has, as a path from the project: its own folder under
        story_tests (``{epic}/{sub-epic}/{story}/{story_snake}_story.test.md``). Opened on a scenarios file, the
        story_tests folder is the one that file sits in."""
        story_tests = next((folder for folder in self._path.parents if folder.name == STORY_TESTS_FOLDER), self._story_tests_place)
        return self._session.paths.from_project(story_tests / parent.read_path / Name(name).kebab / f"{Name(name).snake}{STORY_FILE_SUFFIXES[0]}")

    @property
    def _story_tests_place(self) -> Path:
        """The folder this map's story files sit in (``_story_tests_folder``), or where it goes when there is none yet:
        beside the .context that keeps the map, else beside the map."""
        folder = self._path.parent
        return self._story_tests_folder or (folder.parent if folder.name == CONTEXT_FOLDER else folder) / STORY_TESTS_FOLDER

    def _is_scenario_here(self, part: StoryNode) -> bool:
        """Whether part is a scenario and this file a scenarios document, not a story map, which writes no scenario."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario

        return isinstance(part, Scenario) and not is_story_map_file(self._path)

    def save_sliced(self) -> StoryMap:
        """Save an edit made on the map last shown that changes its increments alone, such as an increment added or
        removed, by writing only the thin slice beside the file, merged into it as another call may have left it, and
        drawing the drawings chosen beside the file again; the session's knowledge graph reads only the thin slice again,
        onto the story nodes it holds, rather than the map and every story file with it, and answers the map as it then
        holds it. Refused, putting it back, when the map read then does not hold the map edited. Refused
        (``_refused_off_own_lines``) when the file keeps no thin slice."""
        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        with self._taking_turns:
            self._refuse_changed_by_hand()
            if not self.keeps_increments:
                self._refused_off_own_lines()
            taken = self._as_read(self._story_map)
            if taken.slicing is None:
                self._refused_off_own_lines()
            self._write_slice(taken)
            return self._story_map

    def _write_slice(self, taken: StoryMap) -> None:
        """Write the thin slice of taken, merged into it as it is now, and have
        the knowledge graph read them; put back what was written when the map read then does not hold the map edited."""
        changes = NodeChanges(self._parts_shown, self._story_map)
        changes.made_on_increments(self._story_map)
        path = taken.slicing.path
        written = FilesWritten()
        try:
            written.save(path, Format("markdown"), Rendered(Format("markdown"), self._slice_merged(path, taken.slicing.text(taken.increments))), as_read=True)
            self._session.session_graph.read_again(written.paths)
            self._refuse_unless_read_back()
        except StoryMapEditRefused:
            written.put_back()
            raise

    def save_delivered(self, story: StoryNode, increment: Increment) -> StoryMap:
        """Save story delivered by increment and by no other increment, made on the map last shown, by writing only the
        story's bullet lines in the thin slice as it is now (*DeliveredLines*), and drawing the drawings chosen beside
        the file again; answer the map as the knowledge graph reads it once the thin slice is read again. Refused(
        ``_refused_off_own_lines``) when the thin slice does not write the increment once with a label above its stories."""
        return self._save_delivery(story, increment, lambda lines: lines.delivered(story.name, increment))

    def save_undelivered(self, story: StoryNode, increment: Increment) -> StoryMap:
        """Save story no longer delivered by increment, as ``save_delivered`` saves a story delivered."""
        return self._save_delivery(story, increment, lambda lines: lines.undelivered(story.name, increment))

    def _save_increment_moved(self, moved: StoryNode, before: StoryNode) -> StoryMap:
        """Save the move of the increment moved to just before the increment before by moving the lines it is written on
        in the thin slice, each increment's heading numbered again in order (*IncrementNodeLines* ``moved_before``),
        and having the knowledge graph put its node before the other's (*MovedInGraph* ``increment_moved``); refused,
        putting it back, when the map it then shows does not hold the increments in the order of the map last shown.
        Refused (``_refused_off_own_lines``) when the graph holds no node of either read from the thin slice."""
        # The thin slice's markdown imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.increment_node_lines import IncrementNodeLines

        nodes, others = self._increment_nodes(moved), self._increment_nodes(before)
        if not nodes or not others:
            self._refused_off_own_lines()
        texts = self._session.graph.file_texts
        return self._save_on_own_lines(LinesEdit(moved, [], lambda lines, node: True, lambda in_graph: in_graph.increment_moved(nodes[0], others[0]), (self._slice_path, lambda: IncrementNodeLines(nodes[0], texts).moved_before(others[0]))))

    def _save_increment_removed(self, increment: StoryNode) -> StoryMap:
        """Save the removal of increment by taking its lines out of the thin slice, every heading after it numbered again
        (*IncrementNodeLines* ``taken_out``), and having the graph drop its node (*MovedInGraph* ``increment_removed``).
        Saved with the thin slice alone (``save_sliced``) when the graph holds no node of it read from the thin
        slice."""
        # The thin slice's markdown imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.increment_node_lines import IncrementNodeLines

        nodes = self._increment_nodes(increment)
        if not nodes:
            return self.save_sliced()
        texts = self._session.graph.file_texts
        return self._save_on_own_lines(LinesEdit(increment, [], lambda lines, node: True, lambda in_graph: in_graph.increment_removed(nodes[0]), (self._slice_path, lambda: IncrementNodeLines(nodes[0], texts).taken_out() is None)))

    def _save_increment_added(self, added: StoryNode) -> StoryMap:
        """Save added, an increment put after the map's increments, by putting in its lines, as
        the thin slice writes a new increment, after the last increment's (*IncrementNodeLines* ``increment_put_after``),
        and having the graph record it (*MovedInGraph* ``increment_added``). Saved with the thin slice alone
        (``save_sliced``) when it is not the last, or the graph holds no node read from the thin slice of the increment
        before it, as for a map's first increment."""
        # The thin slice's markdown imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.increment_node_lines import IncrementNodeLines

        increments = self._story_map.increments
        nodes = self._increment_nodes(increments[-2]) if len(increments) > 1 and increments[-1] is added else []
        if not nodes:
            return self.save_sliced()
        added.read_path = self._path_under("", added)
        texts, slice_file = self._session.graph.file_texts, self._named_in_graph(self._slice_path)

        def put() -> bool:
            IncrementNodeLines(nodes[0], texts).increment_put_after(added.name)
            return True

        return self._save_on_own_lines(LinesEdit(added, [], lambda lines, node: True, lambda in_graph: in_graph.increment_added(added.read_path, slice_file, self._stories), (self._slice_path, put)))

    def _save_increment_described(self, increment: StoryNode) -> StoryMap:
        """Save the description edit of increment by writing the lines between its heading and the label above its
        stories in the thin slice (*IncrementNodeLines* ``described``) and giving the graph's node of it the description
        (*MovedInGraph* ``increment_described``). Refused (``_refused_off_own_lines``) when the graph holds no node of it
        read from the thin slice."""
        # The thin slice's markdown imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.increment_node_lines import IncrementNodeLines

        nodes = self._increment_nodes(increment)
        if not nodes:
            self._refused_off_own_lines()
        texts = self._session.graph.file_texts
        return self._save_on_own_lines(LinesEdit(increment, [], lambda lines, node: True, lambda in_graph: in_graph.increment_described(nodes[0], increment.description_text), (self._slice_path, lambda: IncrementNodeLines(nodes[0], texts).described(increment.description_text))))

    def _increment_nodes(self, increment: StoryNode) -> list[Node]:
        """The knowledge graph's node of increment read from the thin slice beside the file; none when it keeps none."""
        path = self._slice_path
        if path is None or self.refusal:
            return []
        file = self._named_in_graph(path)
        return [node for node in self._stories.reading.in_graph.nodes() if node.source is not None and node.source.file == file and node.type == "Increment" and node.name == increment.name][:1]

    @property
    def _slice_path(self) -> Path | None:
        """The thin slice beside the file, when it keeps one."""
        path = StoryMapFiles(self._path.parent).thin_slicing() if self.keeps_increments else None
        return path.resolve() if path is not None else None

    def _save_delivery(self, story: StoryNode, increment: Increment, edit: Callable[[DeliveredLines], str | None]) -> StoryMap:
        """Write the thin slice as edit writes its lines (``_slice_written``) and have the knowledge graph relate story
        to increment as it now delivers it, or not, on the nodes it holds (*MovedInGraph* ``delivered``); refused,
        putting it back, when the map it then shows does not read back as edited. Refused (``_refused_off_own_lines``)
        when the file keeps no thin slice or the graph holds no node of the story or the increment."""
        if self.refusal:
            raise StoryMapEditRefused(self._story_map, "save", self.refusal)
        slice_written = self._slice_written(edit)
        increments = self._increment_nodes(increment)
        story_node = self._stories.reading.in_graph.node_at_path(story.read_path) if story.read_path else None
        if slice_written is None or not increments or story_node is None:
            self._refused_off_own_lines()
        delivers = any(each is story for each in increment.stories)
        return self._save_on_own_lines(LinesEdit(story, [], lambda lines, node: True, lambda in_graph: in_graph.delivered(story_node, increments[0], delivers), slice_written))

    def _refuse_changed_by_hand(self) -> None:
        """Refuse the edit when the file changed by hand since the knowledge graph read it (*FileChangedOutside*): the
        map the edit was made on does not hold that change, so writing the map would undo it. The node that persists
        the edit tells the chat the hand edit, and the change waits in the log for graph.synch."""
        manifest = self._session.graph.manifest
        if manifest is not None and manifest.file_key.changed_since_read(self._path):
            raise FileChangedOutside(self._path, [], long_path(self._path).read_text(encoding="utf-8").splitlines(keepends=True))

    def _slice_now(self) -> str | None:
        """The text of the thin slice beside the file now; none when it has none."""
        found = StoryMapFiles(self._path.parent).thin_slicing()
        return long_path(found).read_text(encoding="utf-8") if found is not None and long_path(found).is_file() else None

    def _slice_merged(self, path: Path, sliced: str) -> str:
        """The thin slice at path once the edit is written: sliced, when the file still holds the text the map was shown
        with; else the lines the edit changed merged into the file as another call left it (*MergedLineEdits*), so
        neither edit is lost. Refused when both changed the same lines."""
        now = long_path(path).read_text(encoding="utf-8") if long_path(path).is_file() else ""
        if self._shown_slice is None or now == self._shown_slice:
            return sliced
        merged = MergedLineEdits(self._shown_slice, sliced).applied_to(now)
        if merged is None:
            raise StoryMapEditRefused(self._story_map, "save", f"another edit changed {path.name} where this edit changes it: show the map again and repeat the edit")
        return merged

    def shown(self) -> StoryMap:
        """The map as the session's knowledge graph holds its file (*GraphStoryMap*), the graph loaded first when it is
        not yet: what the Story UI shows every two seconds, and what its tools edit and save. A loaded graph reads no
        file for it: an edit changes the graph as it writes its lines, and a hand edit is told to the chat when an edit
        meets it, never read over in silence."""
        self._session.session_graph.current_of(self._stories.key, [self._path, *map_files_beside(self._path)])
        return self._shown_as_held()

    def shown_with_hand_edits(self) -> StoryMap:
        """The map as shown, its file and the drawings and thin slice beside it first read again when a hand changed them
        since the graph read them (``GraphReads.read_changed_by_hand``), so a person who edits the map by hand sees the
        edit the next time it is shown. An edit's own load reads no file this way: it takes the hand edit as it writes."""
        if self.graph.reads.read_changed_by_hand([self._path, *map_files_beside(self._path)]):
            return self._shown_as_held()
        return self._story_map

    def _shown_as_held(self) -> StoryMap:
        """The map as the session's knowledge graph holds its file now, without making the graph current first: what an
        edit just made on the graph reads back as, since the graph took the edit in place."""
        # The story map's module imports this one, so the map made from the graph is imported when it is shown.
        from cdd_guidance.practices.stories.model.graph_story_map import GraphStoryMap

        with self._taking_turns:
            shown = GraphStoryMap(self._stories.reading.story_tree, [self._path], self._session.checkout.root).story_map()
            shown.opened = self
            self._story_map = shown
            self.shown_at = self.graph.changes.last_position
            self._read_from = self._path
            self._shown_slice = self._slice_now()
            self._headed_shown = _headed_parts(shown)
            self._parts_shown = {part.read_path: said(part) for part in shown.written_parts if part.read_path}
            self._names_shown = _headed_names(shown)
            return shown

    @property
    def in_scope(self) -> set[str]:
        """The paths of the part of the map the session's ticket covers: each story it links by path and each epic
        above one, as the session's knowledge graph holds them as the map was shown, which is not made current again
        for it. Empty when the ticket links no story; a link to a path no story stands at covers nothing."""
        linked = self._session.story_paths
        held = self._stories.reading.in_graph
        stories = [node for path in linked for node in held.nodes_at_path(path) if node.type == "Story"]
        return {node.path for story in stories for node in self._with_epics_above(story) if node.path}

    def _with_epics_above(self, story: Node) -> list[Node]:
        """story and each node above it, up to its practice's root."""
        found = [story]
        while found[-1].parent is not None:
            found.append(found[-1].parent)
        return found

    @property
    def _story_files(self) -> ProjectStoryFiles:
        """The Stories files of the session's project, which read the file as its format writes it."""
        return self._stories.story_files(self._session.checkout.root)

    def _as_read(self, edited: StoryMap) -> StoryMap:
        """edited, as the map its format reads the file as says it once edited (*StoryMapAsRead*)."""
        # The map as read imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.story_map_as_read import StoryMapAsRead

        return StoryMapAsRead(self._stories.reading.maps_as_read.of(self._path, self._session.checkout.root)).take(edited)

    def _refuse_unless_read_back(self) -> None:
        """Refuse the edit when the session's knowledge graph does not read the file, once written, as holding the
        nodes of the map edited for it."""
        edited = self._story_map
        read, kept = self._nodes_held(self._shown_as_held()), self._nodes_held(edited)
        if read != kept:
            raise StoryMapEditRefused(edited, "save", f"{self.file} would not keep the edit: {self.own_format} does not read it back: {_first_difference(read, kept)}")

    def _nodes_held(self, story_map: StoryMap) -> list[tuple]:
        """Every epic, story, scenario and step under story_map's epics, as its kind and name, in map order, then each
        increment with the stories it delivers and retires: what a file and its thin slice must read back as for an edit
        to be kept. An increment's stories are compared by name alone, in no order: a story moved on the map changes
        its place among its increment's stories in the map edited, while the thin slice keeps listing them in its own
        order, and no edit orders the stories of an increment."""
        held: list[tuple] = []
        pending = list(reversed(story_map.epics))
        while pending:
            node = pending.pop()
            held.append((node.semantic_type(), node.name))
            pending.extend(reversed(node.parts))
        for increment in story_map.increments:
            held.append((increment.semantic_type(), increment.name, sorted(story.name for story in increment.stories), sorted(story.name for story in increment.retires)))
        return held


def _actor_written_in(lines: list[str], opening: str, marked: str, actor: list[str]) -> str | None:
    """lines, a story test's, with actor, the story's actor line or none, written over the actor line among the
    comments just above opening, the line its story's block opens with, or under those comments when they hold none;
    none when the file holds no such line."""
    stripped = [line.strip() for line in lines]
    if opening not in stripped:
        return None
    at = stripped.index(opening)
    top = at
    while top > 0 and stripped[top - 1].startswith(marked[0]):
        top -= 1
    held = next((number for number in range(top, at) if stripped[number].startswith(marked)), None)
    ending = lines[at][len(lines[at].rstrip(_LINE_ENDINGS)):]
    start, end = (held, held + 1) if held is not None else (at, at)
    return "".join(lines[:start] + [f"{line}{ending}" for line in actor] + lines[end:])


def _first_of_chain(step: StoryNode, step_class: type) -> StoryNode:
    """The step an And or But is chained onto, followed up to the first, which is not chained onto a step; step itself
    when it is chained onto none."""
    top = step
    while isinstance(top.parent, step_class):
        top = top.parent
    return top


def _place_among(part: StoryNode, parts: list[StoryNode]) -> int:
    """Where part is among parts, by identity."""
    return next(index for index, each in enumerate(parts) if each is part)


def _first_difference(read: list[tuple], kept: list[tuple]) -> str:
    """Where the nodes read back from a file first part from the nodes the edit holds, as the chat told of the refusal
    needs it to find the cause: the node at that place in each, or which list ends first."""
    for place, (read_node, kept_node) in enumerate(zip(read, kept)):
        if read_node != kept_node:
            return f"node {place + 1} reads back as {read_node} where the edit holds {kept_node}"
    return f"it reads back {len(read)} nodes where the edit holds {len(kept)}"


def _headed_names(story_map: StoryMap) -> list[tuple[str, str]]:
    """Every epic, sub-epic and story of story_map, the parts a heading of its file writes, as its kind and name, in
    map order."""
    held: list[tuple[str, str]] = []
    pending = list(reversed(story_map.epics))
    while pending:
        node = pending.pop()
        if node.semantic_type() in _HEADED_KINDS:
            held.append((node.semantic_type(), node.name))
        pending.extend(reversed(node.parts))
    return held


def _headed_parts(story_map: StoryMap) -> int:
    """How many epics, sub-epics and stories story_map holds: the parts a heading of its file writes."""
    count, pending = 0, list(story_map.epics)
    while pending:
        node = pending.pop()
        count += node.semantic_type() in _HEADED_KINDS
        pending.extend(node.parts)
    return count


class UnopenedStoryMap:
    """Where a story map read any other way than through its tools was opened: nowhere. It names no file, covers no
    session's stories, keeps no increments, is shown as it was read, and refuses every save."""

    file = ""
    refusal = "it was opened from no file"
    keeps_increments = False

    def __init__(self, story_map: StoryMap) -> None:
        self._story_map = story_map
        self._graph: Graph | None = None

    @property
    def graph(self) -> Graph:
        """A graph of no practice, made once, whose change log in memory keeps an edit until its save refuses it."""
        # The graph's module imports the practices' readings, which import this one.
        from harness.graph.graph import Graph

        if self._graph is None:
            self._graph = Graph([])
        return self._graph

    @property
    def in_scope(self) -> set[str]:
        return set()

    def shown(self) -> StoryMap:
        return self._story_map

    def shown_with_hand_edits(self) -> StoryMap:
        """A map opened from no file has no file a hand could change: it is shown as it is."""
        return self._story_map

    def links_followed(self) -> LinksFollowed:
        """No graph reads a map opened from no file, so no link to it is followed: its save is refused."""
        return LinksFollowed(self._story_map, None)

    def save_moved(self, moved: StoryNode, before: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_actor_changed(self, story: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_moved_under(self, moved: StoryNode, parent: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_removed(self, removed: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_sliced(self) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_added(self, added: StoryNode, parent: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_delivered(self, story: StoryNode, increment: Increment) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_undelivered(self, story: StoryNode, increment: Increment) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_example_written(self, example: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_step_said(self, step: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)

    def save_continued(self, continued: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._story_map, "save", self.refusal)
