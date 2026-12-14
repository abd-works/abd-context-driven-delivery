"""StoriesOffTheMap. The stories only story tests in code hold, which the story map has no story for: each sits under
the epics its test's folders name, some of them epics only such tests give. A refresh of one of their story tests reads
them again by themselves, with the others under the same epic of the map, and never with every story file of the
project."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Iterable

from cdd_guidance.practices.stories.model.story_map import NOT_ON_STORY_MAP
from cdd_guidance.practices.stories.model.story_map_files import is_story_map_file

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.practice_reading import PracticeReading

_EPIC_TYPES = ("Epic", "SubEpic")


class StoriesOffTheMap:
    """The stories off the map as the graph holds them. Each is held by the nearest epic or sub-epic above it that the
    story map writes, and those one epic holds are read again together: the parts that epic counts and the order they
    stand in then come out as a whole read gives them, from the story map and those story tests alone. Those no epic of
    the map holds, under top epics only story tests give, are read again together too, since the order of their story
    tests is the order they stand in."""

    def __init__(self, reading: "PracticeReading") -> None:
        self._in_graph = reading.in_graph
        self._edges = reading.graph.edges

    def holds(self, node: "Node") -> bool:
        """Whether node is one of these stories, or an epic or sub-epic only such stories give."""
        if node.type in _EPIC_TYPES:
            return self._is_given_by_story_tests(node)
        return node.type == "Story" and node.has_fact(NOT_ON_STORY_MAP) and self._edges.direct_parent(node) is not None

    def read_with(self, files: set[str]) -> dict[int, "Node"]:
        """The stories off the map a read of files, each named from the practice's root, reads again, by the node's
        ``id``: every one held by the epic that holds one read from files."""
        return self._held_by([self._holder_of(story) for story in self.stories() if story.source.file in files])

    def beside(self, paths: Iterable[str], stays: Callable[[str], bool] = lambda path: True) -> dict[int, "Node"]:
        """The stories off the map that a story a story test holds at each of paths, where the map has none, is read
        with, by the node's ``id``: those held by the nearest epic of the map above that path, or by none when the map
        has none above it. stays, whether the map still writes its epic at a path, for a map edited since the graph read
        it."""
        paths = list(paths)
        epics = {epic.path: epic for kind in _EPIC_TYPES for epic in self._in_graph.nodes(kind) if not self._is_given_by_story_tests(epic)} if paths else {}
        above = ([path for path in _paths_above(each) if path in epics and stays(path)] for each in paths)
        return self._held_by([epics[found[0]] if found else None for found in above])

    def holders_on_the_map(self, files: set[str]) -> list["Node"]:
        """The epics the story map writes that hold a story off the map read from files: a refresh that drops those
        stories counts the parts of their epics again."""
        holders = (self._holder_of(story) for story in self.stories() if story.source.file in files)
        return list({id(holder): holder for holder in holders if holder is not None}.values())

    def stories(self) -> list["Node"]:
        """Every story off the map."""
        return [story for story in self._in_graph.nodes("Story") if self.holds(story)]

    def _held_by(self, holders: list["Node | None"]) -> dict[int, "Node"]:
        wanted = {id(holder) for holder in holders}
        return {id(story): story for story in self.stories() if id(self._holder_of(story)) in wanted} if wanted else {}

    def _holder_of(self, story: "Node") -> "Node | None":
        """The nearest epic or sub-epic above story that the story map writes; none when only story tests give every epic
        above it."""
        above = self._edges.direct_parent(story)
        while above is not None and above.type in _EPIC_TYPES:
            if not self._is_given_by_story_tests(above):
                return above
            above = self._edges.direct_parent(above)
        return None

    def _is_given_by_story_tests(self, epic: "Node") -> bool:
        """Whether only story tests give epic, which is then read from one of them or from its folder, and no map names
        it."""
        return not is_story_map_file(epic.source.file or "")


def _paths_above(path: str) -> list[str]:
    """Each path above path, the nearest first."""
    names = path.split("/")
    return ["/".join(names[:count]) for count in range(len(names) - 1, 0, -1)]
