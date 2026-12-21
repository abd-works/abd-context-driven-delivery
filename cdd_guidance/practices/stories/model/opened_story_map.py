"""The file a story map was opened from in a session, and how an edit is saved through the knowledge graph: every file
holding a node the edit changed is written, through the Render action's write path."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterable, NamedTuple, NoReturn, Sequence

from harness.annotations.name import Name
from harness.graph.file_lines import bytes_on_disk, long_path, searched_text, text_at
from harness.graph.file_node import FILE_NODE_TYPE
from harness.graph.location import Location
from harness.graph.named_lines import writes_a_shape
from harness.graph.drawn_again import DrawnAgain, DrawnBefore
from harness.graph.held_still import HeldStill
from harness.graph.node_lines import NodeLines
from harness.graph.opened_model import EditKind, LinesEdit
from harness.graph.persistent_node import DRAWN_FORMATS, OwnLinesNotWritten
from harness.graph.refused_for_the_person import RefusedForThePerson
from harness.graph.saved_graph import WRITTEN_IN_FACT
from harness.graph.skipped_folders import scanned_files
from harness.guidance.practice_formats import Rendered
from harness.markdown.format import Format
from harness.markdown.relative_links import relative_links_moved

from cdd_guidance.practices.source_code import SCRIPT_SUFFIXES, relative_imports_moved
from cdd_guidance.practices.stories.model.node_changes import FilesWritten, NodeChanges, said
from cdd_guidance.practices.stories.model.links_led import FilesMoved, HeadingsMoved, anchors_by_line, anchors_followed, links_led
from cdd_guidance.practices.stories.model.maps_kept_after_edits import MAPS_KEPT_AFTER_EDITS
from cdd_guidance.practices.stories.model.merged_line_edits import MergedLineEdits
from cdd_guidance.practices.stories.model.moved_in_graph import FileAsItReads
from cdd_guidance.practices.stories.model.code_taken import code_told
from cdd_guidance.practices.stories.model.opened_sections import OpenedSections
from cdd_guidance.practices.stories.model.own_story_test import OwnStoryTest
from cdd_guidance.practices.stories.model.story_test_left import StoryTestLeft
from cdd_guidance.practices.stories.model.said_otherwise import SaidOtherwise
from cdd_guidance.practices.stories.model.scenario_moved_in_graph import ScenarioMovedInGraph
from cdd_guidance.practices.stories.model.scenario_moved_in_code import ScenarioMovedInCode, ScenarioPlaces, story_test_kind
from cdd_guidance.practices.stories.model.outline_runs import OutlineRuns
from cdd_guidance.practices.stories.model.sections_in_graph import SectionsInGraph
from cdd_guidance.practices.stories.model.scenarios_file_astray import ScenariosFileAstray
from cdd_guidance.practices.stories.model.story_files_moved_in_graph import StoryFilesMovedInGraph, StoryLinksMovedInGraph
from cdd_guidance.practices.stories.model.scenarios_file_joined import ScenariosFileJoined, heads_no_story
from cdd_guidance.practices.stories.model.story_folder_moved import StoryFileInTheWay, StoryFolderMoved
from cdd_guidance.practices.stories.model.story_section_moved import StorySectionMoved
from cdd_guidance.practices.stories.model.story_section_moved_in_graph import StorySectionMovedInGraph
from cdd_guidance.practices.stories.model.text_left_in_scenarios_file import TextLeftInScenariosFile
from cdd_guidance.practices.stories.model.story_block_moved_in_graph import StoryBlockMovedInGraph
from cdd_guidance.practices.stories.model.story_notes import DescribedNotes
from cdd_guidance.practices.stories.model.story_map_files import CONTEXT_FOLDER, SHARED_STORY_FILE, STORY_FILE_SUFFIXES, STORY_TESTS_FOLDER, StoryMapFiles, is_screen_spec_file, is_story_map_file, map_files_beside, scenarios_front_matter, story_tests_of

# The fact the notes under a story's heading in a scenarios file are kept in.
_NOTES_FACT = "notes"

if TYPE_CHECKING:
    from harness.agent_tools.tool_call import ToolCall
    from harness.graph.graph import Graph, Node
    from harness.guidance.guidance import FidelityGuidance
    from space.session.session import Session

    from cdd_guidance.practices.stories.model.code_taken import CodeTaken
    from cdd_guidance.practices.stories.model.givens_not_run import GivensNotRun
    from cdd_guidance.practices.stories.model.links_led import Moved
    from cdd_guidance.practices.stories.model.markdown.section_lines import ColumnsNamed
    from cdd_guidance.practices.stories.model.project_story_files import ProjectStoryFiles
    from cdd_guidance.practices.stories.model.markdown.outline_node_lines import OutlineNodeLines
    from cdd_guidance.practices.stories.model.markdown.scenario_node_lines import ScenarioNodeLines
    from cdd_guidance.practices.stories.model.markdown.scenario_moved import ScenarioMoved
    from cdd_guidance.practices.stories.model.markdown.thin_slice import DeliveredLines
    from cdd_guidance.practices.stories.model.story_map import Increment, StoryMap, StoryNode
    from cdd_guidance.practices.stories.model.story_names_in_code import StoryNamesInCode
    from cdd_guidance.practices.stories.model.story_test_blocks import StoryTestBlock


# A heading of an epic, a sub-epic or a story, as a story map writes it (``# (E) ...``, ``### (S) ...``) and a scenarios
# file does (``# Sub-epic: ...``, ``## Story: ...``).
_EPIC_OR_STORY_HEADING = re.compile(r"^#{1,6}\s+(?:\((?:E|S)\)|(?:sub-)?epic:|story:)", re.IGNORECASE | re.MULTILINE)
# The kinds of node (``semantic_type``) such a heading writes.
_HEADED_KINDS = ("Epic", "Story")


class StoryMapEditRefused(Exception):
    """An edit the story map will not save: the node cannot take it, or writing the map would change its file beyond
    the edit."""

    def __init__(self, node: StoryNode, operation: str, reason: str) -> None:
        super().__init__(f"{operation} on {node.said_name} refused: {reason}")
        self.node = node
        self.operation = operation
        self.reason = reason


class NodeNameRefused(StoryMapEditRefused, RefusedForThePerson):
    """A new epic or increment refused for its name, one its holder already has or none, said in the plain words the
    person reads beside the + that asked for it, with no tool named, such as "the story map already holds an epic
    called Sell Books" or "an increment needs a name" (*RefusedForThePerson*), where every other StoryMapEditRefused
    names the tool refused and goes to the failure pane."""

    def __init__(self, node: StoryNode, operation: str, reason: str) -> None:
        Exception.__init__(self, reason)
        self.node = node
        self.operation = operation
        self.reason = reason
        self.for_the_person = reason


class OpenedStoryMap(OpenedSections):
    """*OpenedStoryMap* is where one story map was opened in a session (*OpenedModel*), whose knowledge graph builds the
    map the Story UI and an agent edit (``shown``). An edit is saved on the own lines of the nodes it changes, as an
    outline story map (*OutlineNodeLines*) or a scenarios document (*ScenarioNodeLines*) writes them, and the graph
    takes the change on its nodes as the Stories practice records them (*StoryMovedInGraph*). It also writes the thin
    slice beside the file, and tells the practices linking a scenario's steps that they changed (``saved_and_told``). The
    drawings and story tests beside the file are written by the node's other formats (*StoryNode*
    ``incorporate``). A story test in code, which is merged onto its story map, is opened to be read. ``refusal``
    says why an edit is refused."""

    moved_in_graph = SectionsInGraph

    def __init__(self, path: Path, session: Session) -> None:
        # The story map's module imports this one, so the class whose practice reads the file is imported when opened.
        from cdd_guidance.practices.stories.model.story_map import StoryMap

        super().__init__(path, session, session.graph.practices.of(StoryMap.practice_class))
        # Where the knowledge graph last read the file: a save that moves the file, as a rename of its sub-epic does,
        # finds the lines of its nodes where the graph read them.
        self._read_from = self._path
        # The last change of the session graph's change log when the map was last shown: an edit on it made after
        # another edit is made on the map shown again.
        self.shown_at = 0
        # How many changes the session's graph had counted when the map was last shown (``build.revision``): with
        # shown_at, what says the graph holds what it held then (``keep_held_still``).
        self._shown_revision = -1
        # The map last shown from the graph, which stands for the graph as held while no edit is made since.
        self._shown: StoryMap | None = None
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
        # Whether the map last shown, once an edit saved it or a read showed it, is kept for the next call
        # (*MapsKeptAfterEdits*).
        self._kept_for_next = False
        # What a move of a story's scenarios left in the scenarios file they left, and why, as its answer says it
        # (``scenarios_moved_to``); empty when it left nothing.
        self.text_left = ""
        # Each scenario a write of a story's missing scenarios left out, as its answer says it (``missing_scenarios_told``).
        self.scenarios_left = ""
        # The code people wrote in a given of a background its removal took out of its story tests, as its answer says it
        # (``code_taken_told``).
        self._code_taken: CodeTaken | None = None
        # The code people wrote in the steps whose words an example's cell changed, which no tool changes, as the cell's
        # edit says it (``code_left_told``).
        self.code_left = ""
        # The Backgrounds of the story tests a Background's edit is written in that nothing runs, as its answer says it
        # (``givens_not_run_told``).
        self._givens_not_run: GivensNotRun | None = None
        # The bullets of the thin slice an edit took out, as its answer says it (``_slice_written``).
        self.text_taken = ""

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

    def _refused_off_own_lines(self, why: str = "") -> NoReturn:
        """Refuse an edit no file's own lines write yet, leaving every file as it was: an edit is written on the lines
        of the nodes it changes and nowhere else, so one they cannot take is refused by name rather than written by
        rendering the whole file. Says why when it is known."""
        raise StoryMapEditRefused(self._model, "save", f"{self.file} cannot write this edit on its own lines yet" + (f": {why}" if why else ""))

    @property
    def _story_tests_folder(self) -> Path | None:
        """The folder this map's story files sit in, named for the map's epics, a scenarios file's own among them; none
        when there is none."""
        return story_tests_of(self._path)

    def saved_and_told(self, save: Callable[[], StoryMap], edited: Sequence[StoryNode]) -> StoryMap:
        """Save the edit (save), then tell every practice the knowledge graph holds that the steps of each scenario of
        edited changed (``PracticeReading.linked_edited``), as a Then added under a When changes the pair a UX
        interaction carries out; answer what save answered. Each scenario is named by the path it was read at, which an
        edit of its steps leaves as it is."""
        paths = list(dict.fromkeys(part.read_path for part in edited if part.read_path))
        saved = save()
        for practice in self._session.graph.practices.held.values() if paths else ():
            practice.reading.linked_edited(paths)
        return saved

    def save_renamed(self, part: StoryNode) -> StoryMap:
        """Save the rename of part, made on the map last shown, by rendering it through the markdown adapter on its
        own lines in each markdown file the knowledge graph read a node of its path from, and at each heading a
        scenarios file writes it under (``StoriesReading.headings_of``) (*StoryNode* ``rendered_on``), every other line
        left as it was, and each bullet of the thin slice naming it when an increment
        delivers or retires it, and having the graph call those nodes by it (*MovedInGraph* ``renamed``). Answer the map as it then
        holds it. The folder of an epic or a story goes to the one its new path names
        (``story_folder_moved``). A scenario no scenarios file writes is renamed in the story test
        it is named by (``_save_renamed_in_code``). Refused when the graph holds no node of its path."""
        nodes = self._nodes_on_own_lines(part)
        if not nodes and part.semantic_type() == "Scenario" and self._code_format.is_code:
            return self._save_renamed_in_code(part)
        if not nodes:
            self._refused_off_own_lines()
        old = nodes[0].name
        slice_file = self._slice_naming(nodes)
        renamed = {"name": part.name}
        headings = [(place, lambda node=node, place=place: part.rendered_on(node, place, "rename", renamed)) for node in nodes for place in self._practice.reading.headings_of(node) if self._holds_own_lines(place.file)]
        old_path = part.read_path
        edit = LinesEdit(part, nodes, lambda lines, node: part.rendered_on(node, None, "rename", renamed), lambda in_graph: in_graph.renamed({part.read_path: part.name}), self._slice_renamed(slice_file, old, part.name) if slice_file else None, headings, EditKind.RENAME)
        anchors = self._anchors_of(self._paths_written(edit))
        shown = self._save_on_own_lines(edit)
        is_led = self._links_to_headings_led(anchors)
        moved = part.moves_its_folder and self.story_folder_moved(old_path, self.path_now(part))
        return self._shown_as_held() if moved or is_led else shown

    @property
    def _code_format(self) -> Format:
        """The format of this file's extension, which tells a story test's language where the practice's formats read
        no model from the file (``own_format``)."""
        return Format.from_extension(self._path.suffix)

    def _save_renamed_in_code(self, scenario: StoryNode) -> StoryMap:
        """Save the rename of scenario, one its scenarios file does not write, on its block in each story test of this
        file's format that writes it, and in each list beside them that names it (*StoryNamesInCode* ``replayed_as``),
        which keeps the old name when the block does not take the new one. Every other code format writes it as any
        rename. Refused when the graph holds it in no story test of this format, and, naming the file to edit instead,
        when a scenarios file writes it too."""
        documented = [node for node in self._graph_nodes(scenario) if self._holds_own_lines(node.source_file)]
        places = self.code_places_of(scenario.read_path, self._code_format.name)
        if documented or not places:
            self._refused_off_own_lines(f"{documented[0].name} is written in {documented[0].source_file}; rename it there, and its story tests follow" if documented else "")
        new, named_in = scenario.name, self.story_names_in(self._code_format.name)
        old_path = places[0][0].path
        new_path = f"{old_path.rpartition('/')[0]}/{Name(new).title_slug}"
        blocks = [(place, lambda node=node, place=place: scenario.rendered_on(node, place, "rename", {"name": new})) for node, place in places]
        files = dict.fromkeys(place.file for _, place in places)
        for file in files:
            named_in.replayed_as(file, old_path, new_path)
        try:
            return self._save_on_own_lines(LinesEdit(scenario, [], lambda lines, node: True, lambda in_graph: in_graph.renamed({scenario.read_path: new}), None, blocks, EditKind.RENAME))
        except BaseException:
            for file in files:
                named_in.replayed_as(file, new_path, old_path)
            raise

    def save_heading_changed(self, story: StoryNode, operation: str, arguments: dict[str, str]) -> StoryMap:
        """Save a change of story's heading made on the map last shown, the actor it points from (``change_actor``) or
        its kind (``change_kind``), by rendering its heading on the story map with operation's edit (*StoryNode*
        ``rendered_on``), every other line left as it was, and giving the knowledge graph's node of the story what its
        heading now says (*MovedInGraph* ``heading_given``), where reading the whole map again took 23 s on this
        repository's (card 2f5349326f11); answer the map as it then holds it. Refused (``_refused_off_own_lines``) when the story is not written on its own lines
        of an outline story map."""
        root = Path(self._practice.reading.in_graph.source_root)
        nodes = [node for node in self._nodes_on_own_lines(story) if is_story_map_file(root / node.source.file)]
        if not nodes:
            self._refused_off_own_lines()
        return self._save_on_own_lines(LinesEdit(story, nodes, lambda lines, node: story.rendered_on(node, None, operation, arguments), lambda in_graph: in_graph.heading_given(story.read_path, story.actors, story.kind), kind=EditKind.HEADING))

    def _slice_renamed(self, path: Path, old: str, new: str) -> tuple[Path, Callable[[], bool]] | None:
        """The thin slice at path, and the write of it with each bullet naming the story called old naming new
        (*DeliveredLines* ``renamed``), answering whether it held such a bullet."""
        return self._slice_written(lambda lines: lines.renamed(old, new), path=path)

    def _slice_naming(self, nodes: list[Node]) -> Path | None:
        """The thin slice an increment that delivers or retires the story held at nodes was read from, whichever file
        the story was opened from, its story map or a scenarios file; none when none does."""
        in_graph = self._practice.reading.in_graph
        named = {id(node) for node in nodes}
        increments = (node for node in in_graph.nodes("Increment") if any(id(edge.child) in named for kind in ("stories", "retires") for edge in in_graph.edge_index.from_parent(kind, node)))
        return next(((Path(in_graph.source_root) / node.source.file).resolve() for node in increments if node.source is not None), None)

    def save_described(self, part: StoryNode) -> StoryMap:
        """Save the description edit of part, made on the map last shown, by rendering it through the markdown adapter
        on its own lines in this file (*StoryNode* ``rendered_on``), every other line left as it was, and giving the
        graph's node read from this file the description (*MovedInGraph* ``given_descriptions``); answer the map as it
        then holds it. An epic or story edited through a scenarios file is written there, under the heading the file
        names it by, as its notes (``_save_notes``). A description holding a heading the file would read as more than
        the description is refused (``_refuse_headings_held``), as is one the graph holds no node of read from this
        file."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Increment, Scenario

        if isinstance(part, Increment):
            return self._save_increment_described(part)
        if not is_story_map_file(self._path) and not isinstance(part, Scenario):
            return self._save_notes(part)
        nodes = self._nodes_read_here(part)
        if not nodes:
            self._refused_off_own_lines(f"the knowledge graph holds no node at {part.read_path} read from {self.file}")
        self._refuse_headings_held(part, [(node, None) for node in nodes])
        described = {"description": part.description_text}
        return self._save_on_own_lines(LinesEdit(part, nodes, lambda lines, node: part.rendered_on(node, None, "edit_description", described), lambda in_graph: in_graph.given_descriptions({part.read_path: part.description_text})))

    def _save_notes(self, part: StoryNode) -> StoryMap:
        """Save the description of part, an epic or story edited through this scenarios file, as the notes under the
        heading this file names it by, its Domain terms and Evidence among them: the heading of its node read from this
        file, and each heading this file writes a node read from the story map under (``StoriesReading.headings_of``),
        rendered through the markdown adapter (*StoryNode* ``rendered_on``), and the graph's nodes at its path given the
        notes (*MovedInGraph* ``given_notes``). Refused, naming the story map that holds it, when this file names it under
        no heading."""
        nodes = self._nodes_read_here(part)
        places = [(node, place) for node in self._graph_nodes(part) for place in self._practice.reading.headings_of(node) if place.file == self._file_in_graph]
        if not nodes and not places:
            holding = self._map_holding(part)
            raise StoryMapEditRefused(part, "edit_description", f"{self.file} names {part.name} under no heading of its own" + (f"; edit its description through {holding.file}, which holds it" if holding is not None else ""))
        self._refuse_headings_held(part, [*((node, None) for node in nodes), *places])
        described, text = {"description": part.description_text}, self._notes_described(part, [*nodes, *(node for node, _place in places)])
        headings = [(place, lambda node=node, place=place: part.rendered_on(node, place, "edit_description", described)) for node, place in places]
        return self._save_on_own_lines(LinesEdit(part, nodes, lambda lines, node: part.rendered_on(node, None, "edit_description", described), lambda in_graph: in_graph.given_notes(part.read_path, text), None, headings))

    def _notes_described(self, part: StoryNode, nodes: list[Node]) -> str:
        """The notes the first of nodes holding notes holds, with part's description written in (*DescribedNotes*), as
        the edit writes them under the heading in this file: the graph's node keeps the sections the description did
        not name, such as its Domain terms."""
        held = next((node.get_fact(_NOTES_FACT) for node in nodes if node.has_fact(_NOTES_FACT)), "")
        return DescribedNotes(held or "").described(part.description_text)

    def _refuse_headings_held(self, part: StoryNode, spans: list[tuple[Node, Location | None]]) -> None:
        """Refuse part's description (*StoryMapEditRefused*) when it holds a heading the file of one of spans, each a
        node of part and the place a file heads it at (none for the lines it is read from), would read as more than
        the description (``heading_held_in``), such as an epic or story of an outline story map, or a scenario or a
        heading as high as the story's own in a scenarios file, naming the heading: written, the next read would end
        the description there and take the heading as a part of its own."""
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.outline_node_lines import heading_lines

        texts = self._session.graph.file_texts
        for node, place in spans:
            held = heading_lines(node, texts, place).heading_held_in(part.description_text)
            if held is not None:
                raise StoryMapEditRefused(part, "edit_description", f"its description holds the heading '{held}', which {(place or node.source).file} would read as more than its description; write it as text, or as a heading below the node's own")

    def part_elsewhere(self, path: str) -> StoryNode | None:
        """The story or scenario at path on the map of another file the knowledge graph reads it from; none when it
        reads none there."""
        root = Path(self._practice.reading.in_graph.source_root)
        markdown = Format("markdown").extension
        held = [node.source.file for node in self._practice.reading.in_graph.nodes_at_path(path) if node.source is not None and node.source.file.endswith(markdown) and node.source.file != self._file_in_graph]
        return OpenedStoryMap(root / held[0], self._session).shown().part_with(path) if held else None

    def files_holding(self, read_path: str, kind: type[StoryNode]) -> list[str]:
        """Each file but this one, named from the project, that the knowledge graph read a node of kind at read_path
        from: the file a tool names that node by."""
        return sorted({node.source.file for node in self._practice.reading.in_graph.nodes_at_path(read_path)
                       if node.source is not None and kind.loads_type(node.type) and node.source.file != self._file_in_graph})

    def scenarios_files_astray(self, read_path: str) -> list[ScenariosFileAstray]:
        """Each scenarios file that holds the scenarios of the story a map holds at read_path or above it in a folder
        that story's path does not lead to: the knowledge graph read from it a story no map holds, of the story's name,
        under the epic the file's folders name (issue 296), as it reads the files a move on the map left behind; empty
        when read_path lies under no story a map holds, whichever file the tool named."""
        story_path = self._story_on_a_map_at_or_above(read_path)
        if story_path is None:
            return []
        files = {node.source.file for node in self._stories_off_the_map_named(story_path.rpartition("/")[2])}
        return [ScenariosFileAstray.of(file, story_path) for file in sorted(files)]

    def _stories_off_the_map_named(self, slug: str) -> list[Node]:
        """The story nodes the knowledge graph read from a file that no story map holds, whose path ends in slug."""
        from cdd_guidance.practices.stories.model.story_map import NOT_ON_STORY_MAP

        return [node for node in self._practice.reading.in_graph.nodes("Story")
                if node.source is not None and node.get_fact(NOT_ON_STORY_MAP) and node.path.rpartition("/")[2] == slug]

    def _story_on_a_map_at_or_above(self, read_path: str) -> str | None:
        """The path of the story a map holds at read_path or at a path read_path lies under; none when there is none."""
        levels = read_path.split("/")
        paths = ("/".join(levels[:end]) for end in range(len(levels), 0, -1))
        return next((path for path in paths if self._stories_at(path, on_a_map=True)), None)

    def _stories_at(self, path: str, on_a_map: bool) -> list[Node]:
        """The story nodes the knowledge graph read from a file at path, those a story map holds or those none does."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import NOT_ON_STORY_MAP, Story

        return [node for node in self._practice.reading.in_graph.nodes_at_path(path)
                if node.source is not None and Story.loads_type(node.type) and bool(node.get_fact(NOT_ON_STORY_MAP)) != on_a_map]

    def _map_holding(self, part: StoryNode) -> OpenedStoryMap | None:
        """The story map the knowledge graph read part from, opened in the session; none when it read part from no
        story map."""
        root = Path(self._practice.reading.in_graph.source_root)
        held = [root / node.source.file for node in self._graph_nodes(part) if node.source is not None]
        return next((OpenedStoryMap(path, self._session) for path in held if is_story_map_file(path) and path.resolve() != self._path), None)

    def _lines_of(self, node: Node) -> NodeLines:
        """The lines node is written on, as its file's format writes them: an outline story map's
        (*OutlineNodeLines*), else a scenarios document's (*ScenarioNodeLines*)."""
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.outline_node_lines import OutlineNodeLines
        from cdd_guidance.practices.stories.model.markdown.scenario_node_lines import ScenarioNodeLines

        path = Path(self._practice.reading.in_graph.source_root) / node.source.file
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
            raise StoryMapEditRefused(self._model, "save", self.refusal)
        if any(moved is increment for increment in self._model.increments):
            return self._save_increment_moved(moved, before)
        nodes, others = self._nodes_read_here(moved), self._nodes_read_here(before)
        if nodes and others and self._is_scenario_here(moved):
            return self._save_on_own_lines(LinesEdit(moved, nodes, lambda lines, node: lines.move_before(self._lines_of(others[0])) is None, lambda in_graph: in_graph.made(moved.read_path, before.read_path)))
        if nodes and others and self._is_step_here(moved):
            return self._save_step_moved(moved, StepMove(nodes[0], before, others[0]))
        if not nodes or not others or not is_story_map_file(self._path):
            self._refused_off_own_lines()
        old_path, new_path = moved.read_path, self._path_under(before.read_path.rpartition("/")[0], moved)
        kind = EditKind.MOVE if new_path == old_path else None
        self._sections_left_held_at_lines(moved, old_path, new_path)
        self._own_files_read(old_path, new_path)
        shown = self._save_on_own_lines(LinesEdit(moved, nodes, lambda lines, node: lines.moved_before(others[0]), lambda in_graph: in_graph.made(moved.read_path, before.read_path), kind=kind))
        folder_moved = self.story_folder_moved(old_path, new_path)
        return self._shown_as_held() if self.story_sections_moved(moved, old_path, new_path) or folder_moved else shown

    def save_scenario_moved(self, scenario: StoryNode, story: StoryNode, before: StoryNode | None) -> StoryMap:
        """Save the move of scenario, of this file, to story, a story of this map or of another opened file, just before
        before, one of its scenarios, or last when none: its section taken out of this file and put where story's
        scenarios are written (*ScenarioMoved*), in a scenarios file of story's own when none writes story yet, each
        link it holds reaching what it reached, and the knowledge graph taking the move in place
        (*ScenarioMovedInGraph*); answer this map as it then holds it, ``text_left`` naming what the story it left
        writes for all of its scenarios, which the scenario no longer starts from. Refused (``_refused_off_own_lines``)
        when the graph holds no node of scenario read from this file."""
        # The scenarios file's module imports the story map's, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.scenario_moved import ScenarioMoved

        nodes = self._scenario_nodes_here(scenario)
        in_graph, texts = self._practice.reading.in_graph, self._session.graph.file_texts
        left, root = nodes[0].source.file, Path(in_graph.source_root)
        new_path = f"{story.read_path}/{scenario.read_path.rpartition('/')[2]}"
        place = self._place_for_scenario(story, before)
        own = root / place.file if place is not None else self._session.paths.path_named(self.story_file_of(story.name, story.parent))
        if place is None and long_path(own).exists():
            raise StoryMapEditRefused(self._model, "move_under", f"{own} is already there and heads no story {story.name}: the scenario {scenario.name} has nowhere to go")
        for file in {root / left, *([own] if place is not None else [])}:
            if texts.changed_since_kept(file):
                raise StoryMapEditRefused(self._model, "save", f"{file} changed by hand since the graph read it, so {scenario.name} stays where it is: send the edit again once graph.synch has read it")
        self.text_left = self._left_with_its_story(scenario) if scenario.parent.read_path != story.read_path else ""
        into = self._named_in_graph(own.resolve())
        moved = ScenarioMoved("".join(texts.of(root / left)), nodes[0].source.start_line)
        made = ScenarioMovedInGraph(in_graph, self._practice, nodes[0], new_path, (left, into))
        files = {root / left: moved.left}
        put_in = moved.left if into == left else "" if place is None else "".join(texts.of(own))
        line = place.line if place is not None else 0
        line = moved.line_left_of(line) if into == left else line
        named = lambda text: self._links_of_moved(text, (left, into), (scenario.read_path, new_path))  # noqa: E731 - the links of one section
        if place is None:
            files[own] = self._first_scenarios_file_of(story, scenario, moved, named)
        else:
            files[own] = moved.put_before(put_in, line, named) if before is not None else moved.put_last_in(put_in, line, named)
        # Taken out, then put in, each a write of its own: a file that has both in one would pair the lines of one of two
        # scenarios alike with the other's, and each node of the file moves with its own lines.
        self._file_rewritten(root / left, moved.left)
        for file, text in files.items():
            long_path(file.parent).mkdir(parents=True, exist_ok=True)
            self._file_rewritten(file, text)
        read_own = None if place is not None else lambda: self._session.session_graph.read_again([own])
        self._session.session_graph.changed_in_place(list(files), lambda: made.made(read_own))
        # What is left is said by the answer of this move alone, so the map is not kept for the next call.
        return self._made_from_graph() if self.text_left else self._shown_as_held()

    def _place_for_scenario(self, story: StoryNode, before: StoryNode | None) -> Location | None:
        """Where a scenarios file heads before, or story when there is none, the file that writes its last scenario
        first; none when no scenarios file heads story."""
        in_graph, markdown = self._practice.reading.in_graph, Format("markdown").extension
        if before is not None:
            node = next(node for node in in_graph.nodes_at_path(before.read_path) if node.source is not None and node.source.file.endswith(markdown))
            return Location(node.source.file, node.source.start_line, node.source.start_line)
        stories = [node for node in in_graph.nodes_at_path(story.read_path) if node.type == "Story"]
        # A scenarios file of its sub-epic that writes no heading of the story is told as heading it on the sub-epic's line.
        headed = [(file, line) for node in stories for file, line in node.get_fact("headed_in") or [] if file.endswith(markdown) and line and self._heads_a_story(file, line)]
        holding = [edge.child.source.file for node in stories for edge in in_graph.edge_index.from_parent("scenarios", node) if edge.child.source is not None]
        headed.sort(key=lambda each: -(len(holding) - holding[::-1].index(each[0])) if each[0] in holding else 0)
        return Location(headed[0][0], headed[0][1], headed[0][1]) if headed else None

    def _heads_a_story(self, file: str, line: int) -> bool:
        # The scenarios file's module imports the story map's, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.scenario_file import heading_of

        lines = self._session.graph.file_texts.of(self._root_of_files / file)
        return line <= len(lines) and heading_of(lines[line - 1].rstrip("\r\n"))[0] == "story"

    def _links_of_moved(self, text: str, files: tuple[str, str], paths: tuple[str, str]) -> str:
        """text, a scenario's section moved from the first of files into the second, each relative link in it reaching
        what it reached, and each link to a part of the scenario naming the path it has now, the second of paths."""
        folders = [file.rpartition("/")[0] for file in files]
        text, _rewritten = relative_links_moved(text, *folders, folders[0], folders[0])
        return re.sub(rf"\(#{re.escape(paths[0])}(?=[/)])", lambda _: f"(#{paths[1]}", text)

    def _first_scenarios_file_of(self, story: StoryNode, scenario: StoryNode, moved: ScenarioMoved, named: Callable[[str], str]) -> str:
        """The text of story's own scenarios file with scenario, as its section is written, its only scenario."""
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStory
        from cdd_guidance.practices.stories.model.markdown.scenario_file import heading_of

        written = MarkdownStory.copy_of(story)
        written.scenarios = [type(written).scenario_class(scenario.name, 1)]
        text = written.scenarios_text()
        line = next(at for at, line in enumerate(text.splitlines(), start=1) if heading_of(line)[0] == "scenario")
        return moved.put_over(text, line, named)

    def _left_with_its_story(self, scenario: StoryNode) -> str:
        """What the story scenario leaves writes for every one of its scenarios, and scenario starts from or runs
        through: its Background and, for an outline with no examples of its own, its Examples table."""
        story, own = scenario.parent, scenario.own_backgrounds()
        # A map shown from the graph holds the shared Background on the story; a map read from a file, on each scenario.
        shared = [background for background in (*story.backgrounds, *scenario.backgrounds) if not any(background is each for each in own)]
        givens = list(dict.fromkeys(line.text for background in shared for step in background.steps for line in (step, *step.ands)))
        left = [f"the Background of {story.name}, which says {' and '.join(map(repr, givens))}"] if givens else []
        if scenario.is_outline and not any(example.scope is scenario for example in scenario.examples.values()):
            left.append(f"the Examples table of {story.name}, which the steps of {scenario.name} name columns of")
        return f"{scenario.name} no longer has {' nor '.join(left)}: write there what it still needs" if left else ""

    def _is_step_left_here(self, part: StoryNode) -> bool:
        """Whether part is a step a scenario of this file opened a line with until it left its scenario's steps."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario, Step

        return isinstance(part, Step) and isinstance(part.parent, Scenario) and part not in part.parent.steps and not part.continuation and self._is_scenario_here(part.parent)

    def _is_continuation_left_here(self, part: StoryNode) -> bool:
        """Whether part is a step chained onto a step of a scenario of this file until it left that step's Ands."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario, Step

        step = getattr(part, "parent", None)
        return isinstance(part, Step) and isinstance(step, Step) and part not in step.ands and isinstance(step.parent, Scenario) and self._is_scenario_here(step.parent)

    def _is_step_here(self, part: StoryNode) -> bool:
        """Whether part is a step a scenario of this file opens a line with, not one chained onto another."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario, Step

        return isinstance(part, Step) and isinstance(part.parent, Scenario) and part in part.parent.steps and self._is_scenario_here(part.parent)

    def _save_step_moved(self, moved: StoryNode, to: StepMove) -> StoryMap:
        """Move the line moved, held at to's node, opens with, and the lines of the steps chained onto it, to just before
        the line of to's step, held at to's other node, in its scenario (``_step_lines``), and have the knowledge graph
        read the scenario's steps again in their new order (*MovedInGraph* ``steps_read_in_order``), each keeping the
        places its story tests write it at. Either step held at no line of the file refuses the move
        (*OwnLinesNotWritten*), every line as it was, by the name of moved's own edit."""
        node, before, other = to.node, to.before, to.other
        target = Location(other.source.file, other.source.start_line, other.source.end_line)
        edit = moved.move_before.__name__
        write = lambda: self._step_lines(moved, node, edit).move_before(before.plain_lines_edited(other, target, edit))  # noqa: E731 - the write of one edit
        return self._save_steps_again(moved, node, write)

    def _save_step_removed(self, removed: StoryNode, node: Node) -> StoryMap:
        """Take out the line removed opens with, and the lines of the steps chained onto it (``_step_lines``), as its
        scenario's lines take a step out (*ScenarioNodeLines* ``step_taken_out``), and have the knowledge graph read the
        scenario's steps again (*MovedInGraph* ``steps_read_in_order``)."""
        scenario = self._practice.reading.in_graph.edge_index.direct_parent(node)
        return self._save_steps_again(removed, node, lambda: self._step_taken_out(removed, node, scenario))

    def _step_taken_out(self, removed: StoryNode, node: Node, scenario: Node | None) -> None:
        """Take out the lines of the step removed, held at node, of scenario, as the scenario's lines take a step out;
        only its lines when it has no scenario read from a file."""
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.scenario_node_lines import ScenarioNodeLines

        lines = self._step_lines(removed, node, removed.remove.__name__)
        if scenario is None or scenario.source is None:
            lines.take_out()
            return
        ScenarioNodeLines(scenario, self._session.graph.file_texts).step_taken_out(lines)

    def _save_continuation_removed(self, removed: StoryNode, node: Node) -> StoryMap:
        """Take out the lines of removed, a step chained onto another (``_step_lines``), and have the knowledge graph read
        its scenario's steps again (*MovedInGraph* ``steps_read_in_order``), the Ands after it each keeping the places
        its story tests write it at, and removed's places dropped with it. Its lines are taken out as its scenario's
        lines take a step out (*ScenarioNodeLines* ``step_taken_out``)."""
        scenario = removed.parent.parent
        order = [each.read_path for each in scenario.steps]
        edges = self._practice.reading.in_graph.edge_index
        step = edges.direct_parent(node)
        write = lambda lines, held: self._step_taken_out(removed, node, edges.direct_parent(step) if step is not None else None) is None  # noqa: E731 - the write of one edit
        return self._save_on_own_lines(LinesEdit(removed, [node], write, lambda in_graph: in_graph.steps_read_in_order(scenario.read_path, order, self._practice, left=removed.read_path)))

    def _save_steps_again(self, step: StoryNode, node: Node, write: Callable[[], None]) -> StoryMap:
        """Write step's lines as write writes them, then have the graph read its scenario's steps again in the order its
        scenario now holds them, each by the path it was held at."""
        scenario = step.parent
        order = [each.read_path for each in scenario.steps]
        return self._save_on_own_lines(LinesEdit(step, [node], lambda lines, held: write() is None, lambda in_graph: in_graph.steps_read_in_order(scenario.read_path, order, self._practice)))

    def _step_lines(self, step: StoryNode, node: Node, edit: str) -> NodeLines:
        """The line step, held at node, opens with and the lines of the steps chained onto it, in its scenarios file,
        taken for edit (*PersistentNode* ``plain_lines_edited``): a step held at no line of the file refuses it."""
        held = [edge.child for edge in self._practice.reading.in_graph.edge_index.from_parent("ands", node)]
        last = max([node.source.start_line, *(each.source.end_line for each in held if each.source is not None)])
        return step.plain_lines_edited(node, Location(node.source.file, node.source.start_line, last), edit)

    def save_moved_under(self, moved: StoryNode, parent: StoryNode) -> StoryMap:
        """Save the move of moved, an epic or a story, to be the last of its kind under parent, made on the map last shown, by moving the lines moved
        and every node under it are written on in this file to the end of parent's (*OutlineNodeLines* ``moved_under``),
        each heading one level below parent's, every other line left as it was, and having the knowledge graph make the
        move on its nodes (*MovedInGraph* ``moved_under``), calling moved by the id a node recorded where it now is
        takes; answer the map as it then holds it. A story's section leaves a scenarios file it shared, as in
        ``save_moved``. Refused (``_refused_off_own_lines``) when this file is not a markdown
        outline or its graph holds no node of either read from it."""
        if self.refusal:
            raise StoryMapEditRefused(self._model, "save", self.refusal)
        nodes, parents = self._nodes_read_here(moved), self._nodes_read_here(parent)
        if not nodes or not parents or not is_story_map_file(self._path):
            self._refused_off_own_lines()
        old_path, new_path = moved.read_path, self._path_under(parent.read_path, moved)
        self._sections_left_held_at_lines(moved, old_path, new_path)
        self._own_files_read(old_path, new_path)
        shown = self._save_on_own_lines(LinesEdit(moved, nodes, lambda lines, node: lines.moved_under(parents[0]), lambda in_graph: in_graph.moved_under(nodes[0], parents[0], getattr(moved, "recorded_id", nodes[0].node_id))))
        folder_moved = self.story_folder_moved(old_path, new_path)
        return self._shown_as_held() if self.story_sections_moved(moved, old_path, new_path) or folder_moved else shown

    def own_folder_files_unread(self, part: StoryNode) -> list[Path]:
        """Each file of part's own folder under story_tests the graph has not read yet that holds part's own place
        (``_holds_place_of``), which a rename of part that moves the folder needs read first, so the rename writes its
        new name there: a graph opened by names holds no file under an epic until a story of it is opened. The rename
        names them before it is made (``StoryNode.files_read_before``), so the graph reads them with the files that
        link part, which LinksReaching finds by the paths a link to part writes, in one read. Every other file of the
        folder moves with it unread, since the folder alone gives it its path: reading all 131 files of an epic's folder
        held its first rename over 10 s on this repository's map (card c03d9fe96bb4)."""
        own, reads = self._own_folder(part), self._session.graph.reads
        return [file for file in _files_under(own) if not reads.has_read(file) and _holds_place_of(part, file)] if own is not None else []

    def _own_folder(self, part: StoryNode) -> Path | None:
        """The folder under story_tests part's path names, when it is there."""
        story_tests = self._story_tests_folder
        own = story_tests / part.read_path if story_tests is not None else None
        return own if own is not None and long_path(own).is_dir() else None

    def folder_made_ready_to_move(self, part: StoryNode, called: str) -> None:
        """Have the graph read each file of part's own folder that holds its place and it has not read yet
        (``own_folder_files_unread``), none once the rename's read of the files linking part read them, so the rename
        writes the new name at every heading there that is part's, and moves each node read from them. Refuse the rename of part, an epic, sub-epic or story, to a name whose folder is called called, before
        anything is written (*StoryMapEditRefused*): when a folder of that name is there already beside its own, since
        the files of the two would mix; and while a file of its own folder was changed outside this session since the
        graph read it, or waits to be written, since the edit and that change are joined in the file only once the edit
        is over, when it would be in another folder."""
        graph, own = self._session.graph, self._own_folder(part)
        if own is None:
            return
        there = own.with_name(called)
        if long_path(there).exists():
            raise StoryMapEditRefused(self._model, "rename", f"the folder {self._named_in_graph(there)} is there already, and the files of {part.name} would go into it: give {part.name} another name, or move that folder away first")
        files = _files_under(own)
        changed = [self._named_in_graph(file) for file in files if graph.files_waiting.is_waiting(file) or graph.manifest is not None and graph.manifest.file_key.changed_since_read(file)]
        if changed:
            raise StoryMapEditRefused(self._model, "rename", f"{', '.join(changed)} changed outside this session, and the rename moves the folder of {part.name}: call graph.refresh with them, and graph.synch when one waits to be written, then rename {part.name} again")
        graph.reads.open_files(self.own_folder_files_unread(part))

    def _own_files_read(self, old_path: str, new_path: str) -> None:
        """Have the graph read each file it has not read yet of the folder old_path names, before a move of its epic or
        story to new_path is written, so the graph takes each of them to the new folder with it."""
        story_tests, reads = self._story_tests_folder, self._session.graph.reads
        if story_tests is not None and old_path != new_path:
            reads.open_files([file for file in _files_under(story_tests / old_path) if not reads.has_read(file)])

    def story_folder_moved(self, old_path: str, new_path: str) -> bool:
        """Move every file in the folder old_path names under the story_tests beside this map to the same place under the
        folder new_path names, as a rename or a move of an epic or story moved the node (*StoryFolderMoved*): its
        scenarios files, its story tests in every language, and every other file there, such as the screenshots a walk
        of a story keeps beside its story tests. All go in one step, whatever formats are active, and the knowledge
        graph takes the move in place, each node read from a moved file read from its new place and no file read again
        (*StoryFilesMovedInGraph*): a file read while another was still in the old folder gave the epic a second time,
        under its old name. Whether any file moved; a path the edit did not change, or an empty folder, as once the
        move was made, moves nothing. Refused (*StoryMapEditRefused*) when a file is already at its new place with
        other text."""
        return self._folder_moved(old_path, new_path) is not None

    def _folder_moved(self, old_path: str, new_path: str, placed_anew: bool = False) -> StoryFilesMovedInGraph | None:
        """Move the files of the folder old_path names to the one new_path names and have the graph take it
        (``story_folder_moved``), but for the files whose stories are placed_anew (*StoryFilesMovedInGraph*); the move
        as the graph took it, none when no file moved."""
        story_tests = self._story_tests_folder
        if story_tests is None:
            return None
        folder_moved = StoryFolderMoved(story_tests, old_path, new_path, self._session.graph.file_texts)
        try:
            moved = folder_moved.moved()
        except StoryFileInTheWay as in_the_way:
            raise self._in_the_way_refusal(self._model, "save", in_the_way) from in_the_way
        # The links to them first, so a read of the moved files again finds each link leading to a file there.
        if old_path != new_path:
            self._links_led(FilesMoved((story_tests / old_path).resolve(), (story_tests / new_path).resolve()))
        if not moved:
            return None
        in_graph = StoryFilesMovedInGraph(self._session.graph, moved, (story_tests / old_path, story_tests / new_path), folder_moved.links_rewritten, placed_anew=placed_anew)
        # The old folder is gone, so a node read from a folder under it, such as a package of story tests, is read from
        # the new folder now, though the graph read none of the files themselves.
        if in_graph.held or in_graph.practices:
            self._session.session_graph.changed_in_place([place for pair in in_graph.held for place in pair], in_graph.made)
        return in_graph

    def _links_led(self, moved: Moved) -> bool:
        """Have each relative link a markdown file of the project writes to what moved moved, a story file or a heading,
        lead to where that is now (``links_led``), the story map's own and those of files no practice reads too, those a
        move made earlier left behind as well; whether any was led. Only the files whose text names what moved are
        opened. Each is written through the lines the knowledge graph keeps of it, so one another program holds open
        waits as any file of an edit does, and the graph takes the rewrite in place (*StoryLinksMovedInGraph*) rather
        than read the file again (card eadf8b9128b7)."""
        texts, is_led = self._session.graph.file_texts, False
        for file in scanned_files(Path(self._practice.reading.in_graph.source_root), {".md"}, entering_context=True):
            if moved.named not in searched_text(file):
                continue
            text, rewritten = links_led("".join(texts.of(file)), file.resolve().parent, moved)
            if not rewritten:
                continue
            is_led = True
            self._file_rewritten(file, text)
            in_graph = StoryLinksMovedInGraph(self._session.graph, file, rewritten)
            if in_graph.practices:
                self._session.session_graph.changed_in_place([file], in_graph.made)
        return is_led

    def _links_to_headings_led(self, before: dict[Path, dict[int, str]]) -> bool:
        """Have each link to a heading a rename gave another anchor lead to it (``_links_led``): before is the anchors of
        each markdown file the rename wrote, by line, as they were (``_anchors_of``); whether any was led."""
        is_led = False
        for file, anchors in before.items():
            now = self._anchors_of([file])[file]
            renamed = {anchor: now[line] for line, anchor in anchors.items() if now.get(line, anchor) != anchor}
            is_led = bool(renamed) and self._links_led(HeadingsMoved(file.resolve(), file.resolve(), renamed)) or is_led
        return is_led

    def _anchors_of(self, files: Iterable[Path]) -> dict[Path, dict[int, str]]:
        """The anchor of each heading of each markdown file of files, by its line, as the graph keeps the file."""
        texts = self._session.graph.file_texts
        return {file: anchors_by_line("".join(texts.of(file))) for file in files if file.suffix == Format("markdown").extension}

    def story_sections_moved(self, story: StoryNode, old_path: str, new_path: str) -> bool:
        """Move story's section out of each markdown scenarios file it shares with the other stories of the sub-epic its
        old path names, the file in that sub-epic's folder under story_tests that heads it, into its own scenarios file
        under the folder its new path names, with what the shared file writes above its stories that the section links
        (*StorySectionMoved*), and have the knowledge graph take the move in place (*StorySectionMovedInGraph*); whether
        any section moved. Refused (*StoryMapEditRefused*) when the story's own file is already there."""
        if not self._leaves_sub_epic(old_path, new_path):
            return False
        shared, old_parent = self._sections_shared(new_path, old_path), old_path.rpartition("/")[0]
        for file, line in shared:
            self._story_section_moved(story, (file, line), (old_parent, old_path, new_path))
        return bool(shared)

    def _sections_shared(self, path: str, old_path: str) -> list[tuple[str, int]]:
        """Each markdown scenarios file, and the line it heads it at, that heads the story the graph holds at path in a
        section it shares with the other stories of the sub-epic old_path, the story's path before a move, names: the
        file in that sub-epic's folder under story_tests."""
        story_tests = self._story_tests_folder
        in_graph = self._practice.reading.in_graph
        node = next((each for each in in_graph.nodes_at_path(path) if each.type == "Story"), None)
        if story_tests is None or node is None:
            return []
        root, folder = Path(in_graph.source_root), (story_tests / old_path.rpartition("/")[0]).resolve()
        markdown = Format("markdown").extension
        return [(file, line) for file, line in node.get_fact("headed_in") or [] if file.endswith(markdown) and (root / file).resolve().parent == folder]

    def _leaves_sub_epic(self, old_path: str, new_path: str) -> bool:
        """Whether a story moved from old_path to new_path leaves the sub-epic it was in, taking its section out of the
        scenarios files it shared there (``story_sections_moved``)."""
        return old_path != new_path

    def _sections_left_held_at_lines(self, moved: StoryNode, old_path: str, new_path: str) -> None:
        """Refuse the move of moved from old_path to new_path, another sub-epic, before any line is written, when a
        scenarios file the story leaves, one it shares in its old sub-epic, heads its section at no line
        (*OwnLinesNotWritten*, at line 0): its section has no lines there to move (``story_sections_moved``)."""
        if self._leaves_sub_epic(old_path, new_path) and any(not line for _, line in self._sections_shared(old_path, old_path)):
            raise OwnLinesNotWritten(moved, "move", 0)

    def scenarios_moved_to(self, story: StoryNode, file: str) -> StoryMap:
        """Move story's section out of each markdown scenarios file of its sub-epic's folder, or its own folder under
        it, that heads it, into file, another scenarios file there, named from the project: put in after what file holds,
        with what the file it left writes above its stories that the section links (*StorySectionMoved* ``joined_to``),
        or as the story's own file when file is not there yet; have the knowledge graph take the move in place
        (*StorySectionMovedInGraph*) and answer the map as it then holds it. A file the move leaves heading no story is
        joined to file (``_scenarios_file_joined``); one that writes text file has no place for stays, and the map
        answered names it and that text (``text_left``). Refused (*StoryMapEditRefused*), before any line is written, when
        file is no scenarios file in those folders, no other file there heads the story or file heads it already; and
        (*OwnLinesNotWritten*) when one heads it at no line (``_scenarios_move_checked``)."""
        into = self._session.paths.path_named(file)
        headed = self._scenarios_move_checked(story, file)
        for heading in headed:
            self._story_section_moved(story, heading, (story.read_path.rpartition("/")[0], story.read_path, story.read_path), into)
        root = Path(self._practice.reading.in_graph.source_root)
        kept = [self._scenarios_file_joined(root / left, into) for left in dict.fromkeys(file for file, _line in headed)]
        self.text_left = " ".join(said for said in kept if said)
        # What is left is said by the answer of this move alone, so the map is not kept for the next call.
        return self._made_from_graph() if self.text_left else self._shown_as_held()

    def refused_scenarios_move(self, story: StoryNode, file: str) -> None:
        """Refuse a move of story's scenarios into file, as ``scenarios_moved_to`` refuses it, before any line is written
        or the move kept in the change log; nothing for a move it makes."""
        self._scenarios_move_checked(story, file)

    def _scenarios_move_checked(self, story: StoryNode, file: str) -> list[tuple[str, int]]:
        """Each scenarios file of story's sub-epic's folders but file that heads story, and the line it heads it at, for
        a move of its scenarios into file. Refused (*StoryMapEditRefused*) when file is no scenarios file in those
        folders, when no other file there heads the story, and when file heads it already, since the move would then
        head it twice there, two stories of one name at one path; and (*OwnLinesNotWritten*) when one heads it at no
        line."""
        into, folders = self._session.paths.path_named(file), self._sub_epic_folders(story)
        if not into.name.endswith(STORY_FILE_SUFFIXES) or into.resolve().parent not in folders:
            names = " or ".join(self._session.paths.named_by_tools(folder) for folder in folders)
            raise StoryMapEditRefused(story, "move_scenarios_to", f"{file} is no scenarios file in {names}, where the scenarios of {story.name} are kept")
        headed = self._headed_in_folders(story, folders, into)
        if not headed:
            raise StoryMapEditRefused(story, "move_scenarios_to", f"no scenarios file in its sub-epic's folder but {file} heads {story.name}")
        if self._headed_in_folders(story, folders, None) != headed:
            raise StoryMapEditRefused(story, "move_scenarios_to", f"{file} heads {story.name} already, so the move would head it twice there: move the scenarios of {story.name} under its heading there by hand, or move them into another file")
        if any(not line for _, line in headed):
            raise OwnLinesNotWritten(story, "move_scenarios_to", 0)
        return headed

    def story_tests_read_again(self, files: Iterable[str]) -> None:
        """Have the knowledge graph read files, story tests named from the source root, again, once an edit wrote them."""
        root = Path(self._practice.reading.in_graph.source_root)
        self._session.session_graph.read_again([root / file for file in sorted(files)])

    def missing_scenarios_told(self, story: StoryNode) -> StoryMap:
        """The map as the graph holds it, ``scenarios_left`` naming each scenario of story its story tests are not to
        hold, before each code format writes the others it lacks (``Story.write_missing_scenarios``). Refused
        (*StoryMapEditRefused*) when the map shows none of story's scenarios, as a story map does, or no story test
        writes story or a story beside it."""
        if not story.scenarios:
            raise StoryMapEditRefused(story, "write_missing_scenarios", self._no_scenarios_said(story))
        tested_in = self._story_test_formats(story)
        if not tested_in:
            raise StoryMapEditRefused(story, "write_missing_scenarios", f"no story test writes {story.name}, or a story beside it in {self.file}, so its scenarios have nowhere to go")
        not_chosen = self._tests_not_chosen_said(story, [format for format in tested_in if format not in story.formats_active])
        if not any(format in story.formats_active for format in tested_in):
            raise StoryMapEditRefused(story, "write_missing_scenarios", f"{'; '.join(not_chosen)}, so its missing scenarios would be written nowhere: choose that language for acceptance_tests (fidelity.choose_format) and ask again")
        apart = [scenario for scenario in story.scenarios if any(scenario.tested_apart_from(format) for format in tested_in)]
        lacking = story.browser_tests_lacking([scenario for scenario in story.scenarios if scenario not in apart])
        self.code_left = "\n".join([*lacking, *(f"{said}, so its missing scenarios were not written there" for said in not_chosen)])
        return self._scenarios_left_told(apart)

    def _no_scenarios_said(self, story: StoryNode, why: str = "") -> str:
        """Why an edit of story's scenarios or story tests is refused when this map shows none of its scenarios, and what
        to do: open it from the scenarios files that hold them, named, as a story map shows none; or, when no other file
        holds any, add one first, since a story with no scenarios has no file to open it from (issue 266)."""
        held = [file for file in story.scenarios_files if file != self.file]
        if held:
            return f"{self.file} holds no scenario of {story.name}{why}: open it from its scenarios file, {' or '.join(held)}"
        return f"{story.name} has no scenarios yet: add one first (story.new_scenario)"

    def _tests_not_chosen_said(self, story: StoryNode, formats: list[str]) -> list[str]:
        """Each story test of formats, languages the session has not chosen, that writes story or names a story beside it,
        said with its language: what an edit of story leaves as it is, since an edit writes the languages chosen."""
        said = []
        for format in formats:
            files = list(dict.fromkeys(place.file for _, place in self.code_places_of(story.read_path, format)))
            said += [f"{file} writes {story.name} in {format}, which this session has not chosen for its story tests" for file in files]
            said += [] if files else [f"a story test in {format} names a story beside {story.name}, and this session has not chosen {format} for its story tests"]
        return said

    def _scenarios_left_told(self, left: list[StoryNode]) -> StoryMap:
        """The map as the graph holds it, ``scenarios_left`` naming each scenario of left and the test that covers it."""
        self.scenarios_left = "; ".join(f"{scenario.name}, tested by {', '.join(scenario.test_files)}" for scenario in left)
        # What is left is said by the answer of this write alone, so the map is not kept for the next call.
        return self._made_from_graph() if left or self.code_left else self._shown_as_held()

    def code_taken_told(self, taken: CodeTaken) -> StoryMap:
        """The map an edit just saved, ``code_taken`` saying what taken took out of each story test."""
        self._code_taken = taken
        return self._told_by_this_answer_alone()

    @property
    def code_taken(self) -> str:
        """Each story test the edit just saved took code out of, with its lines; empty when it took none."""
        return self._code_taken.said if self._code_taken is not None else ""

    def code_left_told(self, left: list[str]) -> StoryMap:
        """The map an edit of an example or a step just saved, ``code_left`` saying each of left, a story test with the
        lines of code the edit leaves for the person."""
        self.code_left = "\n".join(left)
        return self._told_by_this_answer_alone()

    def made_plain_told(self, scenario: StoryNode, named: list[ColumnsNamed], code: list[str], lacking: list[str]) -> StoryMap:
        """The map scenario, an outline before, was just saved on as a plain scenario, its answer saying what is left to
        do: named, the lines that still name columns of its Examples table (``text_left``), code, what its story tests
        still write for its rows (``code_left``), and lacking, the story tests that do not hold it (``scenarios_left``)."""
        if named:
            lines = "; ".join(f"line {each.number}, `{each.line}`, names {' and '.join(each.columns)}" for each in named)
            self.text_left = f"{self.file} still names columns of the Examples table taken out: {lines}: write what each says now with step.rename"
        if lacking:
            self.scenarios_left = f"{scenario.name}, which {' and '.join(lacking)} {'does' if len(lacking) == 1 else 'do'} not hold: story.write_missing_scenarios writes it there"
        self.code_left = "\n".join(code)
        return self._told_by_this_answer_alone() if named or code or lacking else self._model

    def column_told(self, said: str, named: list[ColumnsNamed], code: list[str]) -> StoryMap:
        """The map a column of an examples table was just renamed or taken out on, its answer saying what is left to do:
        named, the lines of the scenarios file that still name it (``text_left``), after said, what became of it, and
        code, the lines of its story tests that say it (``code_left``)."""
        if named:
            lines = "; ".join(f"line {each.number}, `{each.line}`" for each in named)
            self.text_left = f"{self.file} still names the column {said}: {lines}: change each by hand"
        self.code_left = "\n".join(code)
        return self._told_by_this_answer_alone() if named or code else self._model

    def givens_not_run_told(self, not_run: GivensNotRun) -> StoryMap:
        """The map an edit of a background just saved, ``givens_not_run`` saying what not_run finds once the story tests
        are written."""
        self._givens_not_run = not_run
        return self._told_by_this_answer_alone()

    @property
    def givens_not_run(self) -> str:
        """Each story test the edit just saved is written in whose Background its project never runs; empty when each
        runs."""
        return self._givens_not_run.said if self._givens_not_run is not None else ""

    def _told_by_this_answer_alone(self) -> StoryMap:
        """The map an edit just saved, not kept for the next call, which would say again what this edit's answer says."""
        MAPS_KEPT_AFTER_EDITS.taken(self._path, self._session)
        self._kept_for_next = False
        return self._model

    def story_test_told(self, story: StoryNode, language: str) -> StoryMap:
        """The map as the graph holds it, before language, a code format, writes story's own story test
        (``story_test_made``). Refused (*StoryMapEditRefused*) when the map shows none of story's scenarios, Stories
        writes no story test in language, the session has it switched off, or a story test in it writes story."""
        format = self._story_test_format(story, "make_story_test", language)
        if not story.scenarios:
            raise StoryMapEditRefused(story, "make_story_test", self._no_scenarios_said(story))
        tested = sorted(self._story_tests_naming(story, format))
        path, _ = self._own_story_test(story, format).written(set())
        if tested:
            raise StoryMapEditRefused(story, "make_story_test", f"{', '.join(tested)} writes it already: story.write_missing_scenarios writes there what it lacks")
        if long_path(self._root_of_files / path).exists():
            raise StoryMapEditRefused(story, "make_story_test", f"{path} is there already and writes no story called {story.name}: move what it holds to another file, or write the story in it yourself")
        return self._scenarios_left_told([scenario for scenario in story.scenarios if scenario.tested_apart_from(format)])

    def story_test_made(self, story: StoryNode, format: str) -> bool:
        """Write story's own story test in format, in the story's folder under ``story_tests``, with each scenario no
        ``Test:`` line gives another test (*OwnStoryTest*), and have the graph read it; nothing once one writes story."""
        if self._story_tests_naming(story, format):
            return True
        path, text = self._own_story_test(story, format).written({scenario.name for scenario in story.scenarios if scenario.tested_apart_from(format)})
        file = long_path(self._root_of_files / path)
        if file.exists():
            return False
        self._session.graph.file_texts.write_now(file, text)
        self.story_tests_read_again([path])
        return True

    def story_test_removal_told(self, story: StoryNode, language: str, with_code: bool) -> StoryMap:
        """The map as the graph holds it, before language, a code format, takes story's own story test away
        (``story_test_taken_away``). Refused (*StoryMapEditRefused*) when no story test in language writes story, one
        writes another story too, or, without with_code, it holds code or any other line a person wrote."""
        format = self._story_test_format(story, "remove_story_test", language)
        files = sorted(self._story_tests_naming(story, format))
        if not files:
            raise StoryMapEditRefused(story, "remove_story_test", f"no story test in {format} writes {story.name}")
        if not story.scenarios:
            raise StoryMapEditRefused(story, "remove_story_test", self._no_scenarios_said(story, ", so what its story test holds that no tool wrote cannot be told"))
        self._refused_in_shared_story_files(story, format, files, "remove_story_test", "remove each scenario of {story} instead (scenario.remove)")
        self._story_tests_lose_nobody_s_lines(story, format, files, with_code)
        return self._shown_as_held()

    def _refused_in_shared_story_files(self, story: StoryNode, format: str, files: list[str], operation: str, instead: str) -> None:
        """Refuse operation (*StoryMapEditRefused*) when a shared story file of format, among files or naming story's
        scenarios, holds them: the tier files beside it replay them, and would no longer load; instead says what to do,
        {story} standing for its name."""
        named = {block.file for block in self.story_names_in(format).last_naming(story.read_path, "")}
        if shared := sorted({*named, *(file for file in files if SHARED_STORY_FILE in file.rpartition("/")[2])}):
            raise StoryMapEditRefused(story, operation, f"{', '.join(shared)} holds scenarios other files run, which would no longer load: {instead.format(story=story.name)}")

    def story_removal_checked(self, story: StoryNode, format: str, with_code: bool) -> list[str]:
        """Each story test of format, a code format, that writes story, named from the source root, which its removal
        (``Story.remove``) takes away, or takes the story's block out of when it writes another story too
        (``story_taken_out_of_code``). Refused (*StoryMapEditRefused*) when a shared story file holds its scenarios, and,
        without with_code, when one of its own holds code or any other line a person wrote."""
        files = sorted(self._story_tests_naming(story, format))
        self._refused_in_shared_story_files(story, format, files, "remove", "remove each scenario of {story} first (scenario.remove), then the story")
        self._story_tests_lose_nobody_s_lines(story, format, self._own_of(story, format, files), with_code, "remove")
        return files

    def story_taken_out_of_code(self, story: StoryNode, format: str, files: list[str], with_code: bool) -> bool:
        """Take each of files, the story tests of format that wrote story before its removal, off the disk when it
        writes no other story, else the story's block out of it (``StoryNode.taken_out_of_code``), and have the graph read
        them again. Refused, the files left, when one of its own holds by now what a person wrote and with_code is not
        given, as ``story_removal_checked`` refuses it: a removal written later, as ``graph.synch`` writes it, never
        takes away code typed since."""
        own = self._own_of(story, format, files)
        self._story_tests_lose_nobody_s_lines(story, format, own, with_code, "remove")
        texts = self._session.graph.file_texts
        # A write of one still held would put it back once the writes held are made.
        texts.write_held()
        for file in own:
            texts.take_away(self._root_of_files / file)
        blocks = [block for held in story._blocks_held(format)[:1] for block in held if block.file not in own]
        taken = story.taken_out_of_code(blocks)
        if own:
            self.story_tests_read_again(own)
        return taken

    def _own_of(self, story: StoryNode, format: str, files: list[str]) -> list[str]:
        """The files of files, story tests of format, that write no story but story, as the disk holds them."""
        test = self._own_story_test(story, format)
        on_disk = [(file, self._root_of_files / file) for file in files]
        return [file for file, path in on_disk if long_path(path).exists() and not test.other_stories(path, bytes_on_disk(path).decode("utf-8", "replace").replace("\r\n", "\n"))]

    def _story_tests_lose_nobody_s_lines(self, story: StoryNode, format: str, files: list[str], with_code: bool, operation: str = "remove_story_test") -> None:
        """Refuse (*StoryMapEditRefused*) operation, the removal of files, the story tests of format that write story,
        when one writes another story too, or, without with_code, holds code or any other line a person wrote; the code
        of its steps only when operation removes the story test alone, since a removal of the story takes its steps' code
        with its scenarios, as a scenario's removal does. Each is read as
        the disk holds it, not as the graph kept it: a person types in an editor without the graph knowing, and the
        removal takes away what the disk holds (card 4cfa9b32546a)."""
        own = self._own_story_test(story, format)
        for file in files:
            path = self._root_of_files / file
            if not long_path(path).exists():
                continue
            # The disk, not a text the file waits for nor one it is read as while an edit runs (*FilesWaiting*).
            text = bytes_on_disk(path).decode("utf-8", "replace").replace("\r\n", "\n")
            if others := own.other_stories(path, text):
                raise StoryMapEditRefused(story, operation, f"{file} writes {', '.join(others)} too: remove each scenario of {story.name} instead (scenario.remove)")
            if with_code:
                continue
            if operation == "remove_story_test" and (coded := own.steps_with_code(path, text)):
                raise StoryMapEditRefused(story, operation, f"{file} holds the code of {len(coded)} steps, the first '{coded[0]}', which would be lost: ask again with with_code true to remove it too")
            try:
                if operation == "remove":
                    own.refuse_lines_outside_steps(path, text)
                else:
                    own.refuse_lines_lost(path, text)
            except StoryTestLeft as held:
                where = f"line {held.line}, `{held.call}`, which no tool wrote and the removal would lose" if held.line else held.reason
                raise StoryMapEditRefused(story, operation, f"{file} holds {where}: move what you keep to another file, or ask again with with_code true to remove it too") from held

    def story_test_taken_away(self, story: StoryNode, format: str, with_code: bool) -> bool:
        """Take each story test of format that writes story off the disk, and off the graph; nothing once none does.
        Refused, the files left, when one holds by now what a person wrote and with_code is not given, as the edit's
        own check refuses it: a removal written later, as ``graph.synch`` writes it, never takes away code typed since."""
        files = sorted(self._story_tests_naming(story, format))
        self._story_tests_lose_nobody_s_lines(story, format, files, with_code)
        texts = self._session.graph.file_texts
        # A write of one still held would put it back once the writes held are made.
        texts.write_held()
        for file in files:
            texts.take_away(self._root_of_files / file)
        self.story_tests_read_again(files)
        return True

    def _story_test_format(self, story: StoryNode, operation: str, language: str) -> str:
        """The code format language names, refused for operation when Stories writes no story test in it or the session
        has it switched off."""
        formats = self._code_formats()
        if language not in formats:
            raise StoryMapEditRefused(story, operation, f"Stories writes no story test in {language or 'a language with no name'}: choose from {', '.join(formats)}")
        if language not in story.formats_active:
            raise StoryMapEditRefused(story, operation, f"{language} is switched off in this session: switch it on first")
        return language

    def _story_tests_naming(self, story: StoryNode, format: str) -> set[str]:
        """Each story test of format that writes story, or names it in its scenarios, as a shared story file does."""
        return {place.file for _, place in self.code_places_of(story.read_path, format)} | {block.file for block in self.story_names_in(format).last_naming(story.read_path, "")}

    def _own_story_test(self, story: StoryNode, format: str) -> OwnStoryTest:
        reading = self._practice.reading
        node = reading.in_graph.node_at_path(story.read_path)
        file = self._path.resolve().relative_to(self._root_of_files.resolve()).as_posix()
        return OwnStoryTest(self._practice.formats.adapter_class(format), story, self._root_of_files, file, reading.story_tree.order_of(node) if node is not None else "")

    @property
    def _root_of_files(self) -> Path:
        """The folder the graph names its files from."""
        return Path(self._practice.reading.in_graph.source_root)

    def _story_test_formats(self, story: StoryNode) -> list[str]:
        """Each code format a story test writes story in, or names a story beside it in (*StoryNamesInCode*)."""
        return [format for format in self._code_formats() if self.code_places_of(story.read_path, format) or self.story_names_in(format).last_naming(story.read_path, "") or self.story_names_in(format).last_beside(story)]

    def _code_formats(self) -> list[str]:
        """Each code format Stories writes story tests in."""
        languages = {Path(ending).suffix for reader in self._story_files.code_readers for ending in reader.story_file_suffixes}
        return sorted({Format.from_extension(suffix).name for suffix in languages})

    def _scenarios_file_joined(self, left: Path, into: Path) -> str:
        """Take left, a scenarios file a move of scenarios into into left heading no story, off the disk, once into writes
        the text left still wrote (``_text_left_put_in``), and give each
        story test of its folder named for it into's name, naming into where it named left (*ScenariosFileJoined*);
        have the knowledge graph take both in place, reading nothing again (*StoryFilesMovedInGraph*). A file still
        heading a story is left as it is, and so is one writing text that has no place in into, which is answered."""
        texts = self._session.graph.file_texts
        if not heads_no_story("".join(texts.of(left))):
            return ""
        if kept := self._text_left_put_in(left, into):
            return kept
        # A write of left still held would put it back once the writes held are made.
        texts.write_held()
        joined = ScenariosFileJoined(left, into)
        renames = joined.renames()
        in_graph = StoryFilesMovedInGraph(self._session.graph, renames, (left.parent, left.parent), taken_away=[left])
        for old, new in renames:
            texts.move(old, new, joined.text_renamed("".join(texts.of(old)), renames))
        texts.take_away(left)
        self._session.session_graph.changed_in_place([left, *(place for pair in renames for place in pair)], in_graph.made)
        self._links_led(FilesMoved(left.resolve(), into.resolve()))
        return ""

    def _text_left_put_in(self, left: Path, into: Path) -> str:
        """Have into write, above its stories, each text left, heading no story now, writes that into does not
        (*TextLeftInScenariosFile*), every node of into below it moved by as many lines. Text with no place in into
        is put nowhere, left keeping all it writes: what the person is told of it then, empty when none is kept. A
        file in the story's own folder has a place for none, since what left writes is its whole sub-epic's."""
        texts, in_graph = self._session.graph.file_texts, self._practice.reading.in_graph
        text = TextLeftInScenariosFile("".join(texts.of(left)), "".join(texts.of(into)))
        files = [self._session.paths.named_by_tools(file) for file in (left, into)]
        in_one_folder = left.resolve().parent == into.resolve().parent
        if kept := text.with_no_place if in_one_folder else [*text.with_no_place, *text.put_in]:
            return f"{files[0]} heads no story now and is kept, since it still writes text {files[1]} has no place for: {'; '.join(kept)}. Put that text where it belongs, then delete the file."
        into_node = in_graph.file_node(self._named_in_graph(into.resolve()))
        for start, end, lines in text.changes:
            held = list(texts.of(into))
            NodeLines(into_node, texts).rewrite_file("".join([*held[:start], *lines, *held[end:]]))
        return ""

    def _sub_epic_folders(self, story: StoryNode) -> tuple[Path, ...]:
        """The folders under story_tests that keep story's scenarios files: its sub-epic's, and its own under it."""
        story_tests = self._story_tests_folder
        if story_tests is None:
            return ()
        sub_epic = (story_tests / story.read_path.rpartition("/")[0]).resolve()
        return sub_epic, sub_epic / Name(story.name).kebab

    def _headed_in_folders(self, story: StoryNode, folders: tuple[Path, ...], into: Path | None) -> list[tuple[str, int]]:
        """Each markdown scenarios file in folders but into, every one when into is none, and the line it heads story
        at, as the graph holds it."""
        in_graph = self._practice.reading.in_graph
        node = next((each for each in in_graph.nodes_at_path(story.read_path) if each.type == "Story"), None)
        if node is None:
            return []
        root, markdown = Path(in_graph.source_root), Format("markdown").extension
        held = [(file, line) for file, line in node.get_fact("headed_in") or [] if file.endswith(markdown)]
        return [(file, line) for file, line in held if (root / file).resolve().parent in folders and (into is None or (root / file).resolve() != into.resolve())]

    def _story_section_moved(self, story: StoryNode, heading: tuple[str, int], paths: tuple[str, str, str], into: Path | None = None) -> None:
        """Move story's section headed at heading, a file named from the source root and a line, as
        ``story_sections_moved`` moves each into the story's own file, or into into, another scenarios file, as
        ``scenarios_moved_to`` moves it."""
        in_graph, texts = self._practice.reading.in_graph, self._session.graph.file_texts
        root, story_tests = Path(in_graph.source_root), self._story_tests_folder
        shared, own = root / heading[0], into or self._session.paths.path_named(self.story_file_of(story.name, story.parent))
        there = long_path(own).exists()
        if there and into is None:
            raise StoryMapEditRefused(self._model, "save", f"{own} is already there: the section of {story.name} in {shared} has nowhere to go")
        folders = tuple(folder.resolve().relative_to(story_tests.resolve()).as_posix() for folder in (shared.parent, own.parent))
        before = "".join(texts.of(shared))
        moved = StorySectionMoved(before, heading[1], paths, folders, self._shared_examples(heading[0]))
        joined, own_line = moved.joined_to("".join(texts.of(own)) if there else "")
        held = in_graph.file_node(heading[0])
        for first, last in moved.taken_out:
            lines = list(texts.of(shared))
            NodeLines(held, texts).rewrite_file("".join(lines[:first - 1] + lines[last:]))
        long_path(own.parent).mkdir(parents=True, exist_ok=True)
        texts.write(own, joined.splitlines(keepends=True))
        made = StorySectionMovedInGraph(in_graph, self._practice, paths[2], (heading[0], self._named_in_graph(own.resolve()), own_line), moved.examples_taken_out)
        self._session.session_graph.changed_in_place([shared, own], made.made)
        self._links_led(HeadingsMoved(shared.resolve(), own.resolve(), anchors_followed(before, heading[1], joined, own_line)))

    def story_blocks_moved(self, story: StoryNode, old_path: str, new_path: str, format: str) -> bool:
        """Move story's block out of each story test of format, a code format, it shares with the other stories of the
        sub-epic its old path names, the story test in that sub-epic's folder under story_tests that writes it, into its
        own story test under the folder its new path names: the lines above the first story's block, its comments and
        imports, copied there, then its block, with the comment lines above it that describe the story; and have the
        knowledge graph take the move in place, in every practice that reads the file (*StoryBlockMovedInGraph*). A
        shared story file, which writes no block of the story, gives up the story's scenarios to one of its own there,
        with the files that replay them (``_story_parted_from``); whether any block or scenario moved. Refused (*StoryMapEditRefused*) when the story's own story test is already there."""
        story_tests = self._story_tests_folder
        if story_tests is None or old_path == new_path:
            return False
        folder = (story_tests / old_path.rpartition("/")[0]).resolve()
        root = Path(self._practice.reading.in_graph.source_root)
        shared = [(node, place) for node, place in self.code_places_of(new_path, format) if (root / place.file).resolve().parent == folder]
        for node, place in shared:
            self._story_block_moved(story, node, place, (old_path, new_path))
        names = self.story_names_in(format)
        # A move written again after the files were read again finds its scenarios under the folder's own path.
        naming = {} if shared else {root / file: None for path in (new_path, old_path) for file in names.files_naming(path) if (root / file).resolve().parent == folder}
        for file in naming:
            self._story_parted_from(file, story, new_path, format)
        on_screen = self._story_parted_on_screen(story, (old_path, new_path), folder, format)
        return bool(shared or naming or on_screen)

    def _story_parted_on_screen(self, story: StoryNode, paths: tuple[str, str], folder: Path, format: str) -> list[Path]:
        """Move story's describe out of each browser story test of format in folder, its old sub-epic's, into a browser
        story test of its own under the folder its new path names, paths being its old and new path, the lines above the
        first describe copied there with their relative imports moved, then have the knowledge graph read both again; the
        files written. A browser story test is found by the scenarios of the story it holds (``StoryNamesInCode.lines_on_screen``),
        since the graph places the scenarios there and not the story: at the new path while the graph keeps them where
        the move took them, at the old one once the file is read again, its folder giving them that path, as a synch
        replaying the move finds them. Refused (*StoryMapEditRefused*) when the story's own browser story test is
        already there, or the file was changed by hand since the graph read it."""
        texts, root = self._session.graph.file_texts, Path(self._practice.reading.in_graph.source_root)
        written: list[Path] = []
        new_path = paths[1]
        names = self.story_names_in(format)
        held: dict[str, set[int]] = {}
        for path in paths:
            for file, lines in names.lines_on_screen(path).items():
                held.setdefault(file, set()).update(lines)
        for file, lines in (held or self._described_in_folder(folder, paths[0], format)).items():
            shared = root / file
            if shared.resolve().parent != folder:
                continue
            own_folder = (self._story_tests_folder / new_path).resolve()
            own = own_folder / f"{Name(story.name).kebab}{_code_suffix(shared.name)}"
            if long_path(own).exists():
                raise StoryMapEditRefused(self._model, "save", f"{own} is already there: the describe of {story.name} in {shared} has nowhere to go")
            if texts.changed_since_kept(shared):
                raise StoryMapEditRefused(self._model, "save", f"{shared} changed by hand since the graph read it, so the describe of {story.name} stays in it")
            spec = self._practice.formats.adapter_class(format)().story_file(file, "".join(texts.of(shared)))
            left, taken = spec.story_parted(lines)
            if not taken:
                continue
            tests = self._story_tests_folder.resolve()
            folders = [each.relative_to(tests).as_posix() for each in (folder, own_folder)]
            taken = relative_imports_moved(taken, *folders, f"{folders[0]}/{Name(story.name).kebab}", new_path)
            long_path(own_folder).mkdir(parents=True, exist_ok=True)
            texts.write(own, taken.splitlines(keepends=True))
            texts.write(shared, left.splitlines(keepends=True))
            written += [own, shared]
        if written:
            texts.write_held()
            self._session.session_graph.read_again(written)
        return written

    def _described_in_folder(self, folder: Path, old_path: str, format: str) -> dict[str, set[int]]:
        """Each browser story test of format in folder, the story's old sub-epic's, named from the source root, with the
        lines of the scenarios of the describe whose path is old_path: the folder's path and the describe's name, as the
        file's reader gives it. Once the file is read again after the story moved, its describe joins no story on the map,
        so the graph holds none of its scenarios to find it by (``lines_on_screen``)."""
        texts, root, adapter = self._session.graph.file_texts, self._root_of_files.resolve(), self._practice.formats.adapter_class(format)()
        held: dict[str, set[int]] = {}
        for found in sorted(long_path(folder).iterdir()) if long_path(folder).is_dir() else []:
            file = (folder / found.name).resolve().relative_to(root).as_posix()
            if not is_screen_spec_file(file):
                continue
            for story in adapter.story_file(file, "".join(texts.of(root / file))).stories:
                if Name(story.name).kebab == old_path.rpartition("/")[2]:
                    held.setdefault(file, set()).update(scenario.source.start_line for scenario in story.scenarios if scenario.source)
        return held

    def scenario_moved_in_code(self, scenario: str, paths: tuple[str, str], before: str, format: str) -> None:
        """Move the block of the scenario called scenario, held at the first of paths before a move and at the second now, and the block of
        each row of an outline a story test writes as a scenario, in each story test of format that writes one: into the
        story the second path names, just before the scenario at before there, or the first after it that the story test
        writes, or last (*ScenarioMovedInCode*); then have the knowledge graph read those story tests again. A block that
        stands in that story already is moved there. A shared or browser story test, which names the story in each
        scenario's call or describe, has the scenario's call name the story it moved to, or its describe moved into that
        story's (``_moved_where_named``). Each story test is written or none is: refused (*StoryTestLeft*) when a block
        cannot move with the code in it."""
        texts, root = self._session.graph.file_texts, self._root_of_files
        old_story, new_story = (path.rpartition("/")[0] for path in paths)
        held = self._scenario_places(scenario, paths, format)
        changed = [file for file in dict.fromkeys(file for file, _ in held) if texts.changed_since_kept(root / file)]
        into = {place.file: place.line for _, place in self.code_places_of(new_story, format)}
        if changed := [*changed, *(file for file in into if texts.changed_since_kept(root / file))]:
            self.story_tests_read_again(changed)
            held, into = self._scenario_places(scenario, paths, format), {place.file: place.line for _, place in self.code_places_of(new_story, format)}
        if old_story != new_story:
            there = self._story_tests_holding_it_under(new_story, scenario, {file for file, _ in held}, format)
            held = [(file, line) for file, line in held if file not in there and not self._stands_in(file, line, into.get(file, 0), format)]
        named = {file: line for file, line in reversed(held) if self._is_named_by_story(file)}
        written = self._moved_where_named(scenario, named, (old_story, new_story), before, format)
        if rest := [(file, line) for file, line in held if file not in named]:
            written.update(self._moved_in_blocks(rest, into, new_story, before, format))
        for file, text in written.items():
            long_path((root / file).parent).mkdir(parents=True, exist_ok=True)
            texts.write(root / file, text.splitlines(keepends=True))
        texts.write_held()
        self.story_tests_read_again(written)

    def _story_tests_holding_it_under(self, story: str, scenario: str, files: set[str], format: str) -> set[str]:
        """Each of files, story tests of format, that writes scenario under the story at story alone and under no other,
        as a hand move leaves a shared story test, which names the story in each scenario's call: the move is made there
        already, so nothing of it is left to write (issue 281)."""
        node = self._practice.reading.in_graph.node_at_path(story)
        if node is None:
            return set()
        texts, adapter = self._session.graph.file_texts, self._practice.formats.adapter_class(format)()
        held: set[str] = set()
        for file in files:
            read = adapter.story_file(file, "".join(texts.of(self._root_of_files / file)))
            holding = [each.name for each in read.stories if any(written.name == scenario for written in each.scenarios)]
            if holding == [node.name]:
                held.add(file)
        return held

    def _scenario_places(self, scenario: str, paths: tuple[str, str], format: str) -> list[tuple[str, int]]:
        """Each story test of format and line that writes scenario, or a row of it, at either of paths."""
        rows = [node.path for path in paths for node in OutlineRuns(self._session.graph, self._practice.key, format, path.rpartition("/")[0]).of(scenario)]
        places = [place for path in dict.fromkeys([*paths, *rows]) for _, place in self.code_places_of(path, format)]
        return sorted({(place.file, place.line) for place in places})

    def _stands_in(self, file: str, line: int, story: int, format: str) -> bool:
        """Whether the block on line of file stands in the story whose block opens on line story there."""
        stories = [place.line for node in self._practice.reading.in_graph.nodes("Story") for _, place in self.code_places_of(node.path, format) if place.file == file and place.line < line]
        return bool(story) and max(stories, default=0) == story

    def _moved_in_blocks(self, held: list[tuple[str, int]], into: dict[str, int], new_story: str, before: str, format: str) -> dict[str, str]:
        """The text of each story test of format that writes the scenario at held in a block of a story, the block moved
        into the story at new_story, which opens on the line into names in each story test that writes it
        (*ScenarioMovedInCode*)."""
        texts, root = self._session.graph.file_texts, self._root_of_files
        following = self._first_written_from(new_story, before, format) if before else {}
        story = self._practice.reading.in_graph.node_at_path(new_story)
        moved = ScenarioMovedInCode(ScenarioPlaces(held, into, following), lambda file: "".join(texts.of(root / file)), lambda file: self._story_test_for_move(story.path, file, format))
        try:
            return moved.written()
        except StoryTestLeft as left:
            raise StoryTestLeft(left.reason, left.line, left.call, left.file or held[0][0]) from left

    def _is_named_by_story(self, file: str) -> bool:
        """Whether file is a browser or a shared story test, which names the story in each scenario's describe or call."""
        return is_screen_spec_file(file) or SHARED_STORY_FILE in file.rpartition("/")[2]

    def _moved_where_named(self, scenario: str, named: dict[str, int], stories: tuple[str, str], before: str, format: str) -> dict[str, str]:
        """The text of each of named, a browser or shared story test of format, with the scenario that opens on its line
        there moved under the story at the second of stories, its old story at the first: just before the scenario at
        before, else after that story's last, as the file's reader writes it (``scenario_moved_under``). A story of
        another sub-epic writes its scenarios in other files: the scenario is taken out of its shared story file and put
        in that story's (``_moved_to_other_sub_epic``)."""
        if not named:
            return {}
        texts, in_graph = self._session.graph.file_texts, self._practice.reading.in_graph
        story = in_graph.node_at_path(stories[1]).name
        story_lines, following = self._story_lines(stories[1], format), self._first_written_from(stories[1], before, format) if before else {}
        if stories[0].rpartition("/")[0] != stories[1].rpartition("/")[0]:
            return self._moved_to_other_sub_epic(scenario, named, stories[1], story_lines, following, format)
        adapter, moved = self._practice.formats.adapter_class(format)(), {}
        for file, line in named.items():
            text = "".join(texts.of(self._root_of_files / file))
            now = adapter.story_file(file, text).scenario_moved_under(line, story, story_lines.get(file, []), following.get(file))
            if now != text:
                moved[file] = now
        return moved

    def _moved_to_other_sub_epic(self, scenario: str, named: dict[str, int], story_path: str, story_lines: dict[str, list[int]], following: dict[str, int], format: str) -> dict[str, str]:
        """The text of each of named, a shared or browser story test of format, with the scenario that opens on its line
        there taken out, and of the story test of the same kind that writes the story at story_path, a story of another
        sub-epic whose scenarios it holds on story_lines, with the scenario put in under it: just before the line
        following names there, else after its last (``scenario_put_in``). A story no browser story test writes yet is
        given one in its own folder (``_browser_test_of``). Refused (*StoryTestLeft*) for a story no shared story test
        of format writes yet: move it by hand, then call graph.synch."""
        texts, adapter, moved = self._session.graph.file_texts, self._practice.formats.adapter_class(format)(), {}
        text_of = lambda file: moved.get(file, "".join(texts.of(self._root_of_files / file)))  # noqa: E731
        story = self._practice.reading.in_graph.node_at_path(story_path).name
        for file, line in named.items():
            kind = is_screen_spec_file if is_screen_spec_file(file) else (lambda each: SHARED_STORY_FILE in each.rpartition("/")[2])
            into = next((each for each in story_lines if each != file and kind(each)), None)
            if into is None and is_screen_spec_file(file):
                into, made = self._browser_test_of(story_path, story, file, text_of(file), format)
                moved[into] = made
            if into is None:
                raise StoryTestLeft(f"stands in a story test of its sub-epic that names its story, and {scenario} moved to a story of another sub-epic whose story tests hold no shared story file to take it, so it stays there: move it by hand, then call graph.synch", line, "".join(texts.of(self._root_of_files / file)[line - 1:line]).strip(), file)
            moved[file], block = adapter.story_file(file, text_of(file)).scenario_taken_out(line)
            moved[into] = adapter.story_file(into, text_of(into)).scenario_put_in(block, story, story_lines.get(into, []), following.get(into))
        return moved

    def _browser_test_of(self, story_path: str, story: str, came_from: str, text: str, format: str) -> tuple[str, str]:
        """The browser story test of the story at story_path, called story, in its own folder, named from the source
        root, and its text: as it stands when the file is there, else the lines above the first describe of came_from,
        the browser story test whose text is text that a scenario of it leaves, each relative import led from the new
        folder (*ScreenSpecFile* ``header``)."""
        tests = self._story_tests_folder.resolve()
        own = (tests / story_path).resolve() / f"{Name(story).kebab}{_code_suffix(came_from.rpartition('/')[2])}"
        into = own.relative_to(self._root_of_files.resolve()).as_posix()
        if long_path(own).exists():
            return into, "".join(self._session.graph.file_texts.of(own))
        header = self._practice.formats.adapter_class(format)().story_file(came_from, text).header
        folders = [came_from.rpartition("/")[0], into.rpartition("/")[0]]
        return into, relative_imports_moved(header, *folders, folders[1], folders[1])

    def _story_lines(self, story: str, format: str) -> dict[str, list[int]]:
        """In each story test of format, the lines the knowledge graph holds the story at story and each of its
        scenarios at, so a move finds the story's block there by where it stands, never by the words of its name."""
        found: dict[str, list[int]] = {}
        for path in [story, *self._scenario_paths_of(story)]:
            for _, place in self.code_places_of(path, format):
                found.setdefault(place.file, []).append(place.line)
        return found

    def _scenario_paths_of(self, story: str) -> list[str]:
        """The path of each scenario of the story at story, in its order; none when the graph holds no story there."""
        in_graph = self._practice.reading.in_graph
        node = next((each for each in in_graph.nodes_at_path(story) if each.type == "Story"), None)
        return [edge.child.path for edge in in_graph.edge_index.from_parent("scenarios", node)] if node is not None else []

    def _first_written_from(self, story: str, before: str, format: str) -> dict[str, int]:
        """In each story test of format, the line of the first scenario of the story at story, from the one at before on,
        that it writes."""
        paths = self._scenario_paths_of(story)
        found: dict[str, int] = {}
        for path in paths[paths.index(before):] if before in paths else []:
            for _, place in self.code_places_of(path, format):
                found.setdefault(place.file, place.line)
        return found

    def _story_test_for_move(self, path: str, like: str, format: str) -> tuple[str, str]:
        """The story test of format to make for the story at path, of the kind like is, and its text with none of the
        story's scenarios. Refused (*StoryTestLeft*) when a file is there already."""
        opened = self.part_elsewhere(path) or self.shown().part_with(path)
        if not opened.scenarios and self._is_headed_here(path):
            opened = self.shown().part_with(path)
        made, text = opened.story_map.opened._own_story_test(opened, format).written({scenario.name for scenario in opened.scenarios})
        named = f"{made.rpartition('/')[0]}/{Name(opened.name).snake}{story_test_kind(like)}"
        if long_path(self._root_of_files / named).exists():
            raise StoryTestLeft(f"{named} is there already and writes no story called {opened.name}: write the story in it, or move what it holds, then call graph.synch", file=like)
        return named, text

    def _is_headed_here(self, path: str) -> bool:
        return any(part.read_path == path for part in self.shown().written_parts)

    def _story_parted_from(self, shared: Path, story: StoryNode, new_path: str, format: str) -> None:
        """Move story's scenarios out of shared, a story test of format that names the story in each of them, into a
        file of its own under the folder new_path names, each file that runs them parted the same way (the format's
        adapter ``story_parted``), a file left with nothing taken away; then have the knowledge graph read them again.
        Refused (*StoryMapEditRefused*), before any file is written, when one of the new files is already there."""
        texts = self._session.graph.file_texts
        own_folder = (self._story_tests_folder / new_path).resolve()
        own = own_folder / f"{Name(story.name).kebab}{_code_suffix(shared.name)}"
        parted = self._practice.formats.adapter_class(format).story_parted(shared, own, story.name, lambda path: "".join(texts.of(path)))
        for file in parted:
            if file.parent == own_folder and long_path(file).exists():
                raise StoryMapEditRefused(self._model, "save", f"{file} is already there: the scenarios of {story.name} in {shared} have nowhere to go")
            if texts.changed_since_kept(file):
                raise StoryMapEditRefused(self._model, "save", f"{file} changed by hand since the graph read it, so the scenarios of {story.name} stay in it")
        # The new files first, so a write that fails leaves the scenarios in the file they were in.
        for file, text in sorted(parted.items(), key=lambda each: each[0].parent != own_folder):
            if text:
                texts.write(file, text.splitlines(keepends=True))
            else:
                texts.take_away(file)
        texts.write_held()
        self._session.session_graph.read_again(list(parted))

    def _story_block_moved(self, story: StoryNode, node: Node, place: Location, paths: tuple[str, str]) -> None:
        """Move story's block written at place, node's place in a shared story test, as ``story_blocks_moved`` moves
        each; paths are the story's old and new path, whose folders a module the block's file imports moves between. A story
        held at no line there is refused (*OwnLinesNotWritten*), since no line of the file is its block; one whose block
        stands in a function, which the files of each tier import and call, leaves its file as it was (*StoryTestLeft*)."""
        texts, root = self._session.graph.file_texts, Path(self._practice.reading.in_graph.source_root)
        shared = root / place.file
        own = self._session.paths.path_named(self.story_file_of(story.name, story.parent)).with_name(f"{Name(story.name).snake}{_code_suffix(shared.name)}")
        if long_path(own).exists():
            raise StoryMapEditRefused(self._model, "save", f"{own} is already there: the block of {story.name} in {shared} has nowhere to go")
        block = self._block_written(type(story), story.name, node, place).span_lines_edited(texts, place, "move")
        if block is None:
            raise StoryMapEditRefused(self._model, "save", f"{shared} has no block of {story.name} to move: its format writes none")
        first, last = _first_and_last(block)
        lines = list(texts.of(shared))
        opening = next((at for at in range(first, last + 1) if not lines[at - 1].lstrip().startswith(("#", "//", "/*", "*"))), first)
        if lines[opening - 1][:1].isspace():
            story.left_unwritten_in(Format.from_extension(shared.suffix).name, place.file)
            raise StoryTestLeft(
                f"stands in a function the files of each tier call, so it stays in {place.file}: move the function to {self._named_in_graph(own.resolve())}, "
                "have each file that calls it import it from there, then call graph.synch", opening, lines[opening - 1].strip()
            )
        header = lines[:self._first_block_line(place.file, Format.from_extension(shared.suffix).name) - 1]
        if own.name.lower().endswith(SCRIPT_SUFFIXES):
            folders = [folder.resolve().relative_to(self._story_tests_folder.resolve()).as_posix() for folder in (shared.parent, own.parent)]
            header = relative_imports_moved("".join(header), *folders, *paths).splitlines(keepends=True)
        moved = StoryBlockMovedInGraph(self._session.graph, place.file, self._named_in_graph(own.resolve()), (first, last, len(header) + 1))
        moved.held()
        start = first
        if last == len(lines) or not lines[last].strip():
            while start > 1 and not lines[start - 2].strip():
                start -= 1
        NodeLines(node, texts, Location(place.file, start, last)).take_out()
        long_path(own.parent).mkdir(parents=True, exist_ok=True)
        block = [line if line.endswith(("\n", "\r")) else line + "\n" for line in lines[first - 1:last]]
        texts.write(own, [*header, *block])
        self._session.session_graph.changed_in_place([shared, own], moved.made)

    def _block_written(self, kind: type, name: str, node: Node, place: Location) -> StoryNode:
        """The story called name as the story test at place, node's place there, writes it: a story of kind, written by
        the format's adapter, whose own span is its block there, the comment lines above it that describe the story
        among them. A move of the block takes its span as an edit (``span_lines_edited``), refused for a story held at no
        line of the file; a read of it takes its span as a read (``span_lines_read``), none there."""
        format = Format.from_extension(Path(place.file).suffix).name
        return kind.kind_written_by(node.practice.formats.adapter_class(format)).named(name).standing_on(node)

    def _first_block_line(self, file: str, format: str) -> int:
        """The first line of the first story's block in file, a story test of format: what is above it every story of
        the file shares."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Story

        texts = self._session.graph.file_texts
        held = [(story, node, place) for story in self._practice.reading.in_graph.nodes("Story") for node, place in self.code_places_of(story.path, format) if place.file == file]
        # A story held at no line of the file reads no block there, and leaves the first line to the others.
        blocks = [self._block_written(Story, story.name, node, place).span_lines_read(texts, place) for story, node, place in held]
        firsts = [_first_and_last(block)[0] for block in blocks if block is not None]
        if not firsts:
            raise StoryMapEditRefused(self._model, "save", f"{file} holds no story at a line")
        return min(firsts)

    def _shared_examples(self, file: str) -> dict[str, list[str]]:
        """The examples the scenarios file named file writes above its stories, by the heading of the table each is a
        row of, each by the last name of its path, as the file reads now."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Example, Scenario, Story

        found: dict[str, list[str]] = {}
        for part in FileAsItReads(self._practice.reading.in_graph, file).story_map().written_parts:
            if isinstance(part, Example) and not isinstance(part.scope, (Story, Scenario)):
                found.setdefault(part.value.get("group", ""), []).append(part.path_by(None).rsplit("/", 1)[-1])
        return found

    def refused_story_tests_move(self, part: StoryNode, old_path: str) -> None:
        """Refuse a move of part's story files from the folder old_path names to the one its path names, as
        ``save_story_tests_moved`` refuses it, before any file moves or the move is kept in the change log: when a file
        is at the new place of one it would move with other text (*StoryMapEditRefused*); nothing for a move it makes."""
        story_tests = self._story_tests_folder
        if story_tests is None:
            return
        try:
            StoryFolderMoved(story_tests, old_path, part.read_path, self._session.graph.file_texts).refuse_files_in_the_way()
        except StoryFileInTheWay as in_the_way:
            raise self._in_the_way_refusal(part, "move_story_tests", in_the_way) from in_the_way

    def _in_the_way_refusal(self, node: StoryNode | StoryMap, edit: str, in_the_way: StoryFileInTheWay) -> StoryMapEditRefused:
        """The refusal of edit on node for the file in the way, naming each file as the tools name it."""
        named = self._session.paths.named_by_tools
        return StoryMapEditRefused(node, edit, f"{named(in_the_way.there)} already holds other text than {named(in_the_way.moved)}, which the move would put there")

    def save_story_tests_moved(self, part: StoryNode, old_path: str) -> StoryMap:
        """Save the move of part's story files from the folder old_path names under the
        story_tests beside this map to the folder its path names now, for an epic or story a move left behind; answer the
        map as the graph then holds it. A story the graph kept under no epic, since its folder named none, has its place
        now, and a file the graph never read is read from its path, so when there is either, the story files moved are
        read again there, all together (card d61f64bfe8b3)."""
        if self.refusal:
            raise StoryMapEditRefused(self._model, "save", self.refusal)
        in_graph = self._folder_moved(old_path, part.read_path, placed_anew=True)
        read = [pair for pair in in_graph.moved if self._reads_stories_in(pair[1])] if in_graph is not None else []
        if any(pair not in in_graph.held for pair in read):
            self._session.session_graph.read_again([place for pair in read for place in pair])
        return self._shown_as_held()

    def _reads_stories_in(self, file: Path) -> bool:
        """Whether Stories reads files of file's extension: markdown, or the language of a story test."""
        endings = [ending for reader in self._story_files.code_readers for ending in reader.story_file_suffixes]
        return file.suffix in {Format("markdown").extension, *(Path(ending).suffix for ending in endings)}

    def save_removed(self, removed: StoryNode) -> StoryMap:
        """Save the removal of removed, and every node under it, made on the map last shown, by taking out the lines it
        and they are written on in this file (*OutlineNodeLines* ``taken_out_with_under``), every other line left as it
        was, and the bullet of each story removed out of the increments of the thin slice that delivered or retired it
        (*DeliveredLines* ``removed``), and having the knowledge graph drop those nodes (*MovedInGraph*
        ``removed``); answer the map as it then holds it. A story removed leaves each scenarios file that heads it too:
        its section is taken out, or the file when it heads no other story (``_story_section_taken_out``), so no format
        draws it again (the person, 2026-12-18). A scenario removed from its scenarios file has its own lines
        taken out there (*ScenarioNodeLines* ``taken_out``), and a step, or a step chained onto one, its own lines
        (``_save_step_removed``, ``_save_continuation_removed``). Refused (``_refused_off_own_lines``) when this file is
        neither, or its graph holds no node of removed read from it. An increment is written in the thin slice
        alone (``save_sliced``)."""
        if self.refusal:
            raise StoryMapEditRefused(self._model, "save", self.refusal)
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Example, Increment

        if isinstance(removed, Increment):
            return self._save_increment_removed(removed)
        nodes = self._nodes_read_here(removed)
        if len(nodes) == 1 and isinstance(removed, Example) and not is_story_map_file(self._path):
            return self._save_example_removed(removed, nodes[0])
        if len(nodes) == 1 and self._is_step_left_here(removed):
            return self._save_step_removed(removed, nodes[0])
        if len(nodes) == 1 and self._is_continuation_left_here(removed):
            return self._save_continuation_removed(removed, nodes[0])
        if nodes and self._is_scenario_here(removed):
            return self._save_on_own_lines(LinesEdit(removed, nodes, lambda lines, node: lines.taken_out() is None, lambda in_graph: in_graph.removed(removed.read_path)))
        if not nodes or not is_story_map_file(self._path):
            self._refused_off_own_lines()
        return self._save_removed_from_map(removed, nodes)

    def _save_example_removed(self, example: StoryNode, node: Node) -> StoryMap:
        """Take the row example is written on out of its Examples table in this scenarios file (*ExampleNodeLines*), and
        have the knowledge graph drop its node (*MovedInGraph* ``removed``); a row its table names by its place leaves
        each row after it the name of the place before, which the section that holds the table is read again for."""
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.example_node_lines import ExampleNodeLines

        texts, file = self._session.graph.file_texts, Path(self._practice.reading.in_graph.source_root, node.source.file).resolve()
        numbered, holder = example.named_by_its_place, example.scope.read_path
        take = lambda in_graph: in_graph.removed(example.read_path) and (not numbered or in_graph.section_read_again(holder, self._practice))  # noqa: E731 - the one removal
        own_row = example.outline_row and example.scope.is_outline
        row = ExampleNodeLines(node, texts)
        return self._save_on_own_lines(LinesEdit(example, [], lambda lines, held: True, take, (file, lambda: (row.take_out() if own_row else row.taken_out_with_emptied_table()) is None)))

    def _save_removed_from_map(self, removed: StoryNode, nodes: list[Node]) -> StoryMap:
        """Take out the lines removed and every node under it are written on in the story map, and each removed story's
        bullet out of the increments of the thin slice that delivered or retired it, which the answer names (``text_taken``); refused (``_refused_off_own_lines``) when the thin slice
        cannot be written."""
        changes = NodeChanges(self._parts_shown, self._model)
        on_slice = {story.name for increment in self._model.increments for story in (*increment.stories, *increment.retires) if story.read_path in changes.removed}
        changes.made_on_increments(self._model)
        also = self._slice_written(lambda lines: lines.removed(on_slice), named=True) if on_slice else None
        if on_slice and also is None:
            self._refused_off_own_lines()
        # The graph's story map imports this module.
        from cdd_guidance.practices.stories.model.graph_story_map import with_parts

        stories = [part for part in with_parts(removed) if part.semantic_type() == "Story"]
        headed = sorted(((story, file, line) for story in stories for file, line in self._scenarios_headings_of(story)), key=lambda heading: heading[2], reverse=True)
        sections = [(Location(file, line), lambda story=story, heading=(file, line): self._story_section_taken_out(story, heading)) for story, file, line in headed]
        saved = self._save_on_own_lines(LinesEdit(removed, nodes, lambda lines, node: lines.taken_out_with_under() is None, lambda in_graph: in_graph.removed(removed.read_path), also, sections, EditKind.REMOVAL))
        self._scenarios_files_emptied_taken_away([*dict.fromkeys(file for _story, file, _line in headed)])
        return saved

    def _scenarios_headings_of(self, story: StoryNode) -> list[tuple[str, int]]:
        """Each scenarios file that heads story, named from the source root, and the line it heads it at: the file a
        node of its path was read from, and each heading the graph keeps of it in another (``headings_of``)."""
        reading = self._practice.reading
        nodes = reading.in_graph.nodes_at_path(story.read_path)
        places = [(node.source.file, node.source.start_line) for node in nodes if node.source is not None]
        places += [(place.file, place.line) for node in nodes for place in reading.headings_of(node)]
        return list(dict.fromkeys((file, line) for file, line in places if file.endswith(STORY_FILE_SUFFIXES) and line))

    def _story_section_taken_out(self, story: StoryNode, heading: tuple[str, int]) -> bool:
        """Take story's section headed at heading, a scenarios file named from the source root and a line, out of that
        file, with each domain term, Examples table and Background no other story there links (*StorySectionMoved*
        ``taken_out``), through the lines the graph keeps of the file, so its nodes below move with it and nothing is
        read again; a file that heads no other story is left with nothing in it, which
        ``_scenarios_files_emptied_taken_away`` takes away once the removal is saved. Whether it was taken out. The file
        is written through its File node, made when the graph holds none: a file whose only scenario moved under
        another story keeps the story's heading, a place of the story's node, but no node of its own, so the graph had
        dropped its File node and the removal failed (issue 298)."""
        in_graph, texts = self._practice.reading.in_graph, self._session.graph.file_texts
        lines = list(texts.of(Path(in_graph.source_root) / heading[0]))
        section = StorySectionMoved("".join(lines), heading[1], (story.read_path.rpartition("/")[0], story.read_path, story.read_path), ("", ""), self._shared_examples(heading[0]))
        for first, last in [] if section.is_only_story else section.taken_out:
            lines = lines[:first - 1] + lines[last:]
        NodeLines(in_graph.add_file(FILE_NODE_TYPE, heading[0], Path(heading[0]).name), texts).rewrite_file("".join(lines) if not section.is_only_story else "")
        return True

    def _scenarios_files_emptied_taken_away(self, files: Iterable[str]) -> None:
        """Take each of files, scenarios files named from the source root, off the disk when a story's removal left it
        with nothing in it, and each scenarios file left heading an epic or sub-epic the map no longer holds and no
        story, with its folder left empty (*LeftoverScenariosFiles*), as an epic's removal leaves its own; have the
        graph read them again, so it holds no node of a file that is gone."""
        # The markdown scenarios file's reading imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.leftover_scenarios_files import LeftoverScenariosFiles

        reading = self._practice.reading
        root, texts = Path(reading.in_graph.source_root), self._session.graph.file_texts
        emptied = [root / file for file in files if long_path(root / file).exists() and not "".join(texts.of(root / file)).strip()]
        for file in emptied:
            texts.take_away(file)
        emptied += LeftoverScenariosFiles(reading.in_graph, texts).taken_away()
        if emptied:
            self._session.session_graph.read_again(emptied)

    @property
    def fidelities(self) -> list[FidelityGuidance]:
        """The fidelities of the session's Stories practice, whose files write the parts of the map: the map, its
        scenarios, its story tests."""
        return list(self._practice.fidelities)

    def files_under(self, part: StoryNode, suffixes: frozenset[str]) -> list[Path]:
        """The files with one of suffixes the knowledge graph read the nodes under part from, such as the story tests
        its scenarios were read from, each found through the edges that place them under part's node: the node at the
        path its name now gives it under its parent, which a rename has just changed, or, for a node its place names,
        as a step's, at the path it is read at, so a step's removal keeps the story test that writes it (card
        d5c47813ab39)."""
        path = self._path_under(part.parent.read_path if part.parent is not None else "", part) if part.path_names_it else part.read_path
        found: set[str] = set()
        pending, seen = list(self._practice.reading.in_graph.nodes_at_path(path)), set()
        while pending:
            each = pending.pop()
            if id(each) in seen:
                continue
            seen.add(id(each))
            again = [place for suffix in suffixes for place in self._practice.reading.written_again_at(each, Format.from_extension(suffix).name)]
            files = [*([each.source.file] if each.source is not None else []), *(place.file for place in (*each.places.values(), *again))]
            found.update(file for file in files if Path(file).suffix in suffixes)
            pending.extend(self._practice.reading.in_graph.graph.edges.direct_children(each))
        root = Path(self._practice.reading.in_graph.source_root)
        return sorted(root / file for file in found)

    def story_tests_under(self, part: StoryNode, format: str) -> list[Path]:
        """The story tests of format the knowledge graph read the nodes under part from (``files_under``): only the
        files a story test reader of the practice reads (``ProjectStoryFiles.reader_of``), never another file of the
        language a pattern overlay reads under the story, such as the browser test the CDD tool overlay reads as its
        e2e story (``*.story.ui_e2e_spec.py``), which CDD writes nothing in (card f082be60da69)."""
        return [file for file in self.files_under(part, frozenset({Format(format).extension})) if self._story_files.reader_of(file) is not None]

    def holds_at(self, path: str) -> bool:
        """Whether the knowledge graph holds a node at path."""
        return bool(self._practice.reading.in_graph.nodes_at_path(path))

    def story_test_blocks(self, path: str, format: str) -> list[StoryTestBlock]:
        """The block each node the knowledge graph holds at path is written as in a story test of format, a code
        format, at each place the graph holds it at there, in a second story test that writes it too among them; none
        when the graph holds it in no story test of format."""
        # The story test's blocks import the writing of the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.story_test_blocks import StoryTestBlock

        writing = self._practice.formats.adapter_class(format)().writing
        texts = self._session.graph.file_texts
        placed = [StoryTestBlock(node, texts, format, writing) for node in self.nodes_placed_in(path, format) if not SaidOtherwise(node).holds(node.places[format])]
        again = [(node, place.file) for node in self._practice.reading.in_graph.nodes_at_path(path) for place in self._practice.reading.written_again_at(node, format) if not SaidOtherwise(node).holds(place)]
        return [*placed, *(StoryTestBlock(node, texts, format, writing, again_in=file) for node, file in again)]

    def browser_tests_of(self, story: StoryNode) -> list[str]:
        """Each browser story test, in each code format an edit is written in now, that holds a scenario of story."""
        return [file for format in self._code_formats() if format in story.formats_active for file in self.story_names_in(format).browser_tests_of(story.read_path)]

    def step_blocks_under(self, path: str, format: str) -> list[StoryTestBlock]:
        """The block of each step the story tests of format write under the scenario at path, and of each chained onto one."""
        blocks, place = [], 1
        while self.holds_at(step := f"{path}/step-{place}"):
            blocks += [*self.story_test_blocks(step, format), *self.step_blocks_under(step, format)]
            place += 1
        return blocks

    def lines_holding(self, part: StoryNode, format: str, file: str) -> list[int]:
        """The line each block that writes part, found by the path it was read at, begins at in file, a story test of
        format; none for a part read at no path, as one just added is, or one file does not write."""
        if not part.read_path:
            return []
        return [block.line for block in self.story_test_blocks(part.read_path, format) if block.file == file]

    def nodes_placed_in(self, path: str, format: str) -> list[Node]:
        """Each node the knowledge graph holds at path that it places in a story test of format, a code format; none
        when it holds it in no story test of format."""
        return [node for node in self._practice.reading.in_graph.nodes_at_path(path) if node.places.get(format) is not None and node.places[format].line]

    def code_places_written(self, owner: StoryNode) -> list[tuple[Node, Location]]:
        """Each place a story test writes owner at (``code_places_of``), in each code format an edit is written in now."""
        return [placed for format in self.code_formats_written(owner) for placed in self.code_places_of(owner.read_path, format)]

    def code_formats_written(self, owner: StoryNode) -> list[str]:
        """Each code format an edit of owner is written in now."""
        return [format for format in self._code_formats() if format in owner.formats_active]

    def story_tests_not_chosen(self, owner: StoryNode) -> list[tuple[str, str]]:
        """Each story test, by its file and its language, in a code format the session has not chosen for owner that
        holds owner: an edit of owner is written only in the languages chosen, so it leaves each of these as it is."""
        return list(dict.fromkeys((place.file, format) for format in self._code_formats() if format not in owner.formats_active for _, place in self.code_places_of(owner.read_path, format)))

    def tests_not_chosen_told(self, saved: StoryMap, owner: StoryNode, left: list[tuple[str, str]], edit: str) -> StoryMap:
        """The map an edit of owner just saved, ``code_left`` naming each of left, a story test in a language the session
        has not chosen that still holds owner as it was before the edit, which edit, the edit's name, left as it is."""
        if not left:
            return saved
        said = [f"{file} still holds the {owner.semantic_type().lower()} {owner.name if edit == 'removal' else 'under its old name'}: {format} is not chosen for this session's story tests, so the {edit} left it as it is; choose {format} for them and generate them to bring it in line" for file, format in left]
        self.code_left = "\n".join(filter(None, [self.code_left, *said]))
        self._told_by_this_answer_alone()
        return saved

    def code_places_of(self, path: str, format: str) -> list[tuple[Node, Location]]:
        """Each node the knowledge graph holds at path beside each place it holds it written at in a story test of
        format, a code format: its place in that format (``Node.places``), and a story's call among the headings it is
        written under there (``StoriesReading.headings_of``), and a scenario's or a step's block in a second story test
        that writes it too (``written_again_at``); one node for each place, so a story test read as its own
        file and headed by the scenarios file beside it gives its story's block once. A line that says another step
        than the one at path is none of its places (*SaidOtherwise*)."""
        held = self._practice.reading.in_graph.nodes_at_path(path)
        placed = [(node, node.places[format]) for node in held if node.places.get(format) is not None and node.places[format].line]
        headed = [(node, place) for node in held for place in self._practice.reading.headings_of(node) if Format.from_extension(Path(place.file).suffix).name == format]
        again = [(node, place) for node in held for place in self._practice.reading.written_again_at(node, format)]
        each: dict[tuple[str, int], tuple[Node, Location]] = {}
        for node, place in [*placed, *headed, *again]:
            if not SaidOtherwise(node).holds(place):
                each.setdefault((place.file, place.line), (node, place))
        return list(each.values())

    def says_otherwise(self, step: StoryNode, file: str) -> bool:
        """Whether the line of file, a story test, that the graph gives step says another step (*SaidOtherwise*)."""
        return bool(step.read_path) and any(SaidOtherwise(node).holds(Location(file)) for node in self._practice.reading.in_graph.nodes_at_path(step.read_path))

    def lines_said_otherwise(self, steps: list[StoryNode]) -> list[str]:
        """Each line the graph gives one of steps that says another step (*SaidOtherwise*), in each story test an edit is
        written in now, under its file (``code_told``): each line of the step's scenario there that says those words."""
        lines: dict[str, dict[int, str]] = {}
        for step in steps:
            scenario = next(iter(step.scenarios_edited()), None)
            nodes = self._practice.reading.in_graph.nodes_at_path(step.read_path) if step.read_path and scenario is not None else []
            for format in self.code_formats_written(scenario) if nodes else []:
                for _, place in self.code_places_of(scenario.read_path, format):
                    said = {SaidOtherwise(node).said_in(place.file) for node in nodes} - {""}
                    if said:
                        text = self._session.graph.file_texts.of(Path(self._practice.reading.in_graph.source_root) / place.file) or []
                        written = [each for chain in scenario.steps_written_in_code(format, place.file) for each in chain if each.words in said]
                        lines.setdefault(place.file, {}).update({each.line: text[each.line - 1] for each in written})
        return code_told([(file, sorted(held.items())) for file, held in lines.items()])

    def scenario_blocks_under(self, path: str, format: str) -> list[StoryTestBlock]:
        """The block each scenario the knowledge graph holds directly under the story at path is written as in a story
        test of format, whether or not a scenarios file names the scenario, such as a scenario written only in code."""
        scenarios = [node.path for node in self._practice.reading.in_graph.nodes("Scenario") if node.path.rpartition("/")[0] == path]
        return [block for scenario in dict.fromkeys(scenarios) for block in self.story_test_blocks(scenario, format)]

    def story_names_in(self, format: str) -> StoryNamesInCode:
        """How the story tests of format, a code format, name this map's stories."""
        # How story tests name stories is told by the story map's nodes, whose module imports this one.
        from cdd_guidance.practices.stories.model.story_names_in_code import StoryNamesInCode

        return StoryNamesInCode(self._session.graph, self._practice, format)

    def held_on_map(self, part: StoryNode) -> Node | None:
        """The node the knowledge graph holds of part read from a story map, at the path part's name now gives it under
        its parent (``path_now``); none when the graph holds none there."""
        root = Path(self._practice.reading.in_graph.source_root)
        held = self._practice.reading.in_graph.nodes_at_path(self.path_now(part))
        return next((node for node in held if node.source is not None and is_story_map_file(root / node.source.file)), None)

    def placed_in(self, part: StoryNode, format: str, place: Location) -> None:
        """Have the knowledge graph hold part, just written in a story test of format, written at place there, so its
        later edits find its block (``story_test_blocks``)."""
        for node in self._held_nodes(part):
            held = (node.data.get(WRITTEN_IN_FACT) or {}).get(format)
            if held and held[0] != place.file:
                self._practice.reading.keep_written_again(node, place)
                continue
            node.data[WRITTEN_IN_FACT] = {**(node.data.get(WRITTEN_IN_FACT) or {}), format: [place.file, place.line, place.end_line]}
            node.files_changed()

    def _held_nodes(self, part: StoryNode) -> list[Node]:
        """The knowledge graph's nodes of part: those at the path it was read at, or for a part just added, which was
        read at none, the child at its place among its parent's children of its kind under each node of its parent."""
        edges = self._practice.reading.in_graph.edge_index
        if part.read_path:
            return self._practice.reading.in_graph.nodes_at_path(part.read_path)
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario, Step

        kind = "scenarios" if isinstance(part, Scenario) else ("ands" if part.continuation else "steps") if isinstance(part, Step) else ""
        held = part.parent.holding(part) if part.parent is not None else []
        at = next((number for number, each in enumerate(held) if each is part), None)
        children = [[edge.child for edge in edges.from_parent(kind, parent)] for parent in self._held_nodes(part.parent)] if at is not None and kind else []
        return [each[at] for each in children if at < len(each)]

    def path_now(self, part: StoryNode) -> str:
        """The path the knowledge graph holds part at once an edit renamed it: the kebab case of its name under its
        parent's path."""
        return self._path_under(part.parent.read_path if part.parent is not None else "", part)

    def drawn_again(self, format: str) -> None:
        """Draw the map last shown again in format, a drawing, over the drawing the session keeps beside the file
        (``_drawing_in``), through the practice's formats, keeping what only the drawing held, and the thin slice's
        drawing in format beside it when there is one, as its increments' lanes; each written through the stamp the
        graph keeps of it (*RenderStamps*), so a drawing changed by hand is refused (*FileChangedOutside*)."""
        self._drawn_over(self._drawing_in(format), Format(format), self._model, self._path)
        self.slice_drawn_again(format)

    def first_drawn(self, format: str) -> bool:
        """Draw the map last shown in format, a drawing, when the file is a story map the session keeps no drawing of
        yet, as when its drawing was just chosen, so an edit draws the whole map there (``drawn_again``); whether it
        drew it. Another file, such as a scenarios file, has no drawing of its own to draw."""
        if not is_story_map_file(self._path) or self.draws_in(format):
            return False
        self.drawn_again(format)
        return True

    def slice_drawn_again(self, format: str) -> None:
        """Draw the increments of the map last shown again in format, a drawing, over the thin slice's drawing beside
        the file, when there is one."""
        # The Stories formats import the story map's module, which imports this one.
        from cdd_guidance.practices.stories.stories_formats import ThinSlicedMap

        drawing, file = self._slice_drawing(format), self._slice_path
        if drawing is not None and file is not None:
            self._drawn_over(drawing, Format(format), ThinSlicedMap(self._model), file)

    def slice_renamed(self, format: str, before: DrawnBefore | None, now_path: str) -> None:
        """Draw a rename on the thin slice's drawing in format beside the file, when there is one, from the slice the
        graph now holds: each lane card the drawing drew before the rename (before) paired by the path of the node it
        draws, the renamed node's old path read as now_path, with the id the practice's adapter now gives it, so each
        stays where a person left it (*DrawnAgain* ``renamed``)."""
        drawing = self._slice_drawing(format)
        if drawing is not None and before is not None:
            DrawnAgain(self._session.graph.render_stamps, drawing, Format(format)).renamed(self._practice.formats, self._session.graph, [self._slice_path], before, now_path)

    def slices_drawn_before(self, path: str, operation: str) -> dict[str, DrawnBefore]:
        """What the thin slice's drawing in each drawn format beside the file draws before operation, an edit the graph
        has yet to take of the node at path, by format (*DrawnBefore*), so a removal takes off each lane card it drew before the
        removal for the removed node or a node under it, and a rename pairs each card by the path of its node; none for
        a format with no such drawing."""
        root = Path(self._practice.reading.in_graph.source_root)
        drawings = {format: self._slice_drawing(format) for format in DRAWN_FORMATS}
        graph, kept = self._session.graph, DrawnAgain.before_removal if operation == "remove" else DrawnAgain.before
        return {format: kept(DrawnAgain(graph.render_stamps, drawing, Format(format)), self._practice.formats, graph, self._slice_path, root, path) for format, drawing in drawings.items() if drawing is not None}

    def slice_taken_out(self, format: str, before: DrawnBefore | None) -> None:
        """Take a removal off the thin slice's drawing in format beside the file, when there is one: each lane card it
        drew before the removal (before) for the removed node or a node under it (*DrawnAgain* ``taken_out``); then draw
        its increments again."""
        drawing = self._slice_drawing(format)
        if drawing is not None and before is not None:
            DrawnAgain(self._session.graph.render_stamps, drawing, Format(format)).taken_out(before, [self._slice_path])
        self.slice_drawn_again(format)

    def _slice_drawing(self, format: str) -> Path | None:
        """The drawing in format of the thin slice beside the file, when there is one."""
        path = self._slice_path
        drawing = path.with_suffix(Format(format).extension) if path is not None else None
        return drawing if drawing is not None and long_path(drawing).is_file() else None

    def save_added(self, added: StoryNode, parent: StoryNode) -> StoryMap:
        """Save added, an epic, sub-epic or story the edit put under parent (the map itself for an epic), made on the map
        last shown, by putting in only its heading, through the lines of the node written just
        above it (*OutlineNodeLines* ``heading_put_after``): after the sibling before it and every node under that
        sibling, else after parent's own lines for a first story, or after parent and every node under it for a first
        sub-epic; every other line left as it was. The knowledge graph takes the addition on its nodes (*MovedInGraph*
        ``added_at``) and answers the map as it then holds it. A new node is delivered by no increment and has no scenarios
        file, so neither is written. A scenario added to a story of this map goes in the scenarios file that holds the
        story's scenarios (``_scenarios_file_holding``), else starts the story's own (``_save_first_scenarios_file``). The first epic of a map that holds none goes after every line the map
        holds (``_save_first_epic``). Refused (``_refused_off_own_lines``) when this file is not a markdown outline, or no
        node above it is read from this file."""
        if self.refusal:
            raise StoryMapEditRefused(self._model, "save", self.refusal)
        if added in self._model.increments:
            return self._save_increment_added(added)
        if self._is_scenario_here(added) or self._is_scenario_here(parent):
            return self._save_added_to_scenarios(added, parent)
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Epic, Scenario, Story

        if isinstance(parent, Story) and parent.scenarios == [added] and is_story_map_file(self._path):
            holding = self._scenarios_file_holding(parent)
            if holding is not None:
                return self._scenario_added_on(holding, parent, added)
            return self._save_first_scenarios_file(parent)
        if isinstance(parent, Scenario) and not is_story_map_file(self._path):
            raise StoryMapEditRefused(added, "save", f"the knowledge graph holds no scenario {parent.read_path} read from {self.file} at this moment, as when a read of the file was taking its nodes again; send the edit again")
        if not isinstance(added, (Epic, Story)):
            self._refused_off_own_lines()
        return self._save_added_to_map(added, parent)

    def _save_added_to_map(self, added: StoryNode, parent: StoryNode) -> StoryMap:
        """Put in added's heading, an epic or story, just before the heading of the sibling it was added before
        (``_save_added_before``), else after the lines of the node written just above it on the story map, or, for the
        first epic of a map that holds none, after every line the map holds (``_save_first_epic``); refused
        (``_refused_off_own_lines``) when no node beside or above it is read from this file."""
        siblings = parent.holding(added)
        place = next(at for at, each in enumerate(siblings) if each is added)
        if place + 1 < len(siblings):
            return self._save_added_before(added, siblings[place + 1])
        above = siblings[place - 1] if place else (None if parent is self._model else parent)
        if above is None and is_story_map_file(self._path):
            return self._save_first_epic(added)
        nodes = self._nodes_read_here(above) if above is not None else []
        if not nodes or not is_story_map_file(self._path):
            self._refused_off_own_lines()
        is_sibling, is_epic = above is not parent, added in getattr(parent, "epics", [])
        # The graph's node the added one goes under: the one the node above it is under, as a read records a sibling,
        # else the node above it, its parent.
        under = self._practice.reading.in_graph.edge_index.direct_parent(nodes[0]) if is_sibling else nodes[0]
        put_on: list[int] = []

        def put(lines: OutlineNodeLines, node: Node) -> bool:
            put_on.append(lines.heading_put_after(added, lines.level + (0 if is_sibling else 1), is_sibling or is_epic))
            return True

        return self._save_on_own_lines(LinesEdit(added, nodes, put, lambda in_graph: self._took(added, in_graph.added_at(put_on[0], under)), kind=EditKind.ADDITION))

    def _save_first_epic(self, epic: StoryNode) -> StoryMap:
        """Put in the heading of epic, the first epic of a map that holds none, such as a new map holding only its title,
        after every line the map holds, parted from them by a blank line, and have the knowledge graph take it under the
        practice's own node, as a read records an epic of the map; no node of the map is there to write it after."""
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.outline_node_lines import outline_heading

        texts, put_on = self._session.graph.file_texts, []

        def put() -> bool:
            above = "".join(texts.of(self._path))
            above += "" if not above or above.endswith("\n") else "\n"
            above += "\n" if above.strip() and not above.endswith("\n\n") else ""
            put_on.append(above.count("\n") + 1)
            self._file_rewritten(self._path, f"{above}{outline_heading(epic, 1)}\n")
            return True

        root = self._practice.reading.in_graph.root
        return self._save_on_own_lines(LinesEdit(epic, [], lambda lines, node: True, lambda in_graph: self._took(epic, in_graph.added_at(put_on[0], root)), (self._path, put), kind=EditKind.ADDITION))

    def _save_added_before(self, added: StoryNode, sibling: StoryNode) -> StoryMap:
        """Put in added's heading, an epic or story added before sibling in one edit, just before sibling's heading at
        its level (*OutlineNodeLines* ``heading_put_before``), so the knowledge graph takes it under sibling's parent
        there; refused (``_refused_off_own_lines``) when sibling is not read from this file."""
        nodes = self._nodes_read_here(sibling)
        if not nodes or not is_story_map_file(self._path):
            self._refused_off_own_lines()
        under = self._practice.reading.in_graph.edge_index.direct_parent(nodes[0])
        put_on: list[int] = []

        def put(lines: OutlineNodeLines, node: Node) -> bool:
            put_on.append(lines.heading_put_before(added))
            return True

        return self._save_on_own_lines(LinesEdit(added, nodes, put, lambda in_graph: self._took(added, in_graph.added_at(put_on[0], under)), kind=EditKind.ADDITION))

    def _took(self, added: StoryNode, node: Node | None) -> bool:
        """Whether the knowledge graph took added as node, which then names the path added is read at."""
        if node is None:
            return False
        added.read_path = node.path
        return True

    def _path_under(self, parent: str, added: StoryNode) -> str:
        """The path the knowledge graph will hold added at once its lines are put in under the node at path parent: the
        kebab case of its name, in the folder the Stories schema names for its type (``path: increments``)."""
        schema = self._practice.reading.in_graph.root.schema
        declaring = schema.declaring(added.recorded_type, "path") if schema is not None else None
        folder = declaring.folder if declaring is not None else ""
        local = f"{folder}/{Name(added.name).kebab}" if folder else Name(added.name).kebab
        return "/".join(level for level in (parent, local) if level)

    def save_example_written(self, example: StoryNode, column: str) -> StoryMap:
        """Save the cell of example under column, a field edited or its rename, made on the map last shown, by writing
        that cell over its own in its scenarios file, the example rendered through the markdown adapter (*StoryNode*
        ``rendered_on``), every other cell of its row and every other line left as it was, and having the
        knowledge graph take the example as its row now reads (*MovedInGraph* ``example_written``). Refused
        (``_refused_off_own_lines``) when this file is not a scenarios document or the graph holds no node of the example read from
        it."""
        if self.refusal:
            raise StoryMapEditRefused(self._model, "save", self.refusal)
        nodes = self._nodes_read_here(example) if not is_story_map_file(self._path) else []
        if len(nodes) != 1:
            self._refused_off_own_lines()
        written = {"row": {column: example.row[column]}}
        return self._save_on_own_lines(LinesEdit(example, nodes, lambda lines, node: example.rendered_on(node, None, "example_written", written), lambda in_graph: in_graph.example_written(example.read_path)))

    def save_made_outline(self, scenario: StoryNode) -> StoryMap:
        """Save scenario made a Scenario Outline, made on the map last shown, by rendering it through the markdown
        adapter with its heading saying so (*StoryNode* ``rendered_on``), every other line, its steps' among them, left
        as it was, and having the knowledge graph mark its node an outline (*MovedInGraph* ``made_outline``), so each
        step keeps its node and its path. Refused (``_refused_off_own_lines``) when this file is not a scenarios
        document or the graph holds no node of the scenario read from it."""
        nodes = self._scenario_nodes_here(scenario)
        return self._save_on_own_lines(LinesEdit(scenario, nodes, lambda lines, node: scenario.rendered_on(node, None, "made_outline", {}), lambda in_graph: in_graph.made_outline(scenario.read_path)))

    def save_example_added(self, scenario: StoryNode, example: StoryNode) -> StoryMap:
        """Save example, a row added to scenario's Examples table on the map last shown, by rendering scenario through
        the markdown adapter with the row put in after its last row, or, for its first, under an Examples heading of its
        own (*StoryNode* ``rendered_on``), every other line left as it was, and having the knowledge graph record the
        example under the scenario's node as a read records it (*MovedInGraph* ``example_added``). Refused
        (``_refused_off_own_lines``) when this file is not a scenarios document or the graph holds no node of the
        scenario read from it, or the scenario's table stands under no Examples heading."""
        nodes = self._scenario_nodes_here(scenario)
        self._refuse_table_under_no_heading(scenario)
        added = {"name": example.name, "cells": example.cells()}
        return self._save_on_own_lines(LinesEdit(scenario, nodes, lambda lines, node: scenario.rendered_on(node, None, "example_added", added), lambda in_graph: in_graph.example_added(scenario.read_path, self._practice)))

    def _scenario_nodes_here(self, scenario: StoryNode) -> list[Node]:
        """The knowledge graph's node of scenario read from this file, a scenarios document; refused
        (``_refused_off_own_lines``) when there is none."""
        if self.refusal:
            raise StoryMapEditRefused(self._model, "save", self.refusal)
        nodes = self._nodes_read_here(scenario) if self._is_scenario_here(scenario) else []
        if len(nodes) != 1:
            self._refused_off_own_lines()
        return nodes

    def save_step_said(self, step: StoryNode) -> StoryMap:
        """Save what step now says, made on the map last shown, by rendering its scenario through the markdown adapter
        with the step's line saying it (*StoryNode* ``rendered_on``), every other line left as it was, and having the knowledge
        graph take the step as its lines now read (*MovedInGraph* ``step_read_again``, or ``continuations_read_again`` for
        what is chained onto it). Refused
        (``_refused_off_own_lines``) when the step is not a scenario's, or the graph holds no node of its scenario read from this
        file."""
        said = {"keyword": step.keyword, "text": step.text}
        return self._save_step_lines(step, lambda lines, node, scenario, at: scenario.rendered_on(node, None, "step_said", {**said, "at": at}), True)

    def save_continued(self, continued: StoryNode) -> StoryMap:
        """Save continued, an And or But chained onto a step, made on the map last shown, by rendering its scenario
        through the markdown adapter with continued chained after the step line above it (*StoryNode* ``rendered_on``),
        every other line left as it was, and having the graph take the steps chained onto that step as they now read,
        as ``save_step_said`` saves a step."""
        said = {"keyword": continued.keyword, "text": continued.text}
        return self._save_step_lines(continued, lambda lines, node, scenario, at: scenario.rendered_on(node, None, "continued", {**said, "at": at}), False)

    def _save_step_lines(self, step: StoryNode, write: Callable[[ScenarioNodeLines, Node, StoryNode, int], bool], whole: bool) -> StoryMap:
        """Write step's lines in its scenario's, as write writes them on the lines of the graph's node of its scenario at
        step's place among the scenario's step lines,
        and have the graph read the step it is, or continues, again, whole or only what is chained onto it."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario, Step

        if self.refusal:
            raise StoryMapEditRefused(self._model, "save", self.refusal)
        top = _first_of_chain(step, Step)
        scenario = top.parent
        nodes = self._nodes_read_here(scenario) if isinstance(scenario, Scenario) and self._is_scenario_here(scenario) else []
        if not nodes:
            self._refused_off_own_lines()
        at = _place_among(step, [each for first in scenario.steps for each in (first, *first.ands)])
        place = _place_among(top, scenario.steps)
        return self._save_on_own_lines(LinesEdit(step, nodes, lambda lines, node: write(lines, node, scenario, at), lambda in_graph: (in_graph.step_read_again if whole and step is top else in_graph.continuations_read_again)(scenario.read_path, place, self._practice)))

    def _save_added_to_scenarios(self, added: StoryNode, parent: StoryNode) -> StoryMap:
        """Save a scenario added to a story by putting in its heading just before the story's scenario it was added
        before (*ScenarioNodeLines* ``scenario_put_before``), else after the story's scenario
        before it (``scenario_put_after``), or a step added to a scenario by putting in its line after
        the scenario's last step (``step_put_after_its_steps``), and having the knowledge graph take it on its nodes
        (*MovedInGraph* ``scenario_added``, ``step_added``). A scenario a story test already writes is put in with the
        steps it has there (``_save_taken_from_code``). Refused (``_refused_off_own_lines``) when the graph holds no
        node read from this file to put it after, as for a story's first scenario."""
        siblings = parent.holding(added)
        place = next(at for at, each in enumerate(siblings) if each is added)
        if self._is_scenario_here(parent):
            nodes = self._nodes_read_here(parent)
            put, change = (lambda lines, node: lines.step_put_after_its_steps(added) is None), (lambda in_graph: in_graph.step_added(parent.read_path, place, self._practice))
        elif place + 1 < len(siblings):
            added.read_path = self._path_under(parent.read_path, added)
            nodes = self._nodes_read_here(siblings[place + 1]) if parent.read_path else []
            put, change = (lambda lines, node: lines.scenario_put_before(added) is None), (lambda in_graph: in_graph.scenario_added(added.read_path, parent.read_path, self._practice))
        else:
            added.read_path = self._path_under(parent.read_path, added)
            nodes = self._nodes_read_here(siblings[place - 1]) if place and parent.read_path else []
            tests = self._story_tests_holding(added.read_path)
            if nodes and tests:
                return self._save_taken_from_code(added, nodes[0], tests)
            put, change = (lambda lines, node: lines.scenario_put_after(added) is None), (lambda in_graph: in_graph.scenario_added(added.read_path, parent.read_path, self._practice))
        if not nodes:
            self._refused_off_own_lines()
        return self._save_on_own_lines(LinesEdit(added, nodes, put, change))

    def _save_taken_from_code(self, added: StoryNode, before: Node, tests: list[str]) -> StoryMap:
        """Save added, a scenario that only tests, its story's story tests, write so far, by putting it in after the
        lines of before, the story's scenario above it, with the steps and examples the first of tests gives it, and
        having the knowledge graph read this file and tests again; the tests are left as they are. The file is put back
        when it cannot be read again."""
        root = Path(self._practice.reading.in_graph.source_root)
        written = self._scenario_in(tests[0], added.read_path)
        with self._taking_turns:
            self._refuse_changed_by_hand()
            was = {self._path: "".join(self._session.graph.file_texts.of(self._path))}
            try:
                self._lines_of(before).scenario_put_after(written)
                self._session.session_graph.read_again([self._path, *(root / test for test in tests)])
            except BaseException:
                self._put_back(was)
                raise
        return self.shown()

    def _story_tests_holding(self, path: str) -> list[str]:
        """Each story test in code the knowledge graph read a scenario at path from, as the graph names it."""
        held = self._practice.reading.in_graph.nodes_at_path(path)
        return list(dict.fromkeys(node.source_file for node in held if Format.from_extension(Path(node.source_file).suffix).is_code))

    def _scenario_in(self, test: str, path: str) -> StoryNode:
        """The scenario at path as test, a story test of the project, writes it."""
        root = Path(self._practice.reading.in_graph.source_root)
        return OpenedStoryMap(root / test, self._session).shown().part_with(path)

    def _scenario_added_on(self, holding: OpenedStoryMap, story: StoryNode, added: StoryNode) -> StoryMap:
        """Save added, a scenario added to story through this story map, in holding, the scenarios file that holds
        story's scenarios, as an edit of that file's own story node, then answer this map as the graph then holds
        it."""
        holding.shown().part_with(story.read_path).new_scenario(added.name)
        return self.shown()

    def _save_first_scenarios_file(self, story: StoryNode) -> StoryMap:
        """Save the first scenario of story, a story of this map no scenarios file holds, by writing its scenarios file in
        the story's own folder under story_tests (``{epic}/{sub-epic}/{story}/{story_snake}_story.test.md``), under the
        scenarios template's front matter (``scenarios_front_matter``), so it reads by itself as a scenarios file before
        its scenario has a step, and having the knowledge graph read that one file; a scenario a story test already writes has
        the steps it has there. The story's heading on the map is then led to the new file (``_heading_led_to_its_file``),
        every other line of the map as it was. Refused (``_refused_off_own_lines``) when a
        file is already there, since it holds what the graph did not read as this story's."""
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStory

        file = self._session.paths.path_named(self.story_file_of(story.name, story.parent))
        if file.exists():
            self._refused_off_own_lines()
        path = self._path_under(story.read_path, story.scenarios[0])
        tests = self._story_tests_holding(path)
        if tests:
            story.scenarios = [self._scenario_in(tests[0], path)]
        written = MarkdownStory.copy_of(story)
        written.front_matter = written.front_matter or scenarios_front_matter()
        with self._taking_turns:
            self._session.graph.file_texts.write_now(file, written.scenarios_text())
            try:
                root = Path(self._practice.reading.in_graph.source_root)
                self._session.session_graph.read_again([file, *(root / test for test in tests)])
            except Exception:
                self._session.graph.file_texts.take_away(file)
                raise
        self.shown()
        return self._heading_led_to_its_file(story)

    def _heading_led_to_its_file(self, story: StoryNode) -> StoryMap:
        """Lead story's heading on each story map that writes it to the scenarios file the knowledge graph holds for it,
        a link to a file no longer there taken off (*OutlinedNode* ``LINKED_TO_ITS_FILE``), every other line as it was,
        and answer the map as the graph then holds it: the rule that a story map links each story to its scenarios file
        held only after a write of the whole map, so a story given its first scenario by a node tool stayed unlinked
        (card decd803e8553). The map as shown when no map writes the story on its own lines."""
        # The markdown story map's module imports this one.
        from cdd_guidance.practices.stories.model.markdown.nodes import LINKED_TO_ITS_FILE

        root = Path(self._practice.reading.in_graph.source_root)
        nodes = [node for node in self._nodes_on_own_lines(story) if is_story_map_file(root / node.source.file)]
        if not nodes:
            return self.shown()
        return self._save_on_own_lines(LinesEdit(story, nodes, lambda lines, node: story.rendered_on(node, None, LINKED_TO_ITS_FILE, {}), lambda in_graph: True))

    def story_file_of(self, name: str, parent: StoryNode) -> str:
        """The scenarios file a story called name under parent has, as a path from the project: its own folder under
        story_tests (``{epic}/{sub-epic}/{story}/{story_snake}_story.test.md``). Opened on a scenarios file, the
        story_tests folder is the one that file sits in."""
        story_tests = next((folder for folder in self._path.parents if folder.name == STORY_TESTS_FOLDER), self._story_tests_place)
        return self._session.paths.named_by_tools(story_tests / parent.read_path / Name(name).kebab / f"{Name(name).snake}{STORY_FILE_SUFFIXES[0]}")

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
            raise StoryMapEditRefused(self._model, "save", self.refusal)
        with self._taking_turns:
            self._refuse_changed_by_hand()
            if not self.keeps_increments:
                self._refused_off_own_lines()
            taken = self._as_read(self._model)
            if taken.slicing is None:
                self._refused_off_own_lines()
            self._write_slice(taken)
            return self._model

    def _write_slice(self, taken: StoryMap) -> None:
        """Write the thin slice of taken, merged into it as it is now, and have
        the knowledge graph read them; put back what was written when the map read then does not hold the map edited."""
        changes = NodeChanges(self._parts_shown, self._model)
        changes.made_on_increments(self._model)
        path = taken.slicing.path
        written = FilesWritten(self._session.graph.file_texts)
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

        increments = self._model.increments
        nodes = self._increment_nodes(increments[-2]) if len(increments) > 1 and increments[-1] is added else []
        if not nodes:
            return self.save_sliced()
        added.read_path = self._path_under("", added)
        texts, slice_file = self._session.graph.file_texts, self._named_in_graph(self._slice_path)

        def put() -> bool:
            IncrementNodeLines(nodes[0], texts).increment_put_after(added.name)
            return True

        return self._save_on_own_lines(LinesEdit(added, [], lambda lines, node: True, lambda in_graph: in_graph.increment_added(added.read_path, slice_file, self._practice), (self._slice_path, put)))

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

    def _save_delivery(self, story: StoryNode, increment: Increment, edit: Callable[[DeliveredLines], str | None]) -> StoryMap:
        """Write the thin slice as edit writes its lines (``_slice_written``) and have the knowledge graph relate story
        to increment as it now delivers it, or not, on the nodes it holds (*MovedInGraph* ``delivered``); refused,
        putting it back, when the map it then shows does not read back as edited. Refused (``_refused_off_own_lines``)
        when the file keeps no thin slice or the graph holds no node of the story or the increment."""
        if self.refusal:
            raise StoryMapEditRefused(self._model, "save", self.refusal)
        slice_written = self._slice_written(edit)
        increments = self._increment_nodes(increment)
        story_node = self._practice.reading.in_graph.node_at_path(story.read_path) if story.read_path else None
        if slice_written is None or not increments or story_node is None:
            self._refused_off_own_lines()
        delivers = any(each is story for each in increment.stories)
        return self._save_on_own_lines(LinesEdit(story, [], lambda lines, node: True, lambda in_graph: in_graph.delivered(story_node, increments[0], delivers), slice_written))

    def _slice_now(self) -> str | None:
        """The text of the thin slice beside the file now; none when it has none."""
        found = StoryMapFiles(self._path.parent).thin_slicing()
        return text_at(found) if found is not None and long_path(found).is_file() else None

    def _slice_merged(self, path: Path, sliced: str) -> str:
        """The thin slice at path once the edit is written: sliced, when the file still holds the text the map was shown
        with; else the lines the edit changed merged into the file as another call left it (*MergedLineEdits*), so
        neither edit is lost. Refused when both changed the same lines."""
        now = text_at(path) if long_path(path).is_file() else ""
        if self._shown_slice is None or now == self._shown_slice:
            return sliced
        merged = MergedLineEdits(self._shown_slice, sliced).applied_to(now)
        if merged is None:
            raise StoryMapEditRefused(self._model, "save", f"another edit changed {path.name} where this edit changes it: show the map again and repeat the edit")
        return merged

    def shown(self, call: ToolCall | None = None) -> StoryMap:
        """The map as the session's knowledge graph holds its file (*GraphStoryMap*), the graph loaded first when it is
        not yet, for call, the tool's call that opened it, so a chat's first load builds in a worker process and its
        log line names the chat: what the Story UI shows every two seconds, and what its tools edit and save. A loaded
        graph reads no file for it: an edit changes the graph as it writes its lines, and a hand edit is told to the
        chat when an edit meets it, never read over in silence. Showing edits nothing, so it makes none of the links
        Stories owes (*LinksOwed*): the map shows epics, stories, their files and screens, none of the links a read of
        code leaves owed, and made on the show's call they read Stories and BDD again behind each file the count of the
        rules read (card bdf717056bba)."""
        self._session.session_graph.current_of(self._practice.key, [self._path, *map_files_beside(self._path)], call, linked=False)
        with self.graph.reads.unchanging(None):
            return self._shown if self._still_as_kept else self._made_from_graph()

    @property
    def file_version(self) -> str:
        """The version of the map's file as it is now (``FileText.version``, as the session's read_file answers it), which
        a page showing the map whole sends with its wait for the graph's edits (``Session.graph_changes_after``), so it
        is told once a hand changes the file; empty when the file is not there."""
        return self._session.session_files.read(self.file).version

    def shown_with_hand_edits(self) -> StoryMap:
        """The map as shown, its file and the drawings and thin slice beside it first read again when a hand changed them
        since the graph read them (``GraphReads.read_changed_by_hand``), so a person who edits the map by hand sees the
        edit the next time it is shown. An edit's own load reads no file this way: it takes the hand edit as it writes.
        The map shown is kept for the next call while the graph has changed in nothing since (*MapsKeptAfterEdits*),
        since showing it edits nothing: the Story editor shows the map before each edit, and the edit then made the map
        from the graph again, 0.1 s of a story's rename (card 1c8992500983), and each read of the map by its file made it
        again (card f630740e1c89)."""
        if self.graph.reads.read_changed_by_hand([self._path, *map_files_beside(self._path)]):
            self._made_from_graph()
        self._kept_once_shown()
        return self._model

    def kept_again(self) -> None:
        """Keep the map an edit saved for the next call again, once a call that only reads it took it, while the graph
        has changed in nothing since (*MapsKeptAfterEdits*); nothing for a map no edit kept."""
        if self._still_as_kept:
            MAPS_KEPT_AFTER_EDITS.keep(self, self._session)

    def _kept_once_shown(self) -> None:
        """Keep the map a read showed for the next call that opens the file, while the graph has changed in nothing
        since it was shown (*MapsKeptAfterEdits*), whether an edit saved it or the read made it: a story map read by its
        file (``StoryMap.show``) made the map from the graph again on every read, listing every story's folder, when no
        edit came between (card f630740e1c89). Nothing is kept for a map changed since it was shown, or once the graph
        changed."""
        if self._shown is not None and self._model is self._shown and self._held_as_shown:
            self._kept_for_next_call(self._model)

    def keep_held_still(self) -> None:
        """Keep the map last shown as the model a render of its file draws while the graph is held still (*HeldStill*
        ``keep``), when the graph took no edit since it was shown, so the drawings' renders before an edit draw it rather
        than make the map from the graph again; nothing otherwise, as for a map not yet shown."""
        # The Stories formats import the story map's module, which imports this one.
        from cdd_guidance.practices.stories.stories_formats import drawn_key

        if self._shown is not None and self._model is self._shown and self._held_as_shown:
            HeldStill.keep(drawn_key([self._path]), self._shown)

    @property
    def _held_as_shown(self) -> bool:
        """Whether the session's graph has changed in nothing since the map was last shown: its change log holds the same
        last change and it counted no change."""
        return self.shown_at == self.graph.changes.last_position and self._shown_revision == self.graph.build.revision

    @property
    def _still_as_kept(self) -> bool:
        """Whether the map last kept here is still the graph's: this opened map was kept after an edit saved it or a read
        showed it (*MapsKeptAfterEdits*), the map is the one shown then, and the graph has changed in nothing since."""
        return self._kept_for_next and self._shown is not None and self._model is self._shown and self._held_as_shown

    def _shown_as_held(self) -> StoryMap:
        """The map as the session's knowledge graph holds its file now, once an edit saved it, without making the graph
        current first: what an edit just made on the graph reads back as, since the graph took the edit in place. It is
        kept for the next call that opens the file (*MapsKeptAfterEdits*)."""
        return self._kept_for_next_call(self._made_from_graph())

    def _kept_for_next_call(self, shown: StoryMap) -> StoryMap:
        """shown, the map an edit saved or a read showed, kept for the next call that opens the file
        (*MapsKeptAfterEdits*); not kept when the edit's answer says what it took out (``text_taken``), which the next
        answer would say again."""
        if self.text_taken:
            return shown
        self._kept_for_next = True
        MAPS_KEPT_AFTER_EDITS.keep(self, self._session)
        return shown

    def _shown_after(self, edit: LinesEdit) -> StoryMap:
        """The map the graph holds once it took edit: for a story given another actor or kind, a story or an epic renamed,
        added to or removed from a story map, or moved among those beside it, the map edited, whose part renamed or added takes its path and links from the graph
        (``GraphStoryMap.take_now``), every other part being as the graph holds it already; else the map made from the
        graph again (``_shown_as_held``), as it is when another part's path ends as the old or new one of a part edited
        does, whose heading's anchor a file may number by how many are named alike."""
        if edit.kind is None or self._model is not self._shown or not is_story_map_file(self._path):
            return self._shown_as_held()
        with self.graph.reads.unchanging([self._practice.key]):
            return self._kept_for_next_call(self._showing(self._model)) if self._takes_in_place(edit) else self._shown_as_held()

    def _taken_in_batch(self, edit: LinesEdit, edited: StoryMap) -> StoryMap:
        """The map a batch's edit but its last stands for: the map edited, kept for the next edit of the batch when the
        graph takes the edit on it in place (``_takes_in_place``), so that edit's load does not make the map from the
        graph again. Each edit of a batch of 26 story renames on a map of 640 stories made it again, 3 of the batch's
        6.6 s (card 33c0429ed024)."""
        if edit.kind is None or self._model is not self._shown or not is_story_map_file(self._path):
            return edited
        with self.graph.reads.unchanging([self._practice.key]):
            return self._kept_for_next_call(self._showing(self._model)) if self._takes_in_place(edit) else edited

    def _takes_in_place(self, edit: LinesEdit) -> bool:
        """Whether the map last shown, with edit made on it, is the one the graph now holds, the part renamed or added
        having taken its path and links from its node (``_shown_after``)."""
        # The story map's module imports this one, so the map made from the graph is imported when it is shown.
        from cdd_guidance.practices.stories.model.graph_story_map import GraphStoryMap, with_parts

        part, in_graph = edit.part, GraphStoryMap(self._practice.reading.story_tree, [self._path], self._session.checkout.root)
        if edit.kind is EditKind.MOVE:
            in_graph.take_places(self._model)
            return True
        if edit.kind is EditKind.REMOVAL:
            if not self._no_other_ends_as({each.read_path for each in with_parts(part)}, part):
                return False
            in_graph.take_places(self._model)
            return True
        held = self._practice.reading.in_graph.nodes_at_path(part.read_path) if edit.kind is EditKind.ADDITION else edit.nodes
        node = next((each for each in held if each.source.file == self._file_in_graph), None)
        if node is None or not self._no_other_ends_as({part.read_path, node.path}, part):
            return False
        taken = in_graph.take_now(part, node)
        if taken and edit.kind is EditKind.ADDITION:
            in_graph.take_places(self._model)
        return taken

    def _no_other_ends_as(self, paths: set[str], edited: StoryNode) -> bool:
        """Whether no part of the map but edited has a path whose last part is the last of one of paths."""
        ends = {path.rsplit("/", 1)[-1] for path in paths if path}
        return not any(part is not edited and part.read_path.rsplit("/", 1)[-1] in ends for part in self._model.written_parts)

    def _made_from_graph(self) -> StoryMap:
        """The map as the session's knowledge graph holds its file now, made from its nodes, without making the graph
        current first."""
        # The story map's module imports this one, so the map made from the graph is imported when it is shown.
        from cdd_guidance.practices.stories.model.graph_story_map import GraphStoryMap

        with self.graph.reads.unchanging([self._practice.key]):
            return self._showing(GraphStoryMap(self._practice.reading.story_tree, [self._path], self._session.checkout.root).story_map())

    def _showing(self, shown: StoryMap) -> StoryMap:
        """shown, as the map the session's knowledge graph holds its file as now, taken as the map last shown, which the
        next edit is made on and compared with."""
        with self.graph.reads.unchanging([self._practice.key]):
            shown.opened = self
            self._model = shown
            self._shown = shown
            self.shown_at = self.graph.changes.last_position
            self._shown_revision = self.graph.build.revision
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
        held = self._practice.reading.in_graph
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
        return self._practice.story_files(self._session.checkout.root)

    def _as_read(self, edited: StoryMap) -> StoryMap:
        """edited, as the map its format reads the file as says it once edited (*StoryMapAsRead*)."""
        # The map as read imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.story_map_as_read import StoryMapAsRead

        return StoryMapAsRead(self._practice.reading.maps_as_read.of(self._path, self._session.checkout.root)).take(edited)

    def _refuse_unless_read_back(self) -> None:
        """Refuse the edit when the session's knowledge graph does not read the file, once written, as holding the
        nodes of the map edited for it."""
        edited = self._model
        read, kept = self._nodes_held(self._made_from_graph()), self._nodes_held(edited)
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
    # No file, so no version of one a page could follow.
    file_version = ""
    # Shown from no session's graph, so at no position of a change log.
    shown_at = 0
    refusal = "it was opened from no file"
    text_left = ""
    scenarios_left = ""
    code_taken = ""
    code_left = ""
    text_taken = ""
    keeps_increments = False

    def __init__(self, story_map: StoryMap) -> None:
        self._model = story_map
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
    def fidelities(self) -> list[FidelityGuidance]:
        """No fidelity writes a map opened from no file, so its nodes name no practice."""
        return []

    @property
    def in_scope(self) -> set[str]:
        return set()

    def shown(self) -> StoryMap:
        return self._model

    def shown_with_hand_edits(self) -> StoryMap:
        """A map opened from no file has no file a hand could change: it is shown as it is."""
        return self._model

    def keep_held_still(self) -> None:
        """A map opened from no file was made from no graph, so no render of the graph draws it: nothing is kept."""

    def saved_and_told(self, save: Callable[[], StoryMap], edited: Sequence[StoryNode]) -> StoryMap:
        """No graph reads a map opened from no file, so no practice links its scenarios: it is saved, or refused, as save
        says."""
        return save()

    def story_tests_not_chosen(self, owner: StoryNode) -> list[tuple[str, str]]:
        """No graph reads a map opened from no file, so it holds no story test of owner."""
        return []

    def tests_not_chosen_told(self, saved: StoryMap, owner: StoryNode, left: list[tuple[str, str]], edit: str) -> StoryMap:
        return saved

    def save_moved(self, moved: StoryNode, before: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_heading_changed(self, story: StoryNode, operation: str, arguments: dict[str, str]) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_moved_under(self, moved: StoryNode, parent: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_story_tests_moved(self, part: StoryNode, old_path: str) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def refused_story_tests_move(self, part: StoryNode, old_path: str) -> None:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_removed(self, removed: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_sliced(self) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_added(self, added: StoryNode, parent: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_delivered(self, story: StoryNode, increment: Increment) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_undelivered(self, story: StoryNode, increment: Increment) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_example_written(self, example: StoryNode, column: str) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_made_outline(self, scenario: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_example_added(self, scenario: StoryNode, example: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_step_said(self, step: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_continued(self, continued: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_section(self, owner: StoryNode, change: Callable) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def refused_section_change(self, owner: StoryNode, change: Callable) -> None:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def refused_scenarios_move(self, story: StoryNode, file: str) -> None:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_notes(self, story: StoryNode, notes: str) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_estimated(self, epic: StoryNode) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_front_matter(self, story: StoryNode, front_matter: str) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_retires(self, increment: Increment, taken_out: StoryNode | None, put_in: StoryNode | None) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def save_stories_ordered(self, increment: Increment) -> StoryMap:
        raise StoryMapEditRefused(self._model, "save", self.refusal)

    def grounds_of(self, owner: StoryNode) -> list[StoryNode]:
        return list(owner.backgrounds)


def _files_under(folder: Path) -> list[Path]:
    """Every file in folder and the folders under it; none when there is no such folder."""
    there = long_path(folder)
    return [folder / file.relative_to(there) for file in sorted(there.rglob("*")) if file.is_file()] if there.is_dir() else []


def _holds_place_of(part: StoryNode, file: Path) -> bool:
    """Whether file, in part's own folder, holds part's own place: a kind that declares the shapes code writes it in,
    an epic or a sub-epic, only where file writes one of them (``Epic.code_shapes``, such as a story test's
    ``# Epic:`` line), whatever name it writes; a story in every file of its own folder, its scenarios file and its
    story tests. Never by part's name, so a file that names it only in prose is left out."""
    return not part.code_shapes or writes_a_shape(searched_text(file), part.code_shapes)


class StepMove(NamedTuple):
    """A step moved before another: the node the step is held at, the step it goes before, and the node that step is
    held at."""

    node: Node
    before: StoryNode
    other: Node


def _first_and_last(block: NodeLines) -> tuple[int, int]:
    """The first and last line of the file block, a story's block in a story test, is written on."""
    at = block.location_of(0, len(block.text) - 1)
    return at.line, at.end_line


def _code_suffix(name: str) -> str:
    """What a story test's file name ends with after the story's name in snake case, ``_story.test.py``, as name, a
    story test's file name, ends."""
    at = name.find("_story.")
    return name[at:] if at >= 0 else name[name.find("."):]
