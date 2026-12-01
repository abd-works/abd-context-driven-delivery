"""GraphStoryMap. The story map one Stories file holds, read from the knowledge graph's Stories nodes rather than from the
file: the tree the Story UI shows."""

from __future__ import annotations

import os
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from cdd_guidance.practices.stories.model.story_map import (
    STORY_KIND_FACT,
    Epic,
    Example,
    Increment,
    Scenario,
    Step,
    StepType,
    Story,
    StoryMap,
    StoryNode,
    StoryType,
)
from cdd_guidance.practices.stories.model.story_map_files import is_story_map_file
from cdd_guidance.practices.stories.model.story_tree import StoryTree
from harness.annotations.name import Name

if TYPE_CHECKING:
    from harness.graph.graph import Node

# The fact a story node keeps of what is written about it under its heading; the column of an example's row that names it.
_DESCRIPTION_FACT = "description_text"
_NAMING_COLUMN = "example"
# The epic a read of a markdown scenarios file by itself puts the sub-epic its ``Sub-epic:`` heading names under
# (``MarkdownStoryMap._scenario_document_epics``), so a node shown from such a file has the path an edit of it finds.
_SCENARIOS_FILE_EPIC = "Stories"


class GraphStoryMap:
    """*GraphStoryMap* is the story map one Stories file holds, as the knowledge graph read it: the Stories nodes read
    from that file, each under the nodes above it up to the nearest epic, in the order the graph's child lists give
    them and saying what their facts say; for a story map file, the increments of the thin slice beside it, each with
    the stories it delivers; and for each story, the story tests in code that write its scenarios (``story_tests``).

    A read of the file by itself gives each node the same path, so a node shown here is the one an edit of that file
    finds: a story map's epics are its own, and a scenarios file's epic is the sub-epic over its stories, as its
    ``Sub-epic:`` heading names it."""

    def __init__(self, tree: StoryTree, path: Path, project: Path) -> None:
        self._tree = tree
        self._root = Path(tree.stories.root).resolve()
        self._path = Path(path).resolve()
        self._file = os.path.relpath(self._path, self._root).replace("\\", "/")
        self._project = Path(project).resolve()
        self._edges = tree.stories.graph.edges
        # Each story made, by the id of the node it was made from, which an increment delivers.
        self._stories: dict[str, Story] = {}
        # Whether each epic made was made from a sub-epic, and the node each story was made from, by the made object's id.
        self._made_sub_epics: dict[int, bool] = {}
        self._story_nodes: dict[int, Node] = {}

    def story_map(self) -> StoryMap:
        """The story map the file holds, made from the graph's nodes."""
        shown = StoryMap()
        kept = self._kept()
        tops = [self._epic(top, kept) for top in self._tops(kept)]
        if is_story_map_file(self._path):
            shown.epics.extend(tops)
            shown.increments.extend(self._increments())
        else:
            shown.epics.extend(self._as_scenarios_file_reads(self._with_unplaced(tops, kept)))
        return shown

    def _with_unplaced(self, tops: list[Epic], kept: set[str]) -> list[Epic]:
        """tops with the stories the scenarios file writes that the story map does not hold, which the graph keeps
        under no epic: under the sub-epic its other stories sit in, else under a sub-epic named for the folder the file
        sits in, which a scenarios file is named after; the stories of that sub-epic in the order the file writes
        them."""
        unplaced = [self._story(node, kept) for node in self._tree.stories.in_graph.nodes("Story") if node.node_id in kept and self._edges.direct_parent(node) is None]
        if not unplaced:
            return tops
        if not tops:
            folder = Epic(" ".join(word.capitalize() for word in Name(PurePosixPath(self._file).parent.name).words))
            self._made_sub_epics[id(folder)] = True
            tops = [folder]
        holder = tops[0]
        holder.stories = sorted([*holder.stories, *unplaced], key=self._line_written)
        return tops

    def _line_written(self, story: Story) -> int:
        """The first line of the file that writes story or one of its scenarios."""
        node = self._story_nodes[id(story)]
        written = [node, *(scenario for scenario in self._tree.scenarios(node) if self._written_here(scenario))]
        lines = [line for each in written for line in self._lines_here(each)]
        return min(lines) if lines else 0

    def _lines_here(self, node: Node) -> list[int]:
        own = [node.source.start_line] if _posix(node.source.file) == self._file else []
        return own + [place.line for place in node.other_places if _posix(place.file) == self._file]

    def _as_scenarios_file_reads(self, tops: list[Epic]) -> list[Epic]:
        """tops as a read of the scenarios file by itself holds them: a sub-epic under the epic that read puts it in,
        an epic as it is."""
        sub_epics = [top for top in tops if self._made_sub_epics.get(id(top))]
        if not sub_epics:
            return tops
        holder = Epic(_SCENARIOS_FILE_EPIC)
        holder.epics.extend(sub_epics)
        return [holder, *(top for top in tops if top not in sub_epics)]

    ## which nodes the file holds

    def _kept(self) -> set[str]:
        """The ids of the nodes written in the file and of the nodes above each, up to the nearest epic."""
        kept: set[str] = set()
        for node in self._tree.stories.in_graph.nodes():
            if not self._written_here(node):
                continue
            above: Node | None = node
            while above is not None and above.node_id not in kept:
                kept.add(above.node_id)
                above = None if self._tree.is_epic(above) else self._edges.direct_parent(above)
        return kept

    def _written_here(self, node: Node) -> bool:
        """Whether the file is node's own, or one of the other places it is written."""
        if node.source is not None and _posix(node.source.file) == self._file:
            return True
        return any(_posix(place.file) == self._file for place in node.other_places)

    def _tops(self, kept: set[str]) -> list[Node]:
        """The kept epics no kept epic holds, in the order the map gives them."""
        tops: list[Node] = []
        pending = [edge.child for edge in self._edges.from_parent("decomposedInto", self._tree.stories.in_graph.root)]
        while pending:
            node = pending.pop(0)
            if not self._tree.is_epic(node):
                continue
            if node.node_id in kept:
                tops.append(node)
            else:
                pending = self._tree.sub_epics(node) + pending
        return tops

    ## the nodes, made from what the graph holds

    def _epic(self, node: Node, kept: set[str]) -> Epic:
        epic = _described(Epic(node.name), node)
        self._made_sub_epics[id(epic)] = node.type == "SubEpic"
        for edge in self._edges.from_parent("decomposedInto", node):
            child = edge.child
            if child.node_id not in kept:
                continue
            if self._tree.is_epic(child):
                epic.epics.append(self._epic(child, kept))
            elif child.type == "Story":
                epic.stories.append(self._story(child, kept))
        return epic

    def _story(self, node: Node, kept: set[str]) -> Story:
        story = _described(Story(node.name, story_type=StoryType(_own_fact(node, STORY_KIND_FACT) or StoryType.USER.value)), node)
        story.story_test_files = [self._from_project(file) for file in self._tree.story_tests(node)]
        for scenario in self._tree.scenarios(node):
            if scenario.node_id in kept:
                story.scenarios.append(self._scenario(scenario))
        self._stories[node.node_id] = story
        self._story_nodes[id(story)] = node
        return story

    def _scenario(self, node: Node) -> Scenario:
        scenario = _described(Scenario(node.name), node)
        scenario.is_outline = bool(_own_fact(node, "is_outline"))
        for step in self._tree.steps(node):
            scenario.steps.append(self._step(step))
        for edge in self._edges.from_parent("examples", node):
            if _own_fact(edge.child, "outline_row"):
                scenario.examples[edge.child.name] = self._example(edge.child)
        return scenario

    def _step(self, node: Node) -> Step:
        phase = str(_own_fact(node, "phase") or "")
        step = Step(str(_own_fact(node, "text") or node.name), StepType(phase) if phase else None)
        step.keyword = str(_own_fact(node, "keyword") or "")
        for edge in self._edges.from_parent("ands", node):
            step.ands = [*step.ands, self._step(edge.child)]
        return _described(step, node)

    def _example(self, node: Node) -> Example:
        row = dict(_own_fact(node, "row") or {})
        row.pop(_NAMING_COLUMN, None)
        return _described(Example(node.name, row), node)

    def _increments(self) -> list[Increment]:
        """The increments read from the thin slice beside the file, each delivering the stories made for the map."""
        folder = PurePosixPath(self._file).parent
        made = []
        for edge in self._edges.from_parent("increments", self._tree.stories.in_graph.root):
            node = edge.child
            if PurePosixPath(_posix(node.source.file)).parent != folder:
                continue
            increment = _described(Increment(node.name), node)
            increment.stories = [self._stories[delivered.child.node_id] for delivered in self._edges.from_parent("stories", node) if delivered.child.node_id in self._stories]
            made.append(increment)
        return made

    def _from_project(self, file: str) -> str:
        """file, named as the graph names it, named from the project."""
        return os.path.relpath(self._root / file, self._project).replace("\\", "/")


def _described(made: StoryNode, node: Node) -> StoryNode:
    made.description_text = str(_own_fact(node, _DESCRIPTION_FACT) or "")
    return made


def _own_fact(node: Node, key: str):
    """The fact node itself keeps under key; none when only a node above it does, since a description or a row is no
    node's but its own."""
    return node.get_fact(key) if node.has_fact(key) else None


def _posix(file: str | None) -> str:
    return (file or "").replace("\\", "/")
