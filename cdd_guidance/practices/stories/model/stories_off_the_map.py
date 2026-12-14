"""StoriesOffTheMap. The stories only story tests in code hold, which the story map has no story for: each sits under
the epics its test's folders name, some of them epics only such tests give. A refresh of one of their story tests reads
them again by themselves, with the others under the same top epic, and never with every story file of the project."""

from __future__ import annotations

from typing import TYPE_CHECKING, Iterable

from cdd_guidance.practices.stories.model.story_map import NOT_ON_STORY_MAP
from cdd_guidance.practices.stories.model.story_map_files import is_story_map_file

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.practice_reading import PracticeReading

_EPIC_TYPES = ("Epic", "SubEpic")


class StoriesOffTheMap:
    """The stories off the map as the graph holds them. The stories off the map under one top epic are read again
    together: the parts each of its epics counts, the order they stand in and the evidence the epic shows then come out
    as a whole read gives them, from the story map and those story tests alone. The top epics only story tests give are
    read again together too, since the order of their story tests is the order they stand in."""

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
        ``id``: every one under the top epic of one read from files."""
        return self._under(self._tops_of(files))

    def beside(self, names: Iterable[str]) -> dict[int, "Node"]:
        """The stories off the map a story a story test now adds under the top epic each of names names is read with, by
        the node's ``id``: those under that epic, or under every top epic only story tests give when the map has none of
        the name."""
        tops = {epic.name: epic for epic in self._top_epics()}
        given = [epic for epic in tops.values() if self._is_given_by_story_tests(epic)]
        found: list[Node] = []
        for name in names:
            epic = tops.get(name)
            found.extend(given if epic is None or self._is_given_by_story_tests(epic) else [epic])
        return self._under(found)

    def top_epics_on_the_map(self, files: set[str]) -> list["Node"]:
        """The top epics the story map writes that hold a story off the map read from files: a refresh that drops those
        stories counts the parts of their epics again."""
        return [epic for epic in self._tops_of(files) if not self._is_given_by_story_tests(epic)]

    def _tops_of(self, files: set[str]) -> list["Node"]:
        tops = {id(top): top for story in self._stories() if story.source.file in files for top in [self._top_of(story)]}
        if any(self._is_given_by_story_tests(top) for top in tops.values()):
            tops.update((id(epic), epic) for epic in self._top_epics() if self._is_given_by_story_tests(epic))
        return list(tops.values())

    def _under(self, tops: list["Node"]) -> dict[int, "Node"]:
        wanted = {id(top) for top in tops}
        return {id(story): story for story in self._stories() if id(self._top_of(story)) in wanted} if wanted else {}

    def _stories(self) -> list["Node"]:
        return [story for story in self._in_graph.nodes("Story") if self.holds(story)]

    def _top_epics(self) -> list["Node"]:
        return [child for child in self._edges.direct_children(self._in_graph.root) if child.type == "Epic"]

    def _top_of(self, story: "Node") -> "Node":
        """The epic of the map's top layer story sits under, or the highest node above it when the graph holds no epic
        over it."""
        node = story
        while node.type != "Epic" and (above := self._edges.direct_parent(node)) is not None:
            node = above
        return node

    def _is_given_by_story_tests(self, epic: "Node") -> bool:
        """Whether only story tests give epic, which is then read from one of them or from its folder, and no map names
        it."""
        return not is_story_map_file(epic.source.file or "")
