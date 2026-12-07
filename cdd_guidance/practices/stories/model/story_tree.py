"""StoryTree. The story map as the graph holds it, which every reader of Stories' nodes asks, in this practice or another:
the one definition of which node types are steps and epics, how a node is keyed, and which node a file's heading names."""

from __future__ import annotations

import zlib
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Optional, Sequence

from harness.markdown.markdown import MarkdownText

from cdd_guidance.practices.stories.model.story_map_files import is_story_map_file

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.graph.practice_reading import PracticeReading

    from cdd_guidance.practices.stories.model.project_story_files import ProjectStoryFiles

STEP_TYPES = ("Step", "Given", "When", "Then")
"""The node types the Stories graph records a step as: it types each step by its phase."""
EPIC_TYPES = ("Epic", "SubEpic")
"""The node types of the story map's epics: an Epic, and a SubEpic under another epic."""
KEY_SEPARATOR = " › "
"""What parts a story's name from its scenario's, and a scenario's from its step's, in a key."""
EXAMPLE_TYPE = "Example"
"""The node type of a story's example: a fixture a scenario uses, declared in the story test or in an examples module."""
LINKED_TYPES = {"Story": ("Story",), "Scenario": ("Scenario", "Background"), "Step": STEP_TYPES}
"""The Stories node types a link of each kind can name; a background is a scenario a story runs first."""
STORY_MAP_TYPES = frozenset({*EPIC_TYPES, "Story", "Scenario", "Background", EXAMPLE_TYPE, *STEP_TYPES})
"""Every node type of the story map itself, as opposed to the test files a pattern reads into the practice."""
_ANCHOR_MARK = "#"
# A step's graph id ends in a 24-bit checksum of its name: short enough to read in an id, long enough that two steps
# on one line of one file do not share it.
_STEP_CHECKSUM_MASK = 0xFFFFFF


@dataclass(frozen=True)
class StepId:
    """A step's graph id, ``stories:{phase}:{file}:{scenario}:{checksum}``, then ``:{n}`` for the nth step of its
    scenario written with its words, from the second on. Stories gives each step this id (*Step*) and a UX map refers to a
    step by it, so a link whose step is gone, such as one reworded since, still names the file and the scenario the step
    was written in."""

    phase: str
    file: str
    scenario: str
    checksum: int
    written_before: int = 0
    """How many steps of its scenario before it are written with its words."""

    @property
    def text(self) -> str:
        return f"stories:{self.phase}:{self.file}:{self.scenario}:{self.checksum}" + (f":{self.written_before + 1}" if self.written_before else "")

    @staticmethod
    def checksum_of(recorded_name: str) -> int:
        """The checksum a step's id names for its recorded name, ``then every book is listed``. A checksum, never
        ``hash``: Python salts ``hash`` per process, and a step keeps its id in every process."""
        return zlib.crc32(recorded_name.encode("utf-8")) & _STEP_CHECKSUM_MASK

    @classmethod
    def parse(cls, text: str) -> Optional["StepId"]:
        """The step id text spells; none for the id of any other node."""
        practice, phase, rest = (text.split(":", 2) + ["", ""])[:3]
        file, _, named = rest.partition(":")
        parts = named.split(":")
        if practice != "stories" or phase not in STEP_TYPES or len(parts) < 2 or not parts[-1].isdigit():
            return None
        if len(parts) > 2 and parts[-2].isdigit():
            return cls(phase, file, ":".join(parts[:-2]), int(parts[-2]), int(parts[-1]) - 1)
        return cls(phase, file, ":".join(parts[:-1]), int(parts[-1]))


class StoryTree:  # id:cl-m57mya
    """The story map as the graph holds it: each epic's sub-epics and stories, each story's scenarios, each scenario's
    steps, and the epic, story, scenario, or area above any of them, read through the edges Stories records and the facts
    each node saves. It answers the same for the objects a read parsed and for the plain nodes of a graph opened from its
    save, so every reader of Stories' nodes, in this practice or another, asks it rather than a parsed object's
    attributes."""

    def __init__(self, stories: PracticeReading) -> None:
        self.stories = stories
        # The story files of the root last asked about, made once per root: making them resolves the project folder on
        # disk, which asked once for every file of every story made one story map edit take a minute.
        self._story_files: tuple[object, ProjectStoryFiles] | None = None

    @staticmethod
    def of_graph(graph: Graph) -> Optional["StoryTree"]:
        """The story tree of the Stories practice graph reads; none while it reads no Stories."""
        from cdd_guidance.practices.stories.model.story_map import StoryNode

        # The practice names itself on its model when its module is imported, so the model never imports it back.
        stories = graph.practices.loaded(StoryNode.practice_class)
        return stories.reading.story_tree if stories is not None else None

    @property
    def _edges(self):
        return self.stories.graph.edges

    ## the map, top down

    def epic_of(self, node: Node) -> Optional[Node]:
        """The epic of the story map whose tree holds node, the outermost found up the graph's own edges; none for a
        node under no epic."""
        epic = None
        above = self._edges.direct_parent(node)
        while above is not None:
            epic = above if self.is_epic(above) else epic
            above = self._edges.direct_parent(above)
        return epic

    def story_map_files(self) -> list[Path]:
        """The story map files the graph read the map's epics from, each once, in the order the map lists its epics:
        the files a reader opens to see the map, as paths under the practice's root."""
        tops = self._below(self.stories.in_graph.root, "decomposedInto", EPIC_TYPES)
        files = [epic.source.file for epic in tops if epic.source is not None and epic.source.file and is_story_map_file(epic.source.file)]
        return [Path(self.stories.root) / file for file in dict.fromkeys(files)]

    def sub_epics(self, epic: Node) -> list[Node]:
        """The sub-epics directly under epic, in the order the map lists them."""
        return self._below(epic, "decomposedInto", EPIC_TYPES)

    def stories_under(self, epic: Node) -> list[Node]:
        """The stories directly under epic or a sub-epic, in the order the map lists them."""
        return self._below(epic, "decomposedInto", ("Story",))

    def scenarios(self, story: Node) -> list[Node]:
        """The story's scenarios, in the order its story test or map lists them."""
        return self._below(story, "scenarios", ("Scenario",))

    def steps(self, scenario: Node) -> list[Node]:
        """The scenario's own steps, without the steps chained onto them, in order."""
        return [edge.child for edge in self._edges.from_parent("steps", scenario)]

    def written_steps(self, scenario: Node) -> list[Node]:
        """The scenario's steps in the order it writes them: each of its own steps, then the steps chained onto it."""
        return [found for step in self.steps(scenario) for found in self._chain_of(step)]

    def _chain_of(self, step: Node) -> list[Node]:
        return [step, *(found for edge in self._edges.from_parent("ands", step) for found in self._chain_of(edge.child))]

    def holds_file(self, file: str) -> bool:
        """Whether the graph holds a node Stories read from file, named from the practice's root."""
        return any(node.source is not None and node.source.file == file for node in self.stories.in_graph.nodes())

    @property
    def folders_read(self) -> list[Path]:
        """The folders a file of Stories may be named from, each once: the folder the graph reads, the folder Stories is
        read from, which the graph names each node's file from, then each folder its session names for it, such as the
        scenarios fidelity's own root (``PracticeReading.folders_read``). A link written by a read of one of them names
        its file from there."""
        folders = [self.stories.graph.scope.folder, self.stories.in_graph.source_root, *self.stories.folders_read]
        return list(dict.fromkeys(Path(folder).resolve() for folder in folders if folder))

    def is_there(self, file: str) -> bool:
        """Whether file, named from any folder Stories may be named from (*folders_read*), is there."""
        return bool(self._located(file))

    def files_named(self, file: str) -> list[str]:
        """Each file there that file, named from a folder Stories may be named from (*folders_read*), is, named as the
        graph names its files: from the folder Stories is read from. None when file is under none of them."""
        root = Path(self.stories.in_graph.source_root or ".").resolve()
        return list(dict.fromkeys(path.relative_to(root).as_posix() for path in self._located(file) if root in path.parents))

    def _located(self, file: str) -> list[Path]:
        return [path for path in ((folder / file).resolve() for folder in self.folders_read) if path.is_file()]

    def every_step(self) -> list[Node]:
        """Every step the Stories graph holds, a Given, When, Then, or plain Step, with the steps chained onto them."""
        return [node for node in self.stories.in_graph.nodes() if self.is_step(node)]

    def examples(self) -> list[Node]:
        """Every example the Stories graph holds."""
        return self.stories.in_graph.nodes("Example")

    def examples_by_file(self) -> dict[str, list[Node]]:
        """The examples by the story file each is recorded for, the file of each scenario or background whose
        ``examples`` edge holds it, though an examples module declares it: a step means its own file's."""
        by_file: dict[str, dict[str, Node]] = {}
        for holder in self.stories.in_graph.nodes():
            if holder.type in LINKED_TYPES["Scenario"] and holder.source is not None:
                for edge in self._edges.from_parent("examples", holder):
                    by_file.setdefault(holder.source.file, {})[edge.child.node_id] = edge.child
        return {file: list(held.values()) for file, held in by_file.items()}

    ## the map, bottom up

    def scenario_of(self, step: Node) -> Optional[Node]:
        """The scenario step sits in, found up the graph's own edges; none for a step outside one."""
        return self._above(step, ("Scenario",))

    def story_of(self, node: Node) -> Optional[Node]:
        """The story node sits under, found up the graph's own edges; none for a node under no story."""
        return self._above(node, ("Story",))

    def background_steps(self, story: Optional[Node]) -> list[Node]:
        """The steps of story's Background; none for a story that writes none."""
        if story is None:
            return []
        return [step for background in self._below(story, "background", ("Background",)) for step in self.steps(background)]

    def story_tests(self, story: Node) -> list[str]:
        """The story tests in code that write story's scenarios, as the graph names their files: each file the places of
        the story, its scenarios and its backgrounds name (``Node.places``) that the practice reads as a story test in
        code, in the order first found. A story whose scenarios only markdown writes has none."""
        nodes = [story, *self.scenarios(story), *self._below(story, "background", ("Background",))]
        files = (place.file for node in nodes for place in node.places.values())
        return list(dict.fromkeys(file for file in files if file and self._is_story_test(file)))

    def _is_story_test(self, file: str) -> bool:
        return self._files_of_root().reader_of(Path(file)) is not None

    def _files_of_root(self) -> ProjectStoryFiles:
        root = self.stories.root
        if self._story_files is None or self._story_files[0] != root:
            self._story_files = (root, self.stories.practice.story_files(root))
        return self._story_files[1]

    def area_of(self, node: Node) -> Node:
        """The nearest sub-epic or epic above node; for a node under none, the topmost node above it, its story."""
        above = node
        while not self.is_epic(above):
            parent = self._edges.direct_parent(above)
            if parent is None:
                return above
            above = parent
        return above

    ## a step

    def is_step(self, node: Node) -> bool:
        """Whether node is a step, recorded as the Given, When, or Then it is, or as a Step with none of them."""
        return node.type in STEP_TYPES

    def is_epic(self, node: Node) -> bool:
        """Whether node is an epic of the story map, recorded as an Epic, or as a SubEpic under another epic."""
        return node.type in EPIC_TYPES

    def step_text(self, step: Node) -> str:
        """The step's words after its keyword."""
        return str(step.get_fact("text") or step.name)

    def step_phase(self, step: Node) -> str:
        """given, when, or then; an And or But line carries the phase of the line it continues."""
        return str(step.get_fact("phase") or "")

    def step_body(self, step: Node) -> str:
        """The step's own text and the body its story test gives it."""
        return f"{step.name}\n{step.get_fact('body_text') or ''}"

    ## how a node is named elsewhere

    @staticmethod
    def key_of(node: Node) -> str:
        """The key another practice lists a Stories node by: the story's name, then its scenario's, then the step's
        text. It reads the node's type, its saved facts, and the edges of the node's own graph, so a Stories node read
        back from a saved graph, or drawn on another graph, has the key the story object it was read from has."""
        if node.type == "Story":
            return node.name
        if node.type in STEP_TYPES:
            scenario = _ancestor(node, LINKED_TYPES["Scenario"])
            parts = [_story_name(scenario), scenario.name if scenario is not None else "", node.get_fact("text") or node.name]
        else:
            parts = [_story_name(node), node.name]
        return KEY_SEPARATOR.join(part for part in parts if part)

    def nodes_keyed(self, kind: str, key: str) -> list[Node]:
        """The Stories nodes of a link of kind whose key is key."""
        return [node for node_type in LINKED_TYPES[kind] for node in self.stories.in_graph.nodes(node_type) if self.key_of(node) == key]

    def written_nodes(self) -> "WrittenStoryNodes":
        """The Stories nodes by the file each was read from, read now, for a run of links that each name a file and a
        heading: keep it for the run, since the map does not change during it."""
        return WrittenStoryNodes(self)

    def _below(self, parent: Node, kind: str, node_types: Sequence[str]) -> list[Node]:
        return [edge.child for edge in self._edges.from_parent(kind, parent) if edge.child.type in node_types]

    def _above(self, node: Node, node_types: Sequence[str]) -> Optional[Node]:
        above = self._edges.direct_parent(node)
        while above is not None and above.type not in node_types:
            above = self._edges.direct_parent(above)
        return above


class WrittenStoryNodes:  # id:cl-c67vzh
    """The Stories nodes of one graph by the file each was read from, so a link written as a file and a heading leads to
    the node written there: the node read from the heading the link names (for a story read from the story map, the
    heading of its story file names it too, through the scenarios read under that heading). A file Stories did not read
    and a heading no node was read from lead to no node; neither is an error. A link that names no heading leads to no
    node: no node is found by its key. A step has no heading of its own: it is its scenario's step at a place, counted
    from 1 in the order the scenario writes its steps (*steps_of*, *place_of*)."""

    def __init__(self, tree: StoryTree) -> None:
        self._tree = tree
        self._documents: dict[Path, MarkdownText] = {}

    def node_written_at(self, kind: str, target: str, written_in: Sequence[Path] = ()) -> Optional[Node]:
        """The one story or scenario (kind) that target, a file and a ``#heading``, names, its path taken from each
        folder of written_in in turn, then from the folders the graph reads; none when it names no node, names no
        heading, or names more than one node."""
        path, _mark, heading = target.partition(_ANCHOR_MARK)
        file = self._file_named(path, written_in)
        lines = self._document(file).anchored_lines(heading) if file is not None and heading else None
        found = self._under_heading(kind, self._nodes_by_file[file], lines) if lines is not None else []
        return found[0] if len(found) == 1 else None

    def node_with_identity(self, kind: str, identity: str) -> Optional[Node]:
        """The one story, scenario or step (kind) carrying identity; none when no node of kind carries it."""
        found = [node for node_type in LINKED_TYPES[kind] for node in self._tree.stories.in_graph.nodes(node_type) if node.identity == identity]
        return found[0] if len(found) == 1 else None

    def steps_of(self, scenario: Node) -> list[Node]:
        """The scenario's steps, each at its place: in the order the scenario writes them, a step chained onto another
        just after it."""
        return self._tree.written_steps(scenario)

    def place_of(self, step: Node) -> int:
        """The step's place in its scenario, counted from 1 (*steps_of*)."""
        return self.steps_of(linked_node(step)).index(step) + 1

    def target_of(self, node: Node) -> str:
        """The file and ``#heading`` a link to node names, the file's path from the folder the graph reads: the heading
        node is read from, a step's being its scenario's; empty for a node read from no heading of a markdown file,
        such as a story test written in code or a story made on the graph, which no link can reach."""
        headed = linked_node(node)
        if headed is None or headed.source is None or not headed.source.file:
            return ""
        file = (Path(self._tree.stories.in_graph.source_root).resolve() / headed.source.file).resolve()
        if file not in self._nodes_by_file or file.suffix != ".md":
            return ""
        section = next((found for found in self._document(file).sections() if found.start_line == headed.source.start_line), None)
        return f"{Path(headed.source.file).as_posix()}{_ANCHOR_MARK}{section.anchor}" if section is not None else ""

    def _file_named(self, path: str, written_in: Sequence[Path]) -> Optional[Path]:
        named = ((folder / path).resolve() for folder in [*written_in, *self._read_folders])
        return next((file for file in named if file in self._nodes_by_file), None)

    def _under_heading(self, kind: str, nodes: list[Node], lines: tuple[int, int]) -> list[Node]:
        """The story or scenario (kind) read from the heading whose section is on lines."""
        headed = [node for node in nodes if node.source.start_line == lines[0]]
        if kind == "Story":
            return [node for node in headed if node.type == "Story"] or self._stories_written_in(nodes, lines)
        return [node for node in headed if node.type in LINKED_TYPES[kind]]

    def _stories_written_in(self, nodes: list[Node], lines: tuple[int, int]) -> list[Node]:
        """The stories whose scenarios are read from the section on lines: a story is read from the story map, and the
        heading of its story file holds its scenarios, so a link to that heading names the story they belong to."""
        within = [node for node in nodes if lines[0] <= node.source.start_line <= lines[1]]
        stories = {id(story): story for story in (_ancestor(node, ("Story",)) for node in within) if story is not None}
        return list(stories.values())

    def _document(self, file: Path) -> MarkdownText:
        if file not in self._documents:
            self._documents[file] = MarkdownText(file.read_text(encoding="utf-8"))
        return self._documents[file]

    @cached_property
    def _read_folders(self) -> list[Path]:
        """The folders a link's path is taken from when the file it is written in gives none: the folder the graph
        reads, the folder Stories reads, then each folder its session names for it (``StoryTree.folders_read``)."""
        return self._tree.folders_read

    @cached_property
    def _nodes_by_file(self) -> dict[Path, list[Node]]:
        root = Path(self._tree.stories.in_graph.source_root).resolve()
        by_file: dict[Path, list[Node]] = {}
        for node in self._tree.stories.in_graph.nodes():
            if node.source is not None and node.source.file:
                by_file.setdefault((root / node.source.file).resolve(), []).append(node)
        return by_file


def _story_name(node: Optional[Node]) -> str:
    story = _ancestor(node, ("Story",)) if node is not None else None
    return story.name if story is not None else ""


def linked_node(node: Node) -> Optional[Node]:
    """The node a link to node names by its heading or its identity: a step's scenario, as no format writes a step
    with a heading or an identity of its own, else node itself."""
    return _ancestor(node, LINKED_TYPES["Scenario"]) if node.type in STEP_TYPES else node


def _ancestor(node: Node, kinds: Sequence[str]) -> Optional[Node]:
    current = _parent(node)
    while current is not None and current.type not in kinds:
        current = _parent(current)
    return current


def _parent(node: Node) -> Optional[Node]:
    """The node above node: the parent its practice's tree gives it, else the one a direct edge of its graph hangs it
    under. A parent of another practice's tree is passed over: the explorer tree can hang a step chained onto another,
    which the Stories tree does not place, under the group of steps a screen shows, and the step's scenario is never
    found up that tree."""
    if node.parent is not None and node.parent.practice is node.practice:
        return node.parent
    return node.graph.edges.direct_parent(node) if node.practice is not None else None
