"""How Stories takes part in the graph: it reads the story tests (or, when there are none, the story maps) into a
story model, which writes itself onto the graph, then links each step to the operations it calls and each example to
the classes and properties it shows."""

from __future__ import annotations

import os
import re
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterable

from harness.agent_tools.progress import report_progress
from harness.annotations.name import Name
from harness.graph.change_log import FormerPaths
from harness.graph.file_lines import long_path, text_at
from harness.graph.skipped_folders import scanned_files
from harness.graph.location import Location
from harness.graph.node_links import JoinedLinks
from harness.graph.names_in_text import NameInText
from harness.graph.node_creation import NodeCreation
from harness.graph.practice_reading import PracticeReading, files_read_under
from harness.graph.earlier_reads import EarlierReads
from harness.graph.realization_documents import is_realization_document
from harness.graph.saved_graph import WRITTEN_IN_FACT
from harness.markdown.format import Format
from harness.process.whole_path import whole_path
from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

from cdd_guidance.practices.stories.model.graph_story_map import GraphStoryMap
from cdd_guidance.practices.clean_engineering.model import CONSTRUCTOR_NAMES
from cdd_guidance.practices.clean_engineering.reading.code_file import CodeSpan, SpanReach
from cdd_guidance.practices.clean_engineering.reading.kept_reads import text_digest
from cdd_guidance.practices.clean_engineering.reading.relinked_files import ANSWERING_FACTS, keep_looked_up_unreached
from cdd_guidance.practices.stories.model.map_read_alone import MapReadAlone, MapsParsed
from cdd_guidance.practices.stories.model.maps_as_read import MapsAsRead
from cdd_guidance.practices.stories.model.moved_in_graph import FileAsItReads, StoryPartsAsRead
from cdd_guidance.practices.stories.model.markdown.thin_slice import ThinSlice
from cdd_guidance.practices.stories.model.story_recording import StorySource
from cdd_guidance.practices.stories.model.example_links import ExampleReferences
from cdd_guidance.practices.stories.model.modelled_areas import ExampleObservations, ModelledAreas
from cdd_guidance.practices.stories.model.script_story_map import ScriptStoryMap
from cdd_guidance.practices.stories.model.story_map import CODE_FILE_FACT, HEADED_IN_FACT, CellLinks
from cdd_guidance.practices.stories.model.story_node_types import StoryNodeTypes
from cdd_guidance.practices.stories.model.story_recording import imported_modules_of
from cdd_guidance.practices.stories.model.holder_invokes import HolderInvokes
from cdd_guidance.practices.stories.model.realization_links import RealizationLinks
from cdd_guidance.practices.stories.model.relinked_steps import RelinkedSteps
from cdd_guidance.practices.stories.model.stories_read_again import StoriesReadAgain
from cdd_guidance.practices.stories.model.story_files_behind import StoryFilesBehind
from cdd_guidance.practices.stories.model.story_tests_off_the_map import StoryTestsOffTheMap, story_names_in
from cdd_guidance.practices.stories.model.story_part_files import MAP_TYPES, files_read_from
from cdd_guidance.practices.stories.model.step_links_before import CALLS_REACH_FACT, LINK_READ_FACT, StepLinksBefore
from cdd_guidance.practices.stories.model.step_lines import StepLines, is_markdown
from cdd_guidance.practices.stories.model.scenario_realizations import ScenarioRealizations
from cdd_guidance.practices.stories.model.term_links import ModelLinks, TermLinks, documents_linked_in
from cdd_guidance.practices.stories.model.test_runs import TEST_RUN_TYPES, TestRuns
from cdd_guidance.practices.stories.model.story_tree import EXAMPLE_TYPE, STEP_TYPES, StoryTree
from cdd_guidance.practices.stories.model.story_map_files import STORY_FILE_SUFFIXES, STORY_GRAPH_FILE, STORY_MAP_SUFFIXES, THIN_SLICING_FILES, StoryMapFiles, is_story_map_file, may_hold_scenarios

# The thin slices' names without their suffix, so a thin slice drawn in any format is told by its name.
_THIN_SLICE_STEMS = frozenset(Path(name).stem for name in THIN_SLICING_FILES)

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.load_scope import LoadScope

    from cdd_guidance.practices.clean_engineering.reading.code_file import CodeFile
    from cdd_guidance.practices.stories.model.story_map import StoryMap
    from harness.guidance.practice_formats import OnFile
    from cdd_guidance.practices.stories.model.project_story_files import ProjectStoryFiles

_MEMBER_CALL = re.compile(r"\.([\w$]+)\s*\(")
# A call by name alone, with no object before it: `seed_ticket(world)`, not `board.reread()` or `def seed_ticket(`.
_FUNCTION_CALL = re.compile(r"(?<![\w$.])(?<!def )(?<!function )([A-Za-z_$][\w$]*)\s*\(")
# An examples module a story test imports its seeds and fixtures from, such as ticket_story_examples.py or
# customers-examples.ts: test code, which a step never invokes.
_EXAMPLES_MODULE_FILE = re.compile(r"examples\.\w+$")
# The module an examples file is imported as, its path without an extension: ./examples/account-credentials.examples.
_EXAMPLES_MODULE = re.compile(r"examples$")
# What a step's calls reach (its calls_reach fact): nothing, only the story test's own code, the code it tests, or code
# the graph has not read.
CALLS_REACH_NONE = "none"
CALLS_REACH_TEST = "test"
CALLS_REACH_TESTED = "tested"
CALLS_REACH_UNREAD = "unread"
# A story map's epic is recorded as an Epic, or as a SubEpic under another epic; a map built on a graph without being
# recorded calls every epic an Epic.
# Where a project with no story map keeps the story tests that are its map: its `tests` folder. A project with a story
# map keeps them in `story_tests` beside it, where the map's stories take their scenarios from them.
_MAP_LESS_TESTS_FOLDER = "tests"


# A step body that does nothing: none, a pass, or an ellipsis. A story whose steps all have such bodies is not tested yet.
_NO_BODY = re.compile(r"^(?:pass|\.\.\.)?$")


class StoriesReading(PracticeReading):
    """How Stories takes part in the graph: it reads the story tests under its root, through the TypeScript or
    JavaScript format Stories holds, or the story maps there when there are none, with edited files only what they
    touch; writes the story map onto its graph; links each Then to the examples it observes
    (*ExampleObservations*), each step to the
    Clean Engineering operations it calls and each example to the classes and properties it shows, and each step to
    the DDD class each of its linked domain terms names (*TermLinks*), and each step with a realization to the model
    operations it names (*RealizationLinks*), so it reads after Clean Engineering and DDD;
    and says which areas of the map a model is written for (*ModelledAreas*), where alone a Then must observe an
    Example."""

    # The writers the Stories schema's ``written:`` blocks name: a step's and an example's links to the classes of a model
    # document, an example's cells' links to other examples, and the stories an increment retires.
    link_writers = (ModelLinks, CellLinks, JoinedLinks)

    reads_after = (CleanEngineering, Ddd)
    # Read again only because Clean Engineering or DDD was, it links again only the steps and examples that reached a
    # node that came or went (*RelinkedSteps*), and reads of the rest only which nodes they hold and the class that owns
    # each operation a realization names, and the class each member answers, which a step's call chained after it reaches
    # (card 155125af8de0).
    reads_of_earlier = {CleanEngineering: EarlierReads(facts=frozenset({"owner", *ANSWERING_FACTS})), Ddd: EarlierReads()}
    source_ordered_types = frozenset({"Background", "Scenario", "Step", "Story"})
    on_demand_types = TEST_RUN_TYPES
    facts_naming_lines = (WRITTEN_IN_FACT, HEADED_IN_FACT)
    types = StoryNodeTypes()
    # The scenario realizations beside the files one read read and the scenarios they head, found once for each read and
    # let go of whole by the next (*ScenarioRealizations*).
    _scenario_realizations: ScenarioRealizations | None = None

    def parts_as_read(self, file: str) -> StoryPartsAsRead:
        """file, a Stories file, as it reads now, once an edit put a new epic or story's lines in it
        (*StoryPartsAsRead*)."""
        return StoryPartsAsRead(FileAsItReads(self.in_graph, file), self.practice)

    def former_paths(self) -> FormerPaths | None:
        """The paths the Stories nodes held before the renames and moves the graph's change log keeps (*FormerPaths*);
        none before a graph holds the practice."""
        return self.graph.changes.former_paths_now(self.practice.key) if self.graph is not None else None

    # The files a read of a story map with the scope it read in takes its stories from (``_with_the_maps_story_files``).
    _map_read: tuple[LoadScope, list[Path]] | None = None
    # The folder the nodes name their files from, and the files they were read from (``_files_held``).
    _held: tuple[Path, frozenset[Path]] | None = None
    # The scope of a refresh that reads the story maps by themselves, with what it reads (``refresh_begins``).
    _map_alone: tuple[LoadScope, MapReadAlone] | None = None
    # The scope of the refresh under way, with what each step it drops reached in the code (``refresh_begins``).
    _links_before: tuple[LoadScope, StepLinksBefore] | None = None
    # The epics and sub-epics of the story map that hold a story off the map the refresh under way drops, each with its
    # path (``refresh_begins``).
    _counted_again: list[tuple[str, Node]] = []
    # The scope of the refresh under way, with the examples its files' scenarios use that sit in a file it keeps, such
    # as an examples module (``StoriesReadAgain.examples_placed_apart``).
    _placed_apart: tuple[LoadScope, list[Node]] | None = None
    # The scope of a refresh whose files Stories takes nothing from, which only links again (``refresh_begins``).
    _links_alone: LoadScope | None = None
    # The kinds of edge from a node of the story map to a node of a story file: a refresh of the map alone leads each
    # from the node read again under the same identity (``carries_edges``), so no story file is read or linked again.
    linked_from_child_kinds = frozenset({"scenarios", "examples", "background", "invokes", "shownOn", "uses", "decomposedInto", "delivers", "retires"})
    rule_types = {
        "SubEpic": ("Epic", "StoryNode"),
        "Epic": ("StoryNode",),
        "Story": ("StoryNode",),
        "Given": ("Step",),
        "When": ("Step",),
        "Then": ("Step",),
    }
    """A step is recorded as the Given, When, or Then it is, while the schema keeps every step's rules on Step (its
    given, when, and then types are each a Step), so each carries Step's rules; its check says which kind it judges."""

    def refresh_begins(self, files: list[Path]) -> None:
        """Note what each step read from files reached in the code (*StepLinksBefore*), which a step read again just as
        it was takes back; the examples the files' scenarios use that sit in a file the refresh keeps, which the read
        takes back by their identity (``StoriesReadAgain.examples_placed_apart``); and whether the refresh of files reads the story maps among them by themselves
        (``reads_map_first``), of the files Stories takes something from (``_taken_from``), and if so those maps, the nodes of them the refresh
        keeps and what the story files gave the others (*MapReadAlone*)."""
        read_from = self.in_graph.loading.from_root(files)
        steps = [node for node in self.in_graph.naming_lines_where(read_from.__contains__) if node.type in STEP_TYPES and node.source.file in read_from]
        self._links_before = (self.graph.scope, StepLinksBefore(steps))
        self._map_alone = None
        again = StoriesReadAgain(self)
        self._placed_apart = (self.graph.scope, again.examples_placed_apart(files))
        self._counted_again = [(epic.path, epic) for epic in again.epics_counted_again(files)]
        # A file Stories takes nothing from, such as code no story file was read from, leaves the map read alone: read
        # with every story file for it, a map refreshed with one code file took 15 s against 1.2 s (card f872a04f3ef5).
        held = self._files_held()
        taken = self._taken_from(files, held)
        # Files Stories takes nothing from, such as code no story file was read from, change only what its steps and
        # examples reach: an ooad-class.new_member that opened code read every story file again to link them, 9 s of
        # its 10 s on this repository (card 6016e7e26b03).
        self._links_alone = self.graph.scope if held and not taken else None
        if again.reads_map_first(taken):
            self._map_alone = (self.graph.scope, MapReadAlone(self, again, taken))

    def nodes_kept(self, files: list[Path]) -> list[Node]:
        """The nodes of the story maps that a refresh reading the maps by themselves keeps, each written on the map as it
        was."""
        return self._map_alone[1].nodes_kept if self.carries_edges else []

    def refresh_ends(self) -> None:
        """Let go of the maps the refresh parsed and the nodes it noted as it began."""
        self._map_alone = None
        self._links_alone = None
        self._counted_again = []
        self.maps_parsed.forget()

    @cached_property
    def maps_parsed(self) -> MapsParsed:
        """The story maps the refresh under way asks for, each parsed once."""
        return MapsParsed(self)

    @property
    def carries_edges(self) -> bool:
        """Whether the refresh under way reads the story maps by themselves, before the files of the stories they place
        anew: each edge from a node of a map to a node of a story file it keeps is then led from the node read again
        under the same identity."""
        return self._map_alone is not None and self.graph is not None and self._map_alone[0] is self.graph.scope

    def read_on_demand(self, node_type: str) -> None:
        """Read the stories' test runs and their results (``TestRuns``), only ever when asked for."""
        if node_type in TEST_RUN_TYPES:
            TestRuns(self).read()

    def steps(self) -> list[Node]:
        """Every step its graph holds, a Given, When, or Then, each with the operations it invokes and the examples it
        observes."""
        return [node for node in self.in_graph.nodes() if node.type in STEP_TYPES]

    def is_used_from_elsewhere(self, node: Node) -> bool:
        """An example is: a scenario uses it from where the story declares it, such as the examples module a story test
        imports its fixtures from or the Examples table of a markdown story."""
        return node.type == EXAMPLE_TYPE

    def lines_moved(self, node: Node, file: str, line_after: Callable[[int], int]) -> None:
        """Move each heading node is written under in file (``headings_of``) as line_after moves a line, so a second
        edit in the session finds the heading where the first left it."""
        headings = node.get_fact(HEADED_IN_FACT) if node.has_fact(HEADED_IN_FACT) else None
        if headings and any(held == file for held, _line in headings):
            node.set_fact(HEADED_IN_FACT, [[held, line_after(line) if held == file else line] for held, line in headings])

    def headings_of(self, node: Node) -> list[Location]:
        """The headings a story or an epic is written under in scenarios files other than the one it was read from (its
        own HEADED_IN_FACT, never one of the story above it): a story's ``Story:`` heading in markdown or its story call
        in a story test in code, a sub-epic's ``Sub-epic:`` heading, each one line."""
        return self._headed_at(node) if node.type in MAP_TYPES else []

    def written_again_at(self, node: Node, format: str) -> list[Location]:
        """The places a scenario or a step is written at in story tests of format, a code format, besides the one the
        graph places it at there (``Node.places`` keeps one for each format), as when the story's own story test and the
        one its sub-epic's test tiers share both write it: the line each opens on. They are kept beside the headings of
        a story, in its HEADED_IN_FACT, so an edit or a move of a file follows both alike."""
        if node.type in MAP_TYPES:
            return []
        return [place for place in self._headed_at(node) if Format.from_extension(Path(place.file).suffix).name == format]

    def keep_written_again(self, node: Node, place: Location) -> None:
        """Keep place as where node, a scenario or a step, is written in that story test; one it keeps for the same
        file is given up."""
        held = [[file, line] for file, line in (node.data.get(HEADED_IN_FACT) or []) if file != place.file]
        node.set_fact(HEADED_IN_FACT, [*held, [place.file, place.line]])

    def _headed_at(self, node: Node) -> list[Location]:
        if not node.has_fact(HEADED_IN_FACT):
            return []
        return [Location(file, line) for file, line in node.get_fact(HEADED_IN_FACT) or []]

    @cached_property
    def story_tree(self) -> StoryTree:
        """The story map as this practice's graph holds it, read through its edges and saved facts: what every reader of
        Stories' nodes asks for an epic's stories, a story's scenarios, or a scenario's steps."""
        return StoryTree(self)

    @cached_property
    def maps_as_read(self) -> MapsAsRead:
        """The map an edit to each Stories file writes back, the file read by itself in its format's classes, so the
        Story UI never reads a Stories file itself."""
        return MapsAsRead(self)

    @property
    def root(self) -> Path:
        """The folder the practice reads its story tests and story maps from."""
        return Path(self.in_graph.source_root)

    @property
    def folders_taken_from(self) -> list[Path]:
        """The folders a read takes story files from when the session names folders for Stories: each named folder and,
        for a project's ``.context``, the story_tests beside it. None when the whole root is read."""
        return [folder for named in self.folders_read for folder in StoryMapFiles(named).story_folders()]

    @property
    def _files_to_read(self) -> list[Path] | None:
        """The files a read takes its stories from, as a read of named files takes them: the edited files when the
        graph's scope names some, those under the folders Stories takes files from; else, when the session names such
        folders, every story file under them; none when every story file under the root is read. With a story map among
        the edited files, every story file goes with them (``_with_the_maps_story_files``)."""
        edited = self.scope.edited_files
        if edited is not None:
            return self._with_the_maps_story_files([path for path in edited if not self._draws_the_map_held(path)])
        return self.files_read(self.root) if self.folders_taken_from else None

    def _with_the_maps_story_files(self, edited: list[Path]) -> list[Path]:
        """edited, and, when a story map is among them, every other file the Stories nodes the graph still holds were
        read from: a map's stories take their parts from every story file, while a refresh of a map names only the files
        of the stories whose headings it changed (*StoriesReadAgain*), so Stories reads the rest for itself, and the
        nodes the graph holds for them stay, the stories it records taking them again. A load of a map into a graph that
        holds no story reads only the files it names."""
        if self.carries_edges or not any(is_story_map_file(path) for path in edited):
            return edited
        # Worked out once for each scope a read reads in: every part of the read asks for its files.
        scope = self.graph.scope
        if self._map_read is None or self._map_read[0] is not scope:
            # A file gone since the graph read it is left to the refresh, which drops its nodes.
            self._map_read = (scope, sorted({*edited, *(path for path in self._files_held() if path.is_file())}))
        return self._map_read[1]

    @property
    def object_model(self) -> PracticeReading | None:
        """The part of the Clean Engineering practice the graph that holds Stories reads beside it, whose operations its
        steps call and whose classes its examples show; none when the graph reads none."""

        loaded = self.graph.practices.loaded(CleanEngineering) if self.graph is not None else None
        return loaded.reading if loaded is not None else None

    @property
    def domain_model(self) -> PracticeReading | None:
        """The part of the DDD practice the graph that holds Stories reads beside it, whose aggregates its scenarios
        name; none when the graph reads none."""

        loaded = self.graph.practices.loaded(Ddd) if self.graph is not None else None
        return loaded.reading if loaded is not None else None

    def reads_apart(self, files: list[Path]) -> list[Path]:
        """The story maps and thin slices among files, when the rest of files hold a story file too and the graph holds
        what the maps hold, so a refresh reads the maps alone first (*StoriesReadAgain*) and then the story files alone:
        read together, a story map has every story file read again with it, 25 s of a refresh of 50 files on this
        repository (card f872a04f3ef5). None when files hold no map, or nothing but maps, or the maps alone would read
        every story file again anyway."""
        maps = [path for path in files if is_story_map_file(path) or path.name in THIN_SLICING_FILES]
        rest = [path for path in files if path not in maps]
        if not maps or not rest or not any(self._is_story_file(path) for path in rest):
            return []
        return maps if StoriesReadAgain(self).files_with(maps) is not None else []

    def reads_whole_for(self, files: list[Path]) -> bool:
        """Whether a refresh of files reads every story again: it does when a story map is among them, since a story
        takes its place from the map and the whole map is read again with every story file to place them."""
        return any(is_story_map_file(path) for path in files)

    def read_with(self, files: list[Path]) -> list[Path]:
        """Every file Stories' nodes were read from, when one of files is a story map, a scenarios file, a story test,
        or a file one of its nodes was read from: a story takes its scenarios from its story tests and its place from
        the map, so a refresh of one of them reads them all, as the load did. A story map reads with it, too, the story
        files its stories are written in (``_story_files_of``), so a graph that held none of them, such as one a render
        of the map refreshes with only the map, links its stories to their files; and a thin slice reads with it the
        story map beside it, whose stories its increments deliver, and that map's story files, unless the graph holds
        that map already: thin slices alone then read only their increments (``_increments_alone``), so a Story UI edit
        that moves a story between increments reads no story test again. A refresh of story tests and scenarios files
        alone, or of story maps alone, that the graph holds reads only the files of the stories it changes
        (*StoriesReadAgain*). A refresh of any other file reads none, and one named beside a story file, such as code, a
        domain model or the drawing of a map the graph holds, reads no more with it (``_taken_from``)."""
        held = self._files_held()
        taken = self._taken_from(files, held)
        if not any(path in held or self._is_story_file(path) for path in taken) or self._increments_alone(taken, held):
            return []
        alone = StoriesReadAgain(self).files_with(taken)
        if alone is not None:
            return alone
        maps = {path for path in taken if is_story_map_file(path)} | {found for found in map(self._map_beside, taken) if found is not None}
        return sorted(held.union(maps, *(self._story_files_of(path) for path in maps)))

    def _taken_from(self, files: list[Path], held: set[Path]) -> list[Path]:
        """Those of files a read takes something from: each folder, there or gone, each file one of Stories' nodes was read from
        (held), and each file Stories reads, but a drawing of a story map the graph holds (``_draws_the_map_held``).
        Four drawings changed on disk, only one of them a story map's by its name,
        read every story file of this repository again, over a minute in the cdd server (card 1fe90e0e984f)."""
        return [path for path in files if path in held or not path.suffix or long_path(path).is_dir() or (self._may_read_file(path) and not self._draws_the_map_held(path))]

    def _draws_the_map_held(self, path: Path) -> bool:
        """Whether path is the drawing of a story map the graph read from the markdown beside it, its epics held as
        drawn there too: the markdown, the map's current format, is the one a read takes the map from (CDR 0006), so a change
        to the drawing changes nothing the graph holds. A drawing added since is read with its map, whose nodes then
        name it."""
        markdown = path.with_suffix(".md")
        if path == markdown or not is_story_map_file(path) or not long_path(path).is_file():
            return False
        root = whole_path(self.root)
        if root not in whole_path(path).parents:
            return False
        drawing, read_from = (whole_path(file).relative_to(root).as_posix() for file in (path, markdown))
        epics = (epic for epic in self.in_graph.nodes("Epic") if epic.source is not None and epic.source.file == read_from)
        return any(place.file == drawing for epic in epics for place in epic.other_places)

    def _increments_alone(self, files: list[Path], held: set[Path]) -> bool:
        """Whether the files among files Stories takes something from are thin slices only, each beside a story map the
        graph holds: what they change is the increments, which a read of them writes onto the story nodes the graph
        holds (``_read_increments``)."""
        maps = [self._map_beside(Path(path)) for path in self._taken_from(files, held)]
        return bool(maps) and all(found is not None and whole_path(found) in held for found in maps)

    def _read_increments(self, thin_slices: list[Path]) -> None:
        """Write the increments of each thin slice onto the graph, each delivering the story nodes the graph holds for
        the map beside it: the map made from the graph (*GraphStoryMap*), the thin slice read onto it, as a read of the
        map reads it, and only its increments recorded."""
        for path in thin_slices:
            held = GraphStoryMap(self.story_tree, [self._map_beside(path)], self.root)
            story_map = held.story_map()
            ThinSlice.from_folder(path.parent, story_map, self.root)
            story_map.record_increments(self.practice, held.node_of)

    def _map_beside(self, path: Path) -> Path | None:
        """The story map nearest the thin slice at path; none when path is no thin slice, or no map is beside it."""
        return StoryMapFiles(path.parent).nearest() if path.name in THIN_SLICING_FILES else None

    def _story_files_of(self, story_map: Path) -> set[Path]:
        """The files the stories of the map at story_map are written in: the markdown scenarios files and the story tests
        in code in the folders its story files sit in (its own folder and, for a project's ``.context``, the
        ``story_tests`` beside it)."""
        scenarios = StoryMapFiles(story_map).scenario_files_below()
        return {whole_path(path) for path in [*scenarios, *self._story_files().code_story_files_in(story_map.parent)]}

    def _files_held(self) -> frozenset[Path]:
        """The files Stories' nodes in the graph were read from, a file that is gone since among them; as last worked
        out while no node of Stories was touched since (*NodesTouched*), as in a refresh of code (card 2f5349326f11)."""
        touched = self.in_graph.touched.take("files Stories holds")
        if touched is None or touched or self._held is None or self._held[0] != self.root:
            self._held = (self.root, self._files_of_nodes())
        return self._held[1]

    def _files_of_nodes(self) -> frozenset[Path]:
        """The files Stories' nodes name, each read off them now. A node names its file from the resolved root, so the
        root is resolved once and each path only made normal: resolving each of this repository's 667 files took about
        50 ms of every refresh of a story file (card 2f5349326f11)."""
        root = whole_path(self.root)
        named = {file for node in self.in_graph.nodes() for file in files_read_from(node)}
        files = {Path(os.path.normpath(root / file)) for file in named}
        return frozenset(path for path in files if not path.is_dir())

    def _is_story_file(self, path: Path) -> bool:
        """Whether Stories reads the file at path: a story map, a story's scenarios in markdown, or a story test in a
        code format the practice reads, or a thin slice beside a story map."""
        if is_story_map_file(path) or path.name.endswith(STORY_FILE_SUFFIXES) or path.name in THIN_SLICING_FILES:
            return True
        return any(reader.is_story_file(path.as_posix()) for reader in self._story_files().code_readers)

    def may_read(self, files: list[Path]) -> bool:
        """Whether a read of files may change what the practice holds, told by each file's name and place without
        listing its candidate files: a folder; or, under the folders it reads, a story map, a thin slice, a file
        scenarios are written in, a story test in a code format it reads, or a story map saved as JSON. Any other file,
        such as a session's grill-answers.md in a ``.context`` (#140) or the drawing of a story map it holds, it reads none
        of."""
        return any(Path(file).is_dir() or (self._reads_a_file_of_its_own(Path(file)) and not self._draws_the_map_held(Path(file))) for file in files)

    def keeps_hand_edits_of(self, file: Path) -> bool:
        """Whether a hand edit of file is one Stories' nodes stand on: a file it may read, and the drawing of a story map
        it holds, whose read gives it nothing but where the map's nodes are drawn, so a cell drawn by hand there is
        never written over, and a change written there waits for graph.synch (card 2090e6dd0d45)."""
        return self._reads_a_file_of_its_own(Path(file))

    def _reads_a_file_of_its_own(self, file: Path) -> bool:
        """Whether file is one Stories reads, under the folders it reads, told by its name and place."""
        return self.reads(file) and self._may_read_file(file)

    def _may_read_file(self, file: Path) -> bool:
        """Whether Stories reads the file at file, told by its name and place."""
        return self._is_story_file(file) or may_hold_scenarios(file) or file.name == STORY_GRAPH_FILE

    def _story_files(self, on_file: OnFile = None) -> ProjectStoryFiles:
        """The story maps and story tests under the practice's root, each node naming its file from the root."""
        return self.practice.story_files(self.root, on_file)

    def candidate_files(self, root: Path) -> list[Path]:
        """Every file in the folders root's story files sit in (root and, for a project's ``.context``, the story_tests
        beside it), in a ``.context`` or not, with an ending a story map, a scenarios file, or a story test in a code
        format the practice reads may have; each story map saved as JSON there; and the nearest story map at or above
        root, which a map kept above it is read from."""
        files = StoryMapFiles(root)
        readers = self.practice.story_files(root).code_readers
        code = {Path(ending).suffix for reader in readers for ending in reader.story_file_suffixes}
        code |= {suffix for reader in readers if isinstance(reader, ScriptStoryMap) for suffix in reader.language.suffixes}
        suffixes = {*STORY_MAP_SUFFIXES, *self.practice.formats.suffixes, *code}
        found = {path for folder in files.story_folders() for path in files_read_under(folder, suffixes)}
        found |= {path for folder in files.story_folders() for path in files_read_under(folder, {".json"}) if path.name == STORY_GRAPH_FILE}
        nearest = files.nearest()
        return sorted(found | ({nearest} if nearest is not None else set()))

    types_held_by_name = ("Epic", "SubEpic", "Story", "Increment")

    # The story map's epics and the thin slice's increments, each under an area of the root of its own (the person,
    # 2026-12-16: "increments ... and story map are separate 2nd level nodes with stories").
    explorer_areas = (("Story Map", "decomposedInto"), ("Increments", "increments"))

    def explorer_creations(self, area: str = "") -> list[NodeCreation]:
        """A new Epic in the Story Map and a new Increment in the Increments, each made by the story map's own node tool
        on the project's story map, the nearest one at or above the practice's folder; both at the root, so a map with
        neither, whose areas the tree leaves out, still offers them (the person, 2026-12-16: "Story Map needs a create
        Epic"). None when the project holds no story map inside its folder, which no tool makes yet."""
        nearest = StoryMapFiles(self.root).nearest()
        if nearest is None or not nearest.resolve().is_relative_to(self.root.resolve()):
            return []
        file = {"file": nearest.resolve().relative_to(self.root.resolve()).as_posix()}
        epic, increment = NodeCreation("Epic", "story-map.new_epic", file), NodeCreation("Increment", "story-map.new_increment", file)
        return {"": [epic, increment], "Story Map": [epic], "Increments": [increment]}.get(area, [])

    def files_of_names(self) -> list[Path]:
        """The nearest story map with the thin slices beside it, which name every epic, story and increment; for a
        project with none, every story file, whose folders and names are its map."""
        nearest = StoryMapFiles(self.root).nearest()
        if nearest is None:
            return [path for path in self.candidate_files(self.root) if self._is_story_file(path) or may_hold_scenarios(path)]
        return [nearest, *(path for name in THIN_SLICING_FILES if (path := nearest.parent / name).is_file())]

    types_viewed_whole = ("Story",)
    types_opened_with_tree = ("Epic", "SubEpic")
    types_showing_links = ("Scenario", "Background", "Given", "When", "Then", "Step")

    def files_linked_in(self, files: Iterable[Path], node: Node | None = None) -> list[Path]:
        """The model documents the terms of each scenarios file among files link (``documents_linked_in``), never a story map's links to them, and the code
        each story test in code among files imports, where what its steps invoke and observe is declared, each that is
        there: a file read with its steps reads these after it, so a step links what it reaches without a tree read
        naming them (card 9b39e3b56078)."""
        linked: list[Path] = []
        for file in files:
            if file.suffix == ".md" and not is_story_map_file(file):
                linked.extend(documents_linked_in(file))
            elif self._story_files().reader_of(file) is not None:
                linked.extend(self._imported_by(file))
        return list(dict.fromkeys(linked))

    def _imported_by(self, story_test: Path) -> list[Path]:
        """The files the story test at story_test imports names from that are there (*StorySource*), and the files those
        import: a step reaches the classes of its examples module through what the module's seeds answer, such as a
        When calling Ticket.delete on the ticket its Given's seed made."""
        root = whole_path(self.root)
        found: list[Path] = []
        importers = [whole_path(story_test)]
        for _depth in range(2):
            imported = [path for importer in importers for path in self._imports_there(root, importer) if path not in found]
            found.extend(dict.fromkeys(imported))
            importers = imported
        return found

    @staticmethod
    def _imports_there(root: Path, importer: Path) -> list[Path]:
        """The files the code file at importer imports names from that are there, each a whole path."""
        named = os.path.relpath(importer, root).replace("\\", "/")
        source = StorySource(named, text_at(importer))
        return [path for file in source.imported_example_files() if (path := root / file).is_file()]

    def files_behind(self, node: Node) -> list[Path]:
        """A story's scenarios files and story tests, which sit in the folder of the epics above it (*StoryFilesBehind*), or
        still in that of the paths the story held before a rename or a move the change log keeps, which leaves its files
        where they are (``ChangeLog.former_paths``); any other node's are the file it was read from."""
        if node.type != "Story":
            return super().files_behind(node)
        return StoryFilesBehind(self).of(node)

    def files_viewed(self, node: Node, looked_up: dict | None = None) -> list[Path]:
        """On a graph opened by names, an epic or sub-epic viewed reads too the story tests under its folder that hold a
        story the map has none of (*StoryTestsOffTheMap*), which show nowhere else until something reads them."""
        viewed = super().files_viewed(node, looked_up)
        if node.type not in ("Epic", "SubEpic") or not self.graph.reads.opened_by_names:
            return viewed
        return [*viewed, *StoryTestsOffTheMap(self).of(node)]

    def names_found_in(self, file: Path, text: str) -> list[NameInText]:
        """The stories a story test in code names (``story_names_in``)."""
        return story_names_in(self._story_files().reader_of(file), file, text)

    def map_folder(self, story: Node) -> Path:
        """The folder of the story map story was read from, whose ``story_tests`` sits in it or beside it, such as a
        module's own; the practice's folder for a story no map writes."""
        file = story.source.file if story.source is not None else ""
        return (self.root / file).parent if is_story_map_file(file) else self.root

    def files_drawn_with(self, file: Path) -> list[Path]:
        """A story map's thin slice too, whose lanes show the map's stories; any other file draws itself alone."""
        thin_slice = StoryMapFiles(file.parent).thin_slicing() if is_story_map_file(file) else None
        return [file] if thin_slice is None else [file, whole_path(thin_slice)]

    def draws_first(self, file: Path) -> bool:
        """A story map is drawn as soon as its drawing is chosen (``OpenedStoryMap.first_drawn``)."""
        return is_story_map_file(file)

    def files_toward_each(self, paths: Iterable[str]) -> list[Path]:
        """What ``GraphReads.files_toward`` answers for each of paths together, each file once: every node on the way to
        one of them is asked for its files once, since what a node of the map holds is the same whatever lies below it.
        A screen links its stories and every scenario of them, so one edit of it listed the same story's folder again for
        each scenario, 318 paths under 80 stories, and each story of a folder listed it again (card 33c0429ed024)."""
        ends = dict.fromkeys("/".join(parts[:end]) for path in paths for parts in [path.split("/")] for end in range(1, len(parts) + 1))
        nodes = {node.node_id: node for end in ends for node in self.in_graph.nodes_at_path(end)}
        behind = StoryFilesBehind(self)
        return list(dict.fromkeys(file for node in nodes.values() for file in (behind.of(node) if node.type == "Story" else self.files_behind(node))))

    def read_names(self) -> None:
        """Record the story map alone, none of the scenarios files or story tests its stories are written in; a project
        with no map reads its story files, which are its map."""
        nearest = StoryMapFiles(self.root).nearest()
        if nearest is None:
            self.read_working_copy()
            return
        report_progress("stories · names")
        story_map = self._story_files().maps_alone([self.maps_parsed.taken(nearest)])
        story_map.record(self.practice, on_node=lambda detail: report_progress(f"stories · names · {detail}"))

    def read_working_copy(self) -> None:
        """Read the story tests, or the story maps when there are none, write the story map onto its graph, and link
        each step to the operations it calls and each example to the classes and properties it shows. A refresh of thin
        slices alone, beside a story map the graph holds, reads only their increments (``_increments_alone``); a refresh
        of files Stories takes nothing from, such as code, reads no story file and only links (``links_alone``)."""
        edited = self.scope.edited_files
        if edited and self._increments_alone(edited, self._files_held()):
            self._read_increments([path for path in edited if path.name in THIN_SLICING_FILES])
            return
        self._scenario_realizations = None
        if not self.links_alone:
            self._recorded(edited)
        self._linked()

    @property
    def links_alone(self) -> bool:
        """Whether the refresh under way reads files Stories takes nothing from, so it keeps every node it holds and only
        links them again (``refresh_begins``)."""
        return self._links_alone is not None and self.graph is not None and self._links_alone is self.graph.scope

    def _recorded(self, edited: list[Path] | None) -> None:
        """Read the story files the read takes and write the story map they give onto the graph."""
        alone = StoriesReadAgain(self).reads_stories_alone([path for path in self.scope.named or [] if not self._draws_the_map_held(path)])
        story_map = None if self.carries_edges else self._story_map(alone)
        report_progress("stories · record")
        if edited is not None:
            # An epic only story tests give, read from its folder, is written again with the stories the refresh read,
            # in its place among its siblings and with its parts counted.
            StoriesReadAgain(self).drop_epics_left_empty()
        if alone:
            story_map.record_stories_read_again(self.practice, [epic for _path, epic in self._counted_again])
        elif self.carries_edges:
            self._map_alone[1].record()
            self._record_placed_again()
        else:
            story_map.record(self.practice, on_node=lambda detail: report_progress(f"stories · record · {detail}"))
        if edited is not None:
            again = StoriesReadAgain(self)
            again.drop_epics_left_empty()
            again.drop_examples_left_unused(self._examples_placed_apart())

    def _linked(self) -> None:
        """Link each step to the operations it calls and each example to the classes and properties it shows, those a
        refresh's change can reach (*RelinkedSteps*), and each to the models that define its terms."""
        self._link_background_givens()
        clean = self.object_model
        # A refresh links again only the steps and examples its change can reach (*RelinkedSteps*).
        relinked = RelinkedSteps(self, clean)
        ExampleObservations(self.story_tree, relinked).link()
        ExampleReferences(self.story_tree).link()
        if clean is not None:
            StoryLinks(self.story_tree, clean, relinked, self._step_links_before()).link()
        domain = self.domain_model
        models = [model for model in (domain, clean) if model is not None]
        # A domain term links to its heading in whichever model defines it: DDD's domain model or a Clean Engineering
        # class model, so a step names the class either way.
        for model in models:
            TermLinks(self.story_tree, model, relinked).link()
        if models:
            RealizationLinks(self.story_tree, models, relinked).link()
        HolderInvokes(self.story_tree).link()
        ModelledAreas(self.story_tree).record()
        self._record_read_fidelities()

    def _record_placed_again(self) -> None:
        """Write onto the story nodes of the maps just read by themselves the parts of the stories they place anew, read
        from those stories' files alone, as a refresh of those files writes them; nothing when the maps place none."""
        read = self._files_to_read
        if all(is_story_map_file(path) or path.name in THIN_SLICING_FILES for path in read):
            return
        # An epic only story tests gave is empty once the maps' edges are led on: the map may hold one of its name now.
        StoriesReadAgain(self).drop_epics_left_empty()
        on_maps = self._story_map_nodes_at({path for path, _epic in self._counted_again}, self.root)
        story_map = self._with_code_scenarios_alone(self._story_files(_markdown_progress).stories_read_again(read))
        story_map.record_stories_read_again(self.practice, [epic for found in on_maps.values() for epic in found])

    def linked_again(self, nodes: list[Node]) -> None:
        """Link each of nodes, steps and examples whose lines an edit just wrote, to the classes and the examples it now
        links, as a read of its file links it."""
        for model in (self.domain_model, self.object_model):
            if model is not None:
                TermLinks(self.story_tree, model, None).link_again(nodes)
        references = ExampleReferences(self.story_tree)
        for example in (node for node in nodes if node.type == EXAMPLE_TYPE):
            references.link_example(example)
        ExampleObservations(self.story_tree).link_again([node for node in nodes if self.story_tree.is_step(node)])

    def _examples_placed_apart(self) -> list[Node]:
        """The examples placed apart that the refresh under way kept (``refresh_begins``); none on any other read."""
        held, self._placed_apart = self._placed_apart, None
        return held[1] if held is not None and held[0] is self.graph.scope else []

    def _step_links_before(self) -> StepLinksBefore:
        """What the steps the refresh under way dropped reached in the code; nothing on any other read."""
        held, self._links_before = self._links_before, None
        return held[1] if held is not None and held[0] is self.graph.scope else StepLinksBefore()

    def fidelities_shown(self, node: Node) -> dict[str, str]:
        """The fidelity node shows each file it is written in to be at. A story's recorded fidelity is how far its work
        has come across files, and its scenarios and steps answer it, so it never moves a file: each file is at the
        fidelity that creates the node's type, a story map at the story map and a scenarios file at scenarios. Code that
        holds a step's body is at acceptance tests, and so is code an example was read from, such as the examples a
        story test builds, whatever else is written in that file."""
        creating = self.creating_fidelity(node)
        shown = {place.file: creating for place in node.places.values() if place.file}
        if node.type in STEP_TYPES and not _NO_BODY.match(str(node.get_fact("body_text") or "").strip()):
            shown.update({place.file: "acceptance_tests" for name, place in node.places.items() if place.file and Format(name).is_code})
        if node.type == EXAMPLE_TYPE and node.file_language is not None and Format(str(node.file_language)).is_code:
            shown[node.source.file] = "acceptance_tests"
        if node.type == "Scenario":
            shown.update(self._realizations_of(node))
        return shown

    def holds_none_of_its_model(self, file: Path) -> bool:
        """A realization document the graph placed at no fidelity, once Stories is read, heads no scenario it read, so
        no Stories fidelity lists it by the pattern it declares."""
        return bool(self.in_graph.source_root) and is_realization_document(file)

    def _realizations_of(self, scenario: Node) -> dict[str, str]:
        """Each scenario realization near a file scenario is written in whose heading links it, by its scenarios file and
        the anchor of its heading there (``### Scenario: [Pack a paid order](pack_order_story.test.md#scenario-pack-a-paid-order)``),
        at the scenarios fidelity, which writes it (*ScenarioRealizations*). A heading that only writes the scenario's
        name links nothing. No reading reads a realization as nodes of its own, and one that heads no scenario the graph
        read is placed nowhere."""
        if not self.in_graph.source_root:
            return {}
        # Taken once, so a refresh on another thread that lets go of them leaves this placing the realizations it began
        # with (issue #299).
        realizations = self._scenario_realizations
        if realizations is None:
            realizations = self._scenario_realizations = ScenarioRealizations(self.root, self)
        return realizations.heading(scenario)

    def _record_read_fidelities(self) -> None:
        """Record the fidelity each story was read at (``Node.read_at``), by what it holds and never by its format: a
        story with no scenarios is at the story map, one whose steps have no bodies is at scenarios, and one with a
        step that has a body is at acceptance tests. Its scenarios and steps answer the story's fidelity; an epic or
        sub-epic is at the story map, the one fidelity that writes it."""
        for kind in ("Epic", "SubEpic"):
            for node in self.in_graph.nodes(kind):
                node.read_at("story_map")
        tree = self.story_tree
        with_a_body = {id(tree.story_of(step)) for step in tree.every_step() if not _NO_BODY.match(str(step.get_fact("body_text") or "").strip())}
        for story in self.in_graph.nodes("Story"):
            has_scenarios = bool(self.graph.edges.from_parent("scenarios", story))
            story.read_at("acceptance_tests" if id(story) in with_a_body else "scenarios" if has_scenarios else "story_map")

    def _story_map_nodes_at(self, paths: set[str], root: Path) -> dict[str, list[Node]]:
        """The epics, sub-epics and stories read from a story map at each of paths: only their paths are worked out,
        never every step's and example's, which a path lookup after a story map read again gathers, about 0.1 s of a
        description written on this repository's map by hand (card a9d45fb6a011)."""
        found: dict[str, list[Node]] = {}
        for kind in ("Epic", "SubEpic", "Story"):
            for node in self.in_graph.nodes(kind):
                if node.source is not None and is_story_map_file(root / node.source.file) and node.path in paths:
                    found.setdefault(node.path, []).append(node)
        return found

    def _link_background_givens(self) -> None:
        """Record the ``given`` edge from each background to the Given steps it holds: the step its schema says it is
        given by, which a working copy's read records itself rather than leaving it to the schema's evidence."""
        for background in self.in_graph.nodes("Background"):
            for edge in self.graph.edges.from_parent("steps", background):
                if edge.child.type == "Given":
                    self.graph.edges.relate("given", background, edge.child)

    def _story_map(self, alone: bool):
        """The story map a read records; alone, when the read records only the stories whose files it reads again
        (``reads_stories_alone``)."""
        model = self._story_tests()
        if model.epics:
            return model
        report_progress("stories · markdown")
        model = self._with_code_scenarios_alone(self._story_maps(alone))
        if self._reads_markdown_scenarios and self._files_to_read is None:
            # A read of named files gave each story its story tests' scenarios already; a read of the whole folder
            # read only the map and its markdown, so the story tests in code are merged in here, or are the map when
            # there is none.
            return self._story_files().with_code_scenarios(model, self.root)
        return model

    def _with_code_scenarios_alone(self, model: "StoryMap") -> "StoryMap":
        """model with the scenarios of its stories read from code alone, at a fidelity that writes none in markdown
        (``_reads_markdown_scenarios``); as it is at any other."""
        if not self._reads_markdown_scenarios:
            model.test_scenarios.drop()
            self._take_code_scenarios(model)
        return model

    @property
    def _reads_markdown_scenarios(self) -> bool:
        """Whether the fidelity the practice works at lists markdown among the formats it writes: a story test written in
        markdown is read only there. Code is a format of every fidelity, so a fidelity that lists no markdown reads its
        scenarios from code alone; with no fidelity, every format is read."""
        current = self.practice.fidelities.current
        return current is None or "markdown" in current.outputs

    def _take_code_scenarios(self, model: "StoryMap") -> None:
        """Give each story of model the scenarios its story files in code under the root hold, in each code format the
        practice reads: its story tests, its shared stories, and its screen specs, by the files each format names its
        story files; with edited files, only those among them. Each merges into the scenarios the map's markdown gave
        the story (*StoryTestScenarios*), as a read of named files merges them."""
        # The folder the graph reads, which a story file's code imports resolve from; its files are named from the root.
        code_project = Path(self.graph.scope.folder) if self.graph.scope.folder is not None else self.root
        self._story_files().take_code_scenarios(model, self._code_story_files(), code_project)

    def _code_story_files(self) -> list[Path]:
        """The story files in code under the root (``code_story_files_in``); with edited files, only those among them."""
        edited = self._files_to_read
        return [path for path in self._story_files().code_story_files_in(self.root) if edited is None or path in edited]

    def _story_tests(self) -> "StoryMap":
        """The story map the story tests under the tests folder are themselves, where no story map file names their
        epics: read in the first script language, TypeScript or JavaScript, whose story tests hold an epic. A project
        writes its story tests in one of them; the map of the first is empty when neither holds one."""
        read = None
        for language in self._script_readers:
            reader = type(language)(tests_root=_MAP_LESS_TESTS_FOLDER)
            files = self._script_texts(reader)
            report_progress("stories · parse")
            model = reader.blank().load(files, on_file=lambda detail: report_progress(f"stories · parse · {detail}"))
            if model.epics:
                return model
            read = read or model
        return read

    def _beside_a_story_map(self, path: Path) -> bool:
        """Whether the file at path sits in the story_tests of a project whose story map is kept beside it."""
        return any(StoryMapFiles(folder).holds_story_tests_of_a_map() for folder in path.parents)

    @property
    def _script_readers(self) -> list[ScriptStoryMap]:
        """The script languages the practice reads story tests in, in the order it lists its formats."""
        return [reader for reader in self._story_files().code_readers if isinstance(reader, ScriptStoryMap)]

    def _script_texts(self, reader: ScriptStoryMap) -> dict[str, str]:
        """The text of each file of reader's language the story tests are read from, by its path from the root: none in
        the story_tests a project keeps beside the story map in its .context, whose story tests give that map's
        stories their scenarios and are no map of their own."""
        sources = [path for path in self._script_files(reader) if not self._beside_a_story_map(path)]
        files: dict[str, str] = {}
        for index, path in enumerate(sources, start=1):
            relative = os.path.relpath(path, self.root).replace("\\", "/")
            report_progress(f"stories · {index}/{len(sources)} · {relative}")
            files[relative] = text_at(path)
        return files

    def _story_maps(self, alone: bool):
        """The story maps under the practice's root; with edited files, only the story maps among them, and, alone,
        each giving its stories the scenarios of the edited files alone (``stories_read_again``), with the maps that
        write the epics the refresh counts again."""
        edited = self._files_to_read
        story_files = self._story_files(_markdown_progress)
        if edited is None:
            return story_files.story_map_in(self.root)
        if not alone:
            return story_files.story_map_of(edited)
        # A story test that is gone has no map beside it to read, and the epic it took a story from is counted from it.
        maps = {whole_path(self.root / epic.source.file) for _path, epic in self._counted_again}
        return story_files.stories_read_again([*edited, *maps])

    def _scanned(self, suffixes: set[str]) -> list[Path]:
        """The files with suffixes in the folders the practice's story files sit in: its root and, for a root that is a
        project's .context, the story_tests beside it."""
        return [path for folder in StoryMapFiles(self.root).story_folders() for path in scanned_files(folder, suffixes)]

    def _script_files(self, reader: ScriptStoryMap) -> list[Path]:
        """The files of reader's language under the root; with edited files, each whole story folder that holds one. A
        story reads its examples and steps from sibling files, so one edited file needs its story's other files."""
        suffixes = set(reader.language.suffixes)
        edited = self._files_to_read
        if edited is not None and not any(path.suffix.lower() in suffixes for path in edited):
            return []
        found = self._scanned(suffixes)
        if edited is None:
            return found
        stories = {path.parent for path in found if reader.is_story_file(path.as_posix())}
        stories = {story for story in stories if any(story == file.parent or story in file.parents for file in edited)}
        return [path for path in found if path in edited or any(story in path.parents for story in stories)]


def _markdown_progress(detail: str) -> None:
    """Report detail, which file of the story maps and scenarios files a read is at."""
    report_progress(f"stories · markdown · {detail}")


# The edges by which a step or an example reaches the code: a step invokes an operation, an example reads a property.
_CODE_LINK_EDGES = ("invokes", "retrievedUsing")
# The edges the links to the code make from a step or an example to Clean Engineering's nodes, and back (*StoryLinks*).
_LINKS_TO_THE_CODE = ("invokes", "retrievedUsing", "demonstrates")
_LINKS_FROM_THE_CODE = ("invokedBy", "retrievedUsing", "demonstrates", "demonstratedThrough")


def _code_text(node: "Node | None") -> str:
    """The text node was read with in a story test in code; none for a node read from markdown or from no file."""
    if node is None or node.source is None or is_markdown(node.source.file or ""):
        return ""
    return node.source.text or ""


def story_file_of(step: "Node") -> str:
    """The story file whose code step's body is: the story test that gives a step markdown writes its body, else the file
    the step was read from."""
    return step.get_fact(CODE_FILE_FACT) or step.source.file


class StoryLinks:
    """The edges between the Stories practice and Clean Engineering: a step invokes the operations it calls, an epic
    uses the modules those operations sit in, and an example demonstrates the classes it names and retrieves the
    properties it reads. Each is read from the facts every step and example saves with the graph (its body's text, the
    names its source holds) and from the graph's own edges, never from the parsed object behind a node: a refresh in a
    worker process holds the steps and examples it did not read again as plain nodes, and links them the same way."""

    def __init__(self, tree: StoryTree, clean: PracticeReading, relinked: RelinkedSteps, before: StepLinksBefore) -> None:
        self.tree = tree
        self.stories = tree.stories
        self.clean = clean
        self.relinked = relinked
        self.before = before
        # The digest of each story file's text a step's code is in, by the file, taken once for the read.
        self._file_digests: dict[str, str] = {}
        self.graph = tree.stories.graph
        self.lines = StepLines(tree)

    @cached_property
    def modules(self) -> set:
        """Clean Engineering's modules, read from the graph once."""
        return set(self.clean.in_graph.nodes("Module"))

    @cached_property
    def examples(self) -> list:
        """The examples on the Stories graph, read once."""
        return self.tree.examples()

    def link(self) -> None:
        """Link every step and example on a whole read, and on a refresh those it links again (*RelinkedSteps*), weighing
        only those its change may reach (``_weighed``); every other one keeps the links the graph holds."""
        weighed_steps, weighed_examples = self._weighed()
        steps = [step for step in weighed_steps if self._links_step(step)]
        examples = [example for example in weighed_examples if self.relinked.links_code_of(example, lambda: example.source.text or "")]
        if not self.relinked.is_whole:
            self._code_links_let_go([*steps, *examples])
        for index, step in enumerate(steps, start=1):
            report_progress(f"stories · steps · {index}/{len(steps)} · {step.name}")
            self._link_step(step)
        for index, example in enumerate(examples, start=1):
            report_progress(f"stories · examples · {index}/{len(examples)} · {example.name}")
            self._link_example(example)
        if not self.relinked.is_whole:
            self._uses_let_go({id(epic): epic for step in steps if (epic := self.tree.epic_of(step)) is not None}.values())

    def _uses_let_go(self, epics: "Iterable[Node]") -> None:
        """Drop the edges by which each of epics uses a module (``uses``, and ``usedBy`` back) that no step under it calls
        into now: a step a refresh links again leads where its code reaches now, and the epic keeps a module only while one
        of its steps still calls an operation there (card a3160cd96bba)."""
        stories_edges, clean_edges = self.stories.in_graph.edge_index, self.clean.in_graph.edge_index
        for epic in epics:
            reached = (edge.child for step in self.tree.steps_under(epic) for edge in self.graph.edges.from_parent("invokes", step))
            used = {id(module) for module in map(self._module_of, reached) if module is not None}
            leaving = [edge for edge in stories_edges.from_parent("uses", epic) if id(edge.child) not in used]
            back = [edge for gone in leaving for edge in clean_edges.from_parent("usedBy", gone.child) if edge.child is epic]
            if leaving:
                stories_edges.drop_edges(leaving)
            if back:
                clean_edges.drop_edges(back)

    def _code_links_let_go(self, nodes: "list[Node]") -> None:
        """Drop the edges the links to the code made from each of nodes, steps and examples a refresh links again, and
        back to it, so each leads only where its code reaches now: a step the refresh kept that calls a member on what
        another member answers kept its call on the class that member answered before (card 155125af8de0). A node read
        again holds none yet."""
        stories_edges, clean_edges = self.stories.in_graph.edge_index, self.clean.in_graph.edge_index
        ids = {id(node) for node in nodes}
        leaving = [edge for node in nodes for kind in _LINKS_TO_THE_CODE for edge in stories_edges.from_parent(kind, node) if edge.child.practice is self.clean.practice]
        reached = {id(edge.child): edge.child for edge in leaving}.values()
        back = [edge for node in reached for kind in _LINKS_FROM_THE_CODE for edge in clean_edges.from_parent(kind, node) if id(edge.child) in ids]
        if leaving:
            stories_edges.drop_edges(leaving)
        if back:
            clean_edges.drop_edges(back)

    def _weighed(self) -> "tuple[list[Node], list[Node]]":
        """The steps and the examples the read weighs linking again: every one on a whole read; on a refresh those it
        links whatever they name, and those its change of the code may reach: whose texts, their scenario's or their
        story test's write a name Clean Engineering's read declares a different number of times (*NamesWritten*), or
        whose code reaches a member of such a name. Asking every step of this repository, 8,301 of them, took 0.04 to
        0.33 s of every refresh reading Stories, to link the handful a change of the code reaches (card b1c079246c8a)."""
        if self.relinked.is_whole:
            return self.tree.every_step(), self.examples
        found = {id(node): node for node in self.relinked.kept_apart_nodes()}
        names = self.relinked.changed_names
        if names:
            written = self.tree.names_written
            writing = [node for node in written.steps_writing(names) if self._file_may_name(story_file_of(node))]
            for node in [*writing, *written.steps_of_scenarios(self._scenarios_of_story_tests_naming()), *self._reaching_members_named(names)]:
                found.setdefault(id(node), node)
        if self.relinked.retypes_members:
            # A step or an example calling a member on what a member answers that answers another class now (card
            # 155125af8de0); rare, so every one is asked only then.
            for node in [*self.tree.every_step(), *self.examples]:
                if self.relinked.reaches_retyped(node):
                    found.setdefault(id(node), node)
        held = sorted(found.values(), key=lambda node: node.node_id)
        return [node for node in held if self.tree.is_step(node)], [node for node in held if node.type == EXAMPLE_TYPE]

    def _scenarios_of_story_tests_naming(self) -> "list[Node]":
        """The scenarios of each story test in code whose text, as Clean Engineering's code index reads it, may name what
        Clean Engineering's read declares a different number of times (``RelinkedSteps.story_test_may_name``): the code
        before each of their steps is taken from that text."""
        in_graph = self.stories.in_graph
        scenarios: list[Node] = []
        for file in sorted(in_graph.files_read("Scenario")):
            if is_markdown(file) or not self._file_may_name(file):
                continue
            scenarios.extend(node for node in in_graph.naming_lines_of(file) if node.type == "Scenario" and node.source is not None and node.source.file == file)
        return scenarios

    def _file_may_name(self, file: str) -> bool:
        """Whether the story file at file may name what Clean Engineering's read declares a different number of times:
        a story test in code by its imports and its folder (``RelinkedSteps.story_test_may_name``), asked once for each
        file; a file in markdown by the words its nodes write, as before."""
        if is_markdown(file):
            return True
        if file not in self._files_naming:
            self._files_naming[file] = self.relinked.story_test_may_name(self._code_file(file).relative, self._story_test_text(file))
        return self._files_naming[file]

    @cached_property
    def _files_naming(self) -> dict[str, bool]:
        """Whether each story file may name what the read changed (``_file_may_name``), by the file, kept for this read."""
        return {}

    def _reaching_members_named(self, names: set[str]) -> "list[Node]":
        """Each node of Stories whose code reaches a member called one of names: a step invoking it, an example reading
        it."""
        edges = self.stories.in_graph.edge_index
        members = [member for name in sorted(names) for member in self.clean.code_index.members_named(name)]
        return [edge.parent for member in members for edge in edges.reaching(member) if edge.kind in _CODE_LINK_EDGES]

    def _links_step(self, step: "Node") -> bool:
        """Whether this read links step: by the code its link reads, its body and the code that runs before it, put
        together only when its body or the texts of its scenario hold a name the read changed (``_scenario_names``)."""
        body = step.get_fact("body_text") or ""
        return self.relinked.links_code_of(
            step,
            lambda: f"{body}\n{self._code_before(step)}",
            lambda: self.relinked.holds_a_name([body]) or self._scenario_names(self.tree.scenario_of(step)),
        )

    def _scenario_names(self, scenario: "Node | None") -> bool:
        """Whether any text the code before a step of scenario is taken from holds a name the read changed: each step of
        its story's Background and of the scenario, its story test's text and its own; asked once for each scenario."""
        if scenario is None:
            return False
        key = id(scenario)
        if key not in self._named_in_scenario:
            story = self.tree.story_of(scenario)
            steps = [*self.tree.background_steps(story), *self.tree.written_steps(scenario)]
            texts = [*(line.get_fact("body_text") or "" for line in steps), self._story_text(scenario), _code_text(scenario)]
            self._named_in_scenario[key] = self.relinked.holds_a_name(texts)
        return self._named_in_scenario[key]

    @cached_property
    def _named_in_scenario(self) -> dict[int, bool]:
        """Whether each scenario's texts hold a name the read changed, by the scenario's id, kept for this read."""
        return {}

    @cached_property
    def story_files(self) -> set[str]:
        """The files the Stories practice read its story map and story tests from, read once: test code."""
        return {file for node in self.stories.in_graph.nodes() for file in files_read_from(node)}

    def _is_tested_code(self, member: "Node") -> bool:
        """True for Clean Engineering code a step can invoke: never a function of a story test, such as a helper
        its steps call, nor of the examples module it takes its seeds from."""
        file = member.source.file if member.source is not None else ""
        return bool(file) and file not in self.story_files and not _EXAMPLES_MODULE_FILE.search(file)

    def _calls_reach(self, step: "Node", called: set, matched: list) -> str:
        """What a step's calls reach, recorded as its ``calls_reach`` fact for the rule code-steps-invoke-code: ``none``
        when it calls nothing, ``tested`` when one call reaches the code under test, ``test`` when every call is a story
        test's own helper or a seed its examples module exports (whether or not that module was read), and ``unread``
        when a call names code the graph has not read."""
        if not called:
            return CALLS_REACH_NONE
        if any(self._is_tested_code(member) for member in matched):
            return CALLS_REACH_TESTED
        imported = imported_modules_of(step)
        seeds = {name for name, module in imported.items() if _EXAMPLES_MODULE.search(str(module))}
        resolved = {member.name for member in matched}
        return CALLS_REACH_UNREAD if called - resolved - seeds else CALLS_REACH_TEST

    def _link_step(self, step: "Node") -> None:
        """Link step to the operations it invokes: those it invoked before, when it reads as it did and reaches as it
        did (*StepLinksBefore*), else those its code reaches now (``_reached_now``)."""
        body = step.get_fact("body_text") or ""
        before = self._code_before(step) if body.strip() else ""
        read = self._link_read(step, body, before)
        kept = self.before.links_of(step, read, self.clean.in_graph)
        if kept is not None and self.relinked.reaches_as_before(kept[0].unreached, kept[1], lambda: f"{body}\n{before}"):
            matched, calls_reach, unreached = kept[1], kept[0].calls_reach, list(kept[0].unreached)
        else:
            matched, calls_reach, unreached = self._reached_now(step, body, before)
        step.set_fact(LINK_READ_FACT, read)
        step.set_fact(CALLS_REACH_FACT, calls_reach)
        keep_looked_up_unreached(step, unreached)
        epic = self.tree.epic_of(step) if matched else None
        for operation in matched:
            self.graph.edges.relate("invokes", step, operation, self.lines.named_on(step, operation))
            self.graph.edges.relate("invokedBy", operation, step)
            module = self._module_of(operation)
            if module is not None and epic is not None:
                self.graph.edges.relate("usedBy", module, epic)
                self.graph.edges.relate("uses", epic, module)

    def _reached_now(self, step: "Node", body: str, before: str) -> "tuple[list[Node], str, list[str]]":
        """The operations of the code under test step's body invokes, what its calls reach, and what it looked up and
        reached nothing by, worked out from its code now (``_reach_of``); before, the code that runs before it."""
        reach = self._reach_of(step, body, before)
        called = [member for member in dict.fromkeys(reach.members) if member.type == "Operation" and member.name not in CONSTRUCTOR_NAMES]
        code = CodeSpan.code_of(body)
        calls_reach = self._calls_reach(step, set(_MEMBER_CALL.findall(code)) | set(_FUNCTION_CALL.findall(code)), called)
        matched = [member for member in called if self._is_tested_code(member)]
        return matched, calls_reach, reach.looked_up_unreached(matched)

    def _link_read(self, step: "Node", body: str, before: str) -> str:
        """A digest of what step's link reads: the story file its code is in, that file's text, its body, and before,
        the code that runs before it. The file's text is the text on disk now, as the kept code files hold it, read again
        only when it changed (*KeptCodeFiles*): the member answers keep the text they first read of a file Clean
        Engineering reads nothing of, such as a scenarios file in markdown, so a refresh after a step of it was reworded
        took the text before the rewording, and a whole read the text after (card 3f1a7a65122c)."""
        file = story_file_of(step)
        if file not in self._file_digests:
            index = self.clean.code_index
            kept = index.kept_files.file(Path(index.source_root) / self._code_file(file).relative)
            self._file_digests[file] = text_digest(kept.text if kept is not None else "").hex()
        return text_digest(f"{file}\n{self._file_digests[file]}\n{body}\n{before}").hex()

    def _reach_of(self, step: "Node", body: str, before: str) -> SpanReach:
        """What step's body reaches, as Clean Engineering's code index reads its story file and joins its calls: through
        the class the code says each receiver is (built, typed, or answered by a call, the code of its scenario and of the
        steps before it making the locals and fields it uses) or the function its imports name, else, as Clean
        Engineering does, the one class in reach that declares the name, which the edge keeps as a guess; before, the code
        that runs before it."""
        if not body.strip():
            return SpanReach()
        return self._code_file(story_file_of(step)).reach_of(CodeSpan(CodeSpan.code_of(body), None, {}, before))

    def _code_before(self, step: "Node") -> str:
        """The code that runs before step's body: that of the steps before it in its scenario, its story's Background
        first, then, in a story test in code, the story's own code, which makes the locals every scenario shares
        (``const orders = new OrderRepository()``), and the scenario's, which makes the locals its steps share."""
        scenario = self.tree.scenario_of(step)
        if scenario is None:
            return ""
        lines, codes, around = self._scenario_code(scenario)
        earlier = codes[: next((index for index, line in enumerate(lines) if line is step), len(lines))]
        return "\n".join([*earlier, *around])

    def _scenario_code(self, scenario: "Node") -> "tuple[list[Node], list[str], tuple[str, str]]":
        """The steps of scenario, its story's Background first, the code of each, and the code of its story test above
        it and its own, worked out once for each scenario of the read: each step put together the code of every step
        before it again, about 0.5 s of a validate after one step was reworded (card 3f1a7a65122c)."""
        key = id(scenario)
        if key not in self._scenario_codes:
            lines = [*self.tree.background_steps(self.tree.story_of(scenario)), *self.tree.written_steps(scenario)]
            codes = [CodeSpan.code_of(line.get_fact("body_text") or "") for line in lines]
            self._scenario_codes[key] = (lines, codes, (CodeSpan.code_of(self._story_code(scenario)), CodeSpan.code_of(_code_text(scenario))))
        return self._scenario_codes[key]

    @cached_property
    def _scenario_codes(self) -> "dict[int, tuple[list[Node], list[str], tuple[str, str]]]":
        """The steps and code of each scenario, by its id, kept for this read (``_scenario_code``)."""
        return {}

    def _story_code(self, scenario: "Node") -> str:
        """The code of scenario's story test above the scenario, the story's own lines among them, which make the
        locals every scenario of the story shares; none when scenario was read from markdown."""
        source = scenario.source
        if source is None or not source.start_line:
            return ""
        return "\n".join(self._story_text(scenario).splitlines()[: source.start_line - 1])

    def _story_text(self, scenario: "Node") -> str:
        """The whole text of scenario's story test in code, as Clean Engineering's code index reads it; none when
        scenario was read from markdown."""
        source = scenario.source
        if source is None or not source.file or is_markdown(source.file):
            return ""
        return self._story_test_text(source.file)

    def _story_test_text(self, file: str) -> str:
        """The whole text of the story test in code at file, as Clean Engineering's code index reads it."""
        return self.clean.code_index.answers.text_of(self._code_file(file).relative) or ""

    def _code_file(self, file: str) -> "CodeFile":
        """The file Stories read at file, named from its root, as Clean Engineering's code index reads it: the classes
        and functions it declares and those its imports name."""
        if file not in self._clean_paths:
            path = whole_path(Path(self.stories.in_graph.source_root) / file)
            self._clean_paths[file] = Path(os.path.relpath(path, self._clean_root)).as_posix()
        return self.clean.code_index.file(self._clean_paths[file])

    @cached_property
    def _clean_paths(self) -> dict[str, str]:
        """Each story file's path from Clean Engineering's root, by its path from Stories', worked out once for the read:
        resolving it for each step was 4,500 resolves of a validate after one step was reworded (card 3f1a7a65122c)."""
        return {}

    @cached_property
    def _clean_root(self) -> Path:
        """The folder Clean Engineering's nodes name their files from."""
        return whole_path(self.clean.in_graph.source_root)

    def _link_example(self, example: "Node") -> None:
        """The edges from example to each class the code that declares it builds, calls, or names, as its file's own
        declarations and imports resolve them, and to each property that code reads, or that its story file reads off
        the example (``source_reads``) on one of those classes; never a class or property that only shares a name."""
        if example.source is None or not example.source.file or is_markdown(example.source.file):
            return
        reach = self._code_file(example.source.file).reach_of(CodeSpan(CodeSpan.code_of(example.source.text)))
        reads = set(example.get_fact("source_reads") or [])
        read = [member for member in reach.members if member.type == "Property"]
        for class_node in dict.fromkeys(found for found, _how in reach.classes):
            self.graph.edges.group("demonstrates", example, class_node)
            self.graph.edges.group("demonstrates", class_node, example)
            self.graph.edges.relate("demonstratedThrough", class_node, example)
            read += [edge.child for edge in self.graph.edges.from_parent("owns", class_node) if edge.child.type == "Property" and edge.child.name in reads]
        for prop in dict.fromkeys(read):
            self.graph.edges.relate("retrievedUsing", example, prop)
            self.graph.edges.relate("retrievedUsing", prop, example)
        keep_looked_up_unreached(example, reach.looked_up_unreached(read))

    def _module_of(self, operation: "Node") -> "Node | None":
        """The Clean Engineering module that holds the operation: the nearest module above it in the graph."""
        owner = self.graph.edges.direct_parent(operation)
        while owner is not None and owner not in self.modules:
            owner = self.graph.edges.direct_parent(owner)
        return owner
