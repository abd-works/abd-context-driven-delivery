"""GraphStoryMap. The story map Stories files hold, read from the knowledge graph's Stories nodes rather than from the
files: the tree the Story UI shows, and the map a render draws, each epic and story carrying its links."""

from __future__ import annotations

import os
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from cdd_guidance.practices.stories.model.graph_story_links import GraphStoryLinks
from cdd_guidance.practices.stories.model.graph_story_parts import GraphStoryParts
from cdd_guidance.practices.stories.model.story_map import ACTORS_FACT, ESTIMATE_FACT, NOT_ON_STORY_MAP, STORY_KIND_FACT, Epic, Increment, Story, StoryMap, StoryNode, StoryType
from cdd_guidance.practices.stories.model.story_files_behind import StoryFilesBehind
from cdd_guidance.practices.stories.model.story_map_files import STORY_TESTS_FOLDER, is_story_map_file
from cdd_guidance.practices.stories.model.story_tree import StoryTree
from harness.annotations.name import Name

if TYPE_CHECKING:
    from harness.graph.graph import Node

# The epic a read of a markdown scenarios file by itself puts the sub-epic its ``Sub-epic:`` heading names under
# (``MarkdownStoryMap._scenario_document_epics``), so a node shown from such a file has the path an edit of it finds.
_SCENARIOS_FILE_EPIC = "Stories"


class GraphStoryMap:
    """*GraphStoryMap* is the story map Stories files hold, as the knowledge graph read them: the Stories nodes read
    from those files, or from the files under a folder among them, each under the nodes above it up to the nearest epic,
    in the order the graph's child lists give them and saying what their facts say (each part made by
    *GraphStoryParts*); for a story map, the increments of the thin slice beside it, each with the stories it delivers;
    for each story, the story tests in code that write its scenarios (``story_tests``); and on each epic and story, the
    links its node gives it (*GraphStoryLinks*).

    A read of one file by itself gives each node the same path, so a node shown here is the one an edit of that file
    finds: a story map's epics are its own, and a scenarios file's epic is the sub-epic over its stories, as its
    ``Sub-epic:`` heading names it."""

    def __init__(self, tree: StoryTree, paths: list[Path], project: Path) -> None:
        self._tree = tree
        self._parts = GraphStoryParts(tree)
        self._links = GraphStoryLinks(tree)
        self._root = Path(tree.stories.root).resolve()
        self._files = [_posix(os.path.relpath(Path(path).resolve(), self._root)) for path in paths]
        # The files, and the folders as the start of a file's path under them, asked of every node the graph holds of
        # Stories (``_holds``).
        self._file_set = set(self._files)
        self._folders = tuple(f"{path}/" for path in self._files)
        self._project = Path(project).resolve()
        self._edges = tree.stories.graph.edges
        # Each story made, by the id of the node it was made from, which an increment delivers.
        self._stories: dict[str, Story] = {}
        # The files of the graph's nodes the paths hold, each found once a node written there is kept.
        self._held: set[str] = set()
        # On a graph opened by names, the scenarios files of each story's folders, listed once a folder, for the stories
        # whose files the graph has not read yet; none on a graph that read every file.
        self._behind = StoryFilesBehind(tree.stories) if tree.stories.graph.reads.opened_by_names else None

    def story_map(self) -> StoryMap:
        """The story map the files hold, made from the graph's nodes; it holds no epic when the graph holds no node of
        them. Each story names its scenarios files: those the graph read its nodes from, and, on a graph opened by
        names, the markdown scenarios files of its own folder and its sub-epic's folder the graph has not read yet,
        found by listing those folders and reading none of them (StoryFilesBehind.scenarios_files_not_read), so the
        Story UI reads them when the story is opened."""
        shown = StoryMap()
        kept = self._kept()
        tops = [self._epic(top, kept) for top in self._tops(kept)]
        if any(is_story_map_file(file) for file in self._held):
            shown.epics.extend(tops)
            shown.increments.extend(self._increments())
        else:
            shown.epics.extend(self._as_scenarios_file_reads(self._in_written_order(self._with_unplaced(tops, kept))))
        return shown

    def _in_written_order(self, tops: list[Epic]) -> list[Epic]:
        """tops with the stories of each epic that holds a story the map does not hold in the order the files write
        them, as a read of the scenarios file by itself holds them: such a story sits under the epic its file's folders
        name, after the map's own stories there (``MarkdownStoryMap._keep_unplaced``)."""
        for epic in (part for top in tops for part in with_parts(top) if isinstance(part, Epic)):
            if any(self._is_off_the_map(story) for story in epic.stories):
                epic.stories = sorted(epic.stories, key=self._line_written)
        return tops

    def _is_off_the_map(self, story: Story) -> bool:
        node = self._parts.node_of(story)
        return node is not None and node.has_fact(NOT_ON_STORY_MAP)

    def take_now(self, edited: StoryNode, node: Node) -> bool:
        """Have edited, an epic, sub-epic or story of a map this reading of the graph made before, just renamed or added
        there, and each part under it, take what the graph holds of it now from node, its node: its path, its node's id
        and its links. Only those parts are made again, not the whole map (card 2f5349326f11); whether the graph holds
        edited and each part under it as the map does, by kind and name, and so each took it."""
        if not self._tree.is_epic(node) and node.type != "Story":
            return False
        kept = self._kept()
        made = self._epic(node, kept) if self._tree.is_epic(node) else self._story(node, kept)
        held_parts, parts_now = with_parts(edited), with_parts(made)
        if [(held.semantic_type(), held.name) for held in held_parts] != [(now.semantic_type(), now.name) for now in parts_now]:
            return False
        for held, now in zip(held_parts, parts_now):
            held.node_id, held.read_path, held.node_links = now.node_id, now.read_path, now.node_links
        return True

    def take_places(self, shown: StoryMap) -> None:
        """Have each epic and story of shown, a map this reading of the graph made before, take the line its node is on
        now, which a story or epic added or removed above it moved, and the number a map made from the graph gives it: a
        top epic its place, and none for a part under one, which the graph orders by where it is written."""
        in_graph = self._tree.stories.in_graph
        for part in (part for top in shown.epics for part in with_parts(top) if isinstance(part, (Epic, Story))):
            node = in_graph.node(part.node_id)
            part.sequential_order = 0
            if node is not None and part.node_links is not None:
                part.node_links = self._links.entry_now(part.node_links, node)
        for place, top in enumerate(shown.epics, start=1):
            top.sequential_order = place

    def node_of(self, part: StoryNode) -> Node | None:
        """The node part, an epic or story of a map this made, was made from; none for a part it did not make."""
        return self._parts.node_of(part)

    def on_their_map(self) -> StoryMap:
        """The stories the files write, each under every epic above it on the story map, up to the map's own epics: the
        map a render from story tests in code, or of scenarios files to code, draws, which names each story test's
        folders for its epic and sub-epic. A story the map does not hold sits under the sub-epic its file's other
        stories sit in, else under one named for the folder the file sits in."""
        shown = StoryMap()
        kept = self._kept(to_the_top=True)
        shown.epics.extend(self._with_unplaced([self._epic(top, kept) for top in self._tops(kept)], kept))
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
            tops = [self._epic_of_folder(kept)]
        holder = tops[0]
        holder.stories = sorted([*holder.stories, *unplaced], key=self._line_written)
        return tops

    def _epic_of_folder(self, kept: set[str]) -> Epic:
        """The epic the file's folder names, which holds the stories the scenarios file writes that the map does not:
        the epic or sub-epic the graph holds at the path of the folders the file sits in under ``story_tests``, or of
        the folder above when the last is a story's own, standing on its node, so a page names it by the path an edit
        finds. A sub-epic emptied of its stories on the map was otherwise an epic made for the folder, standing on no
        node, at a path of its name alone, which every remove, move and comment of it then missed (issue 296). An epic
        named for the folder, from no node, when the graph holds none there."""
        in_graph = self._tree.stories.in_graph
        paths = _folder_paths(self._files[0])
        # The folder above is the epic's only when the last folder is a story's own, which the graph holds a story at:
        # a sub-epic's folder the map holds none of sits under its epic, which would otherwise take its stories.
        for path in paths if any(node.type == "Story" for node in in_graph.nodes_at_path(paths[0] if paths else "")) else paths[:1]:
            held = [node for node in in_graph.nodes_at_path(path) if self._tree.is_epic(node)]
            if held:
                return self._epic(held[0], kept)
        folder = PurePosixPath(self._files[0]).parent.name
        return Epic(" ".join(word.capitalize() for word in Name(folder).words))

    def _line_written(self, story: Story) -> int:
        """The first line of the file that writes story or one of its scenarios."""
        node = self._parts.node_of(story)
        written = [node, *(scenario for scenario in self._tree.scenarios(node) if self._written_here(scenario))]
        lines = [line for each in written for line in self._lines_here(each)]
        return min(lines) if lines else 0

    def _lines_here(self, node: Node) -> list[int]:
        own = [node.source.start_line] if self._holds(node.source.file) else []
        return own + [place.line for place in node.other_places if self._holds(place.file)]

    def _as_scenarios_file_reads(self, tops: list[Epic]) -> list[Epic]:
        """tops as a read of the scenarios file by itself holds them: a sub-epic under the epic that read puts it in,
        an epic as it is. An epic made for the folder the file sits in, from no node, is a sub-epic."""
        sub_epics = [top for top in tops if self._made_as_sub_epic(top)]
        if not sub_epics:
            return tops
        holder = Epic(_SCENARIOS_FILE_EPIC)
        holder.written = False
        holder.epics.extend(sub_epics)
        return [holder, *(top for top in tops if top not in sub_epics)]

    def _made_as_sub_epic(self, epic: Epic) -> bool:
        node = self._parts.node_of(epic)
        return node is None or node.type == "SubEpic"

    ## which nodes the file holds

    def _kept(self, to_the_top: bool = False) -> set[str]:
        """The ids of the nodes written in the files and of the nodes above each, up to the nearest epic, or to the
        map's own epics when to_the_top; each file a node is written in is held."""
        kept: set[str] = set()
        # Only the nodes that name a line of one of the files are asked, not every node of Stories (card 2f5349326f11).
        for node in self._tree.stories.in_graph.naming_lines_where(self._holds):
            written = self._files_written(node)
            if not written:
                continue
            self._held.update(written)
            above: Node | None = node
            while above is not None and above.node_id not in kept:
                kept.add(above.node_id)
                above = None if self._tree.is_epic(above) and not to_the_top else self._edges.direct_parent(above)
        return kept

    def _written_here(self, node: Node) -> bool:
        """Whether one of the files is node's own, or one of the other places it is written."""
        return bool(self._files_written(node))

    def _files_written(self, node: Node) -> list[str]:
        """Each of the files that is node's own or one of the other places it is written."""
        files = [node.source.file if node.source is not None else "", *(place.file for place in node.other_places)]
        return [_posix(file) for file in files if self._holds(file)]

    def _holds(self, file: str | None) -> bool:
        """Whether file, named as the graph names it, is one of the files or sits under one of the folders."""
        written = _posix(file)
        return bool(written) and (written in self._file_set or written.startswith(self._folders))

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

    ## the epics, stories and increments, made from what the graph holds

    def _epic(self, node: Node, kept: set[str]) -> Epic:
        epic = self._parts.made(Epic(node.name), node)
        epic.estimate = str(node.facts.get(ESTIMATE_FACT) or "")
        epic.node_links = self._links.of(node)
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
        story = self._parts.made(Story(node.name, story_type=StoryType(node.facts.get(STORY_KIND_FACT) or StoryType.USER.value)), node)
        story.actors = list(node.facts.get(ACTORS_FACT) or [])
        if node.has_fact(NOT_ON_STORY_MAP):
            # Only its scenarios file or story test writes it, so a write of the map leaves it out (issue 296).
            story.set_fact(NOT_ON_STORY_MAP, True)
        tests, scenarios_files = self._tree.tests_and_scenarios_files(node)
        story.node_links = self._links.of(node, tests)
        story.story_test_files = [self._from_project(file) for file in tests]
        story.scenarios_file_paths = [self._from_project(file) for file in [*scenarios_files, *self._scenarios_files_not_read(node)]]
        for place, scenario in enumerate(self._tree.scenarios(node), start=1):
            if scenario.node_id in kept:
                story.scenarios.append(self._parts.scenario(scenario, place))
        story.backgrounds = [self._parts.background(edge.child) for edge in self._edges.from_parent("background", node) if edge.child.node_id in kept]
        for example in self._parts.shared_examples(node):
            if example.node_id in kept:
                story.examples[example.name] = example
        self._stories[node.node_id] = story
        return story

    def _scenarios_files_not_read(self, story: Node) -> list[str]:
        """The scenarios files story's folders hold that the graph has not read yet, named as the graph names its files:
        the Story UI reads each when the story is opened, and shows the story only from a file that holds it, by its
        path (*StoryFilesBehind*)."""
        if self._behind is None:
            return []
        return [_posix(os.path.relpath(file, self._root)) for file in self._behind.scenarios_files_not_read(story)]

    def _increments(self) -> list[Increment]:
        """The increments read from the thin slice beside each story map held, each delivering the stories made for the
        map and retiring those it names."""
        folders = {PurePosixPath(file).parent for file in self._held if is_story_map_file(file)}
        made = []
        for edge in self._edges.from_parent("increments", self._tree.stories.in_graph.root):
            node = edge.child
            if PurePosixPath(_posix(node.source.file)).parent not in folders:
                continue
            increment = self._parts.made(Increment(node.name), node)
            increment.stories = self._related(node, "stories")
            increment.retires = self._related(node, "retires")
            made.append(increment)
        return made

    def _related(self, increment: "Node", edge: str) -> list:
        """The stories made for the map that the increment's node relates to by edge."""
        return [self._stories[related.child.node_id] for related in self._edges.from_parent(edge, increment) if related.child.node_id in self._stories]

    def _from_project(self, file: str) -> str:
        """file, named as the graph names it, named from the project."""
        return os.path.relpath(self._root / file, self._project).replace("\\", "/")


def with_parts(part: StoryNode) -> list[StoryNode]:
    """part and every part under it, each before the parts under it, in map order."""
    found: list[StoryNode] = []
    pending = [part]
    while pending:
        each = pending.pop()
        found.append(each)
        pending.extend(reversed(each.parts))
    return found


def _folder_paths(file: str) -> list[str]:
    """The paths an epic holding the stories of file, a story file, may be at: the folders file sits in under
    ``story_tests``, then those without the last, which is a story's own folder when the file is a story's; none for a
    file outside ``story_tests``, whose folders name no epic."""
    folders = PurePosixPath(_posix(file)).parent.parts
    if STORY_TESTS_FOLDER not in folders:
        return []
    under = list(folders[len(folders) - folders[::-1].index(STORY_TESTS_FOLDER):])
    return ["/".join(under[:count]) for count in (len(under), len(under) - 1) if count > 0]


def _posix(file: str | None) -> str:
    return (file or "").replace("\\", "/")
