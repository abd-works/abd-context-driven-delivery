"""DrawnMap. A story map as its drawings show it, part by part, and the part of it that holds one node drawn alone, so
the cells a removal takes off a drawing are found by rendering that part rather than the whole map (card 2f5349326f11)."""

from __future__ import annotations

from typing import Dict, Iterator, List, Optional, Tuple

from harness.guidance.practice_formats import DrawnPart

from cdd_guidance.practices.stories.model.story_map import Epic, Increment, Story, StoryMap

_DELIVERED, _RETIRED = "delivered", "retired"


class DrawnMap:
    """story_map as its drawings show it: the epics, sub-epics and stories on the map, then, when it is drawn as a thin
    slice (with_slice), each increment with the stories it delivers and retires."""

    def __init__(self, story_map: StoryMap, with_slice: bool) -> None:
        self._map = story_map
        self._with_slice = with_slice
        self._sliced = {story.name for increment in story_map.increments for story in [*increment.stories, *increment.retires]} if with_slice else set()

    def parts(self) -> Tuple[DrawnPart, ...]:
        """Every part a drawing shows, in map order, then each increment's: a story with its kind and actors, an epic
        with its estimate, each with how deep it is nested; a story on an increment by its place on the map and name. A
        thin slice shows, of the map, only the stories its increments name and whether an epic takes a column of its own
        (``ThinSliceLayout``), so an edit of a story no increment names changes nothing it shows."""
        parts: List[DrawnPart] = []
        for epic in self._map.epics:
            self._epic_parts(epic, 0, parts)
        if self._with_slice:
            for increment in self._map.increments:
                parts.append(DrawnPart("", increment.name))
                parts.extend(DrawnPart(story.read_path, story.name, (_DELIVERED,)) for story in increment.stories)
                parts.extend(DrawnPart(story.read_path, story.name, (_RETIRED,)) for story in increment.retires)
        return tuple(parts)

    def _epic_parts(self, epic: Epic, depth: int, parts: List[DrawnPart]) -> None:
        takes_column = [str(bool(epic.stories) or not epic.epics)] if self._with_slice else []
        parts.append(DrawnPart(epic.read_path, epic.name, (str(depth), epic.estimate or "", *takes_column)))
        for story in epic.stories:
            if self._with_slice and story.name not in self._sliced:
                continue
            parts.append(DrawnPart(story.read_path, story.name, (str(depth), story.story_type.value, *story.actors)))
        for child in epic.epics:
            self._epic_parts(child, depth + 1, parts)

    def shown(self) -> StoryMap:
        """A copy of the map holding only what its drawings show: every epic and story with its name, place, kind,
        actors, estimate and links, without their scenarios or prose. A drawing of an epic alone copies it into its
        format's nodes, and copying this repository's map with every scenario took 50 to 90 ms of each such drawing (card
        2f5349326f11)."""
        shown = StoryMap()
        shown.epics.refill([self._shown_epic(epic) for epic in self._map.epics])
        return shown

    def _shown_epic(self, epic: Epic) -> Epic:
        copy = Epic(epic.name, epic.sequential_order)
        copy.read_path, copy.estimate, copy.node_links = epic.read_path, epic.estimate or "", epic.node_links
        copy.epics = [self._shown_epic(child) for child in epic.epics]
        copy.stories = [self._shown_story(story) for story in epic.stories]
        return copy

    def _shown_story(self, story: Story) -> Story:
        copy = Story(story.name, story.sequential_order, story.story_type)
        copy.read_path, copy.actors, copy.node_links = story.read_path, list(story.actors), story.node_links
        return copy

    def part_at(self, path: str) -> StoryMap:
        """A story map of only the node at path, every node under it and the epics above it, without their scenarios or
        prose, which no drawing shows, sliced by every increment when it is drawn as a thin slice, each delivering those
        of its stories the part holds."""
        part, stories = StoryMap(), {}
        part.epics.refill(self._held(self._map.epics, path, stories))
        if self._with_slice:
            for increment in self._map.increments:
                copy = Increment(increment.name, increment.sequential_order, [stories[story.read_path] for story in increment.stories if story.read_path in stories])
                copy.retires = [stories[story.read_path] for story in increment.retires if story.read_path in stories]
                part.increments.append(copy)
        return part

    def _held(self, epics: List[Epic], path: str, stories: Dict[str, Story]) -> List[Epic]:
        """Of epics, those at path, under it or above it, each copied with what path keeps under it; each story copied
        kept in stories by its path."""
        return [copy for epic in epics if (copy := self._epic_held(epic, path, stories)) is not None]

    def _epic_held(self, epic: Epic, path: str, stories: Dict[str, Story]) -> Optional[Epic]:
        if not _in_line(epic.read_path, path):
            return None
        copy = Epic(epic.name, epic.sequential_order)
        copy.read_path, copy.estimate = epic.read_path, epic.estimate or ""
        copy.epics = self._held(epic.epics, path, stories)
        copy.stories = list(self._stories_held(epic, path, stories))
        return copy

    def _stories_held(self, epic: Epic, path: str, stories: Dict[str, Story]) -> Iterator[Story]:
        for story in epic.stories:
            if _in_line(story.read_path, path):
                copy = Story(story.name, story.sequential_order, story.story_type)
                copy.read_path, copy.actors = story.read_path, list(story.actors)
                stories[story.read_path] = copy
                yield copy


def _in_line(held: str, path: str) -> bool:
    """Whether held is path, the path of a node under it, or of one above it."""
    return held == path or held.startswith(path + "/") or path.startswith(held + "/")
