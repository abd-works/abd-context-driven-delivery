"""StoryPartFiles. The files the parts of each story were read from, and the stories with a part in each file, as the
graph holds them: what a refresh of a story file reads with it (*StoriesReadAgain*)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Iterable, Iterator

from cdd_guidance.practices.stories.model.story_map import CODE_FILE_FACT, HEADED_IN_FACT, NOT_ON_STORY_MAP, OTHER_CODE_FILES_FACT
from cdd_guidance.practices.stories.model.story_map_files import may_hold_scenarios

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.practice_reading import PracticeReading

# The node types the story map writes, which a refresh of story tests alone never drops.
MAP_TYPES = ("Epic", "SubEpic", "Story", "Increment")
# The node types that are no part of a story: those the map writes, the practice's root and the file nodes.
_NO_PART_TYPES = (*MAP_TYPES, "Practice", "File")


class StoryPartFiles:
    """The files the parts of a story were read from: the files of every node under it, and of every node an edge from
    it or one of those reaches; each file the story is headed in, such as a story test whose scenarios all merged into
    those another file writes, so no node of them is read from it; and, for a story no map holds, the file that story
    itself was read from. An example a scenario takes from an examples module, a file no story is written in, is placed
    at its declaration there but named by the story file that uses it (``Example.record``), so the module is none of the
    story's files: a read of the story's files takes the example back by its identity
    (``StoriesReadAgain.examples_placed_apart``), and a refresh of the module itself reads every story again
    (``StoriesReadAgain.files_with``). Taken as the story's, the module closed over every story of its sub-epic whose
    story test imports it, nine files read again for one scenarios file reworded (card 3f1a7a65122c). An example a story
    node holds keeps the module among its files, since the story node, read from the map, is kept and would keep the
    example as its own.

    A story's files are found down its own nodes, and a file's stories up from the nodes read from it, so a refresh of
    one story test asks only the stories it reaches: walking every node and edge of Stories to find every story's files
    took 0.16 s of a scenarios step reworded by hand on this repository (card 6a49c46a2354)."""

    def __init__(self, reading: "PracticeReading", root: Path) -> None:
        self._reading = reading
        self._in_graph = reading.in_graph
        self._tree = reading.story_tree
        self._root = root
        self._story_files = reading.practice.story_files(root)
        # Whether each file is one a story is written in, and the files of each story, each worked out once.
        self._written_in: dict[str, bool] = {}
        self._files: dict[int, set[str]] = {}

    def stories_in(self, files: Iterable[str]) -> dict[int, "Node"]:
        """The stories with a part read from one of files, each named from the practice's root, by the node's ``id``."""
        found = (story for file in files for node in self._parts_read_from(file) for story in self._stories_of(node))
        return {id(story): story for story in found}

    def closed_over(self, stories: dict[int, "Node"]) -> set[str]:
        """The files of the parts of stories, and of every story with a part in one of those files, until no story adds
        a file."""
        read: set[str] = set()
        asked = dict(stories)
        waiting = list(stories.values())
        while waiting:
            added = self.files_of(waiting.pop()) - read
            read |= added
            for key, story in self.stories_in(added).items():
                if key not in asked:
                    asked[key] = story
                    waiting.append(story)
        return read

    def files_of(self, story: "Node") -> set[str]:
        """The files the parts of story were read from, those it is headed in, and its own when no map holds it."""
        if id(story) not in self._files:
            edges = self._in_graph.edge_index
            under = list(self._under(story))
            reached = [edge.child for node in (story, *under) for edge in edges.leaving(node)]
            own = headed_in(story) | ({story.source.file} if story.has_fact(NOT_ON_STORY_MAP) else set())
            self._files[id(story)] = own | {file for node in [*under, *reached] if self._is_part(node) for file in self._files_read_for(node)}
        return self._files[id(story)]

    def _under(self, node: "Node") -> Iterator["Node"]:
        """Every node the practice's direct edges hang under node."""
        edges = self._in_graph.edge_index
        for child in edges.direct_children(node):
            if edges.direct_parent(child) is node:
                yield child
                yield from self._under(child)

    def _parts_read_from(self, file: str) -> list["Node"]:
        """The parts of stories read from file."""
        return [node for node in self._in_graph.naming_lines_of(file) if self._is_part(node) and file in self._files_read_for(node)]

    def _stories_of(self, part: "Node") -> list["Node"]:
        """The stories part belongs to: the one it sits under, and each with an edge from it, or from a node under it, to
        part."""
        reaching = [edge.parent for edge in self._in_graph.edge_index.reaching(part)]
        found = [self._tree.story_of(part), *(node if node.type == "Story" else self._tree.story_of(node) for node in reaching)]
        return [story for story in found if story is not None]

    def _is_part(self, node: "Node") -> bool:
        return node.practice is self._reading.practice and node.type not in _NO_PART_TYPES

    def _files_read_for(self, part: "Node") -> set[str]:
        """The files part was read from that are its story's: an example placed in a file no story is written in has
        none there, unless a story node holds it."""
        files = files_read_from(part)
        if part.type == "Example" and not all(map(self._is_written_in, files)) and not self._held_by_a_story(part):
            return {file for file in files if self._is_written_in(file)}
        return files

    def _is_written_in(self, file: str) -> bool:
        """Whether file, named from the practice's root, is one a story is written in: a story test in code or a markdown
        file scenarios may be written in, as ``StoriesReadAgain.files_with`` tells them."""
        if file not in self._written_in:
            path = self._root / file
            self._written_in[file] = self._story_files.reader_of(path) is not None or may_hold_scenarios(path)
        return self._written_in[file]

    def _held_by_a_story(self, example: "Node") -> bool:
        """Whether a story node, read from the story map, holds example under it."""
        holder = self._in_graph.edge_index.direct_parent(example)
        return holder is not None and holder.type == "Story"


def headed_in(story: "Node") -> set[str]:
    """The files story is headed in, other than the one it was read from."""
    return {file for file, _line in story.get_fact(HEADED_IN_FACT) or []} if story.has_fact(HEADED_IN_FACT) else set()


def files_read_from(node: "Node") -> set[str]:
    """The files node was read from: its own and, for a scenario markdown and code both write, each file in code."""
    own = {node.source.file} if node.source is not None and node.source.file else set()
    # The scenario keeps its story test as its own fact: asking its ancestors would place every explorer tree.
    if node.type != "Scenario" or not node.has_fact(CODE_FILE_FACT):
        return own
    return own | {node.get_fact(CODE_FILE_FACT)} | set(node.get_fact(OTHER_CODE_FILES_FACT) if node.has_fact(OTHER_CODE_FILES_FACT) else [])
