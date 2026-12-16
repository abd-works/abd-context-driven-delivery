"""StoryTree. The story map as the graph holds it, which every reader of Stories' nodes asks, in this practice or another:
the one definition of which node types are steps and epics, how a node is keyed, and which node a path names."""

from __future__ import annotations

import zlib
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Optional, Sequence


from cdd_guidance.practices.stories.model.story_map_files import is_story_map_file

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.graph.practice_reading import PracticeReading

    from cdd_guidance.practices.stories.model.names_written import NamesWritten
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


class StoryTree:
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
        # Whether each file the root last asked about holds a story test in code, by its name: told by its name and
        # place alone, so it stays true while the root does, and a map shown again asks none of them again.
        self._story_tests_by_file: dict[str, bool] = {}
        # The links of the map last made from this tree (*GraphStoryLinks*), which sets itself here.
        self.story_links: GraphStoryLinks | None = None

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

    def order_of(self, story: Node) -> str:
        """Where story comes on the story map, as a story test's ``Orders:`` line writes it: the map, the place of each
        epic above the story among the epics beside it, counted from 0, then the story's among its epic's, from 1."""
        epic = self._edges.direct_parent(story)
        places = [self.stories_under(epic).index(story) + 1] if epic is not None else [1]
        while epic is not None and self.is_epic(epic):
            above = self._edges.direct_parent(epic)
            # A top epic's parent is the practice's node, or none in a graph that draws no edge to it.
            beside = self.sub_epics(above if above is not None else self.stories.in_graph.root)
            places.append(beside.index(epic) if epic in beside else 0)
            epic = above
        return ".".join(str(place) for place in [0, *reversed(places)])

    def steps_under(self, epic: Node) -> list[Node]:
        """Every step under epic: of each story under it or under a sub-epic at any depth, each step of its Background
        and of its scenarios, with the steps chained onto them."""
        steps: list[Node] = []
        waiting = [epic]
        while waiting:
            above = waiting.pop()
            waiting.extend(self.sub_epics(above))
            for story in self.stories_under(above):
                held = [*self._below(story, "background", ("Background",)), *self.scenarios(story)]
                steps.extend(step for scenario in held for step in self.written_steps(scenario))
        return steps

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

    @cached_property
    def names_written(self) -> "NamesWritten":
        """The steps, examples and scenarios by each name their code writes, kept from one refresh to the next
        (*NamesWritten*)."""
        # Imported here: the index reads the tree's node types, so this module cannot import it at its top.
        from cdd_guidance.practices.stories.model.names_written import NamesWritten

        return NamesWritten(self)

    def holds_file(self, file: str) -> bool:
        """Whether the graph holds a node Stories read from file, named from the practice's root."""
        return any(node.source is not None and node.source.file == file for node in self.stories.in_graph.nodes())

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

    def tests_and_scenarios_files(self, story: Node) -> tuple[list[str], list[str]]:
        """story's story tests in code, each file that writes the story, its scenarios or its backgrounds
        (*files_writing*) that the practice reads as a story test in code, and its markdown scenarios files, each such
        file that is neither a story map nor a story test; from one walk of the nodes that write it, since the map made
        from the graph asks both of every story it shows. A story only markdown writes has no story test, and one only
        the map or code writes has no scenarios file."""
        tests, scenarios = [], []
        for file in self.files_writing(story):
            if self._is_story_test(file):
                tests.append(file)
            elif file.lower().endswith(".md") and not is_story_map_file(file):
                scenarios.append(file)
        return tests, scenarios

    def files_writing(self, story: Node) -> list[str]:
        """Each file that writes story, its scenarios or its backgrounds, as the graph names its files, in the order
        first found: each node's own file, then the other places it is written in (``Node.other_places``)."""
        files: list[str] = []
        for node in [story, *self.scenarios(story), *self._below(story, "background", ("Background",))]:
            if node.source is not None and node.source.file:
                files.append(node.source.file)
            files.extend(place.file for place in node.other_places if place.file)
        return list(dict.fromkeys(files))

    def _is_story_test(self, file: str) -> bool:
        files = self._files_of_root()
        held = self._story_tests_by_file.get(file)
        if held is None:
            held = self._story_tests_by_file[file] = files.reader_of(Path(file)) is not None
        return held

    def _files_of_root(self) -> ProjectStoryFiles:
        root = self.stories.root
        if self._story_files is None or self._story_files[0] != root:
            self._story_files = (root, self.stories.practice.story_files(root))
            self._story_tests_by_file = {}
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

    def linked_at(self, kind: str, path: str) -> Optional[Node]:
        """The story, scenario or step (kind) at path (``Node.path``), matched exactly; none when no node of kind is
        there. A link from another practice names its node so, never by its key or its words."""
        found = self.stories.in_graph.node_at_path(path) if path else None
        return found if found is not None and found.type in LINKED_TYPES[kind] else None

    def _below(self, parent: Node, kind: str, node_types: Sequence[str]) -> list[Node]:
        return [edge.child for edge in self._edges.from_parent(kind, parent) if edge.child.type in node_types]

    def _above(self, node: Node, node_types: Sequence[str]) -> Optional[Node]:
        above = self._edges.direct_parent(node)
        while above is not None and above.type not in node_types:
            above = self._edges.direct_parent(above)
        return above


def _story_name(node: Optional[Node]) -> str:
    story = _ancestor(node, ("Story",)) if node is not None else None
    return story.name if story is not None else ""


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
