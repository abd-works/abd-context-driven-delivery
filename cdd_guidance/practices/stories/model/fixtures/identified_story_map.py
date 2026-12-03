"""The round-trip story map with an identity on every part a format writes (epics, stories, backgrounds, scenarios,
steps, examples and increments), and the identities a map read back carries, so each format's spec checks that every
part it writes keeps the identity it was given."""

from __future__ import annotations

from typing import List, Tuple

from cdd_guidance.practices.stories.model.fixtures.round_trip_story_map import round_trip_story_map
from cdd_guidance.practices.stories.model.story_map import Increment, StoryMap, StoryNode


def identified_story_map(story_map: StoryMap | None = None) -> StoryMap:
    """The round-trip map, built into story_map or a plain StoryMap, with an example under its scenario, an increment
    delivering its first story, and an identity on every part, numbered in the order ``identities`` lists them."""
    story_map = round_trip_story_map(story_map)
    scenario = story_map.epics[0].epics[0].stories[0].scenarios[0]
    scenario.examples["due bill"] = {"amount": "40"}
    story_map.increments.append(Increment("Pay First", 1, [story_map.epics[0].stories[0]]))
    for number, (_, part) in enumerate(_parts(story_map), start=1):
        part.identity = f"{part.semantic_type()[:2].lower()}-{number:06d}"
    return story_map


def identities(story_map: StoryMap) -> List[Tuple[str, str]]:
    """Each part a format writes as (its name, its identity), epics before their stories, a story's backgrounds and
    scenarios before their steps and examples, and the increments last."""
    return [(name, part.identity) for name, part in _parts(story_map)]


def drawn_identities(story_map: StoryMap) -> List[Tuple[str, str]]:
    """Each epic and story as (its name, its identity), in the order ``identities`` lists them: the parts a drawn story
    map draws, which leaves scenarios to the story files."""
    return [(name, part.identity) for name, part in _parts(story_map) if part.semantic_type() in ("Epic", "Story")]


def _parts(story_map: StoryMap) -> List[Tuple[str, StoryNode]]:
    parts: List[Tuple[str, StoryNode]] = []
    for epic in story_map.epics:
        parts.extend(_epic_parts(epic))
    parts.extend((increment.name, increment) for increment in story_map.increments)
    return parts


def _epic_parts(epic) -> List[Tuple[str, StoryNode]]:
    parts: List[Tuple[str, StoryNode]] = [(epic.name, epic)]
    for story in epic.stories:
        parts.append((story.name, story))
        for held in [*story.backgrounds, *story.scenarios]:
            parts.append((held.name, held))
            parts.extend((step.text, step) for step in held.steps)
            parts.extend((name, example) for name, example in held.examples.items())
    for child in epic.epics:
        parts.extend(_epic_parts(child))
    return parts
