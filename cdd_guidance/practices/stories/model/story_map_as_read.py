"""StoryMapAsRead. The story map a Stories file was read as, made to say what the map the knowledge graph built of the
file says once an edit was made on it, so every part the edit left alone keeps the lines it was read with."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Dict, List, Optional, Sequence

from cdd_guidance.practices.stories.model.story_map import Background, Epic, Example, Increment, Scenario, Step, Story, StoryMap, StoryNode

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_map import Examples


class StoryMapAsRead:  # id:cl-vriz4k
    """*StoryMapAsRead* is the map a file was read as (``read``), in the classes of the file's format, whose parts hold
    the lines they were read with: a scenarios document's lines, an outline's lines, a thin slice's increments. ``take``
    makes it say what an edited map says, the map the knowledge graph built of the same file and the Story UI or an
    agent then edited: each part of the edited map is matched to the part read as it, by identity, else by name, else
    by its place among parts the edit renamed; a matched part takes what the edited one says and keeps its read lines,
    a part with no match is copied into the format's classes, and a part read that the edited map no longer holds is
    dropped. Rendering the map then writes each part the edit did not change as it was read."""

    def __init__(self, read: StoryMap) -> None:
        self.read = read
        # The part read that each edited story was matched to, by the edited story's id, which an increment delivers.
        self._stories: Dict[int, Story] = {}

    def take(self, edited: StoryMap) -> StoryMap:
        """The map read, saying what edited says; answers it."""
        read = self.read
        # The knowledge graph keeps no node for the lines above a map's first epic, so the map it built says nothing
        # there until an edit gives it a description.
        if edited.description_text:
            read.description_text = edited.description_text
        read.epics = self._parts(read.epics, edited.epics, lambda part: read.epic_class.copy_of(part), self._epic)
        read.increments = self._parts(read.increments, edited.increments, lambda part: read.increment_class.copy_of(part), self._increment)
        self._declared_examples(read.examples, edited.examples)
        return read

    def _parts(self, held: Sequence[StoryNode], edited: Sequence[StoryNode], copied: Callable, taken: Callable) -> List[StoryNode]:
        """Each part of edited as the part of held matched to it, saying what it says (taken), else copied."""
        free = list(held)
        kept = []
        for place, part in enumerate(edited):
            match = self._match(part, free, place, held, edited)
            if match is None:
                kept.append(self._copied(part, copied))
                continue
            free.remove(match)
            taken(match, part)
            kept.append(match)
        return kept

    def _copied(self, part: StoryNode, copied: Callable) -> StoryNode:
        made = copied(part)
        if isinstance(part, Story):
            self._stories[id(part)] = made
        return made

    def _match(self, part: StoryNode, free: List[StoryNode], place: int, held: Sequence[StoryNode], edited: Sequence[StoryNode]) -> Optional[StoryNode]:
        """The free part read as part: the one carrying its identity, else its name, else the one at its place whose own
        name the edited parts no longer hold, as a part renamed is."""
        if part.identity:
            found = next((each for each in free if each.identity == part.identity), None)
            if found is not None:
                return found
        said = _said(part)
        found = next((each for each in free if _said(each) == said), None)
        if found is not None:
            return found
        at_place = held[place] if place < len(held) else None
        still_said = {_said(each) for each in edited}
        return at_place if at_place in free and _said(at_place) not in still_said else None

    def _epic(self, read: Epic, edited: Epic) -> None:
        self._node(read, edited)
        read.estimate = edited.estimate
        read.epics = self._parts(read.epics, edited.epics, lambda part: type(read).copy_of(part), self._epic)
        read.stories = self._parts(read.stories, edited.stories, lambda part: type(read).story_class.copy_of(part), self._story)
        self._declared_examples(read.examples, edited.examples)

    def _story(self, read: Story, edited: Story) -> None:
        self._node(read, edited)
        self._stories[id(edited)] = read
        read.story_type, read.actors = edited.story_type, list(edited.actors)
        read.notes, read.front_matter = edited.notes, edited.front_matter
        read.backgrounds = self._parts(read.backgrounds, edited.backgrounds, lambda part: type(read).background_class.copy_of(part), self._background)
        read.scenarios = self._parts(read.scenarios, edited.scenarios, lambda part: type(read).scenario_class.copy_of(part), self._scenario)

    def _scenario(self, read: Scenario, edited: Scenario) -> None:
        self._node(read, edited)
        read.is_outline = edited.is_outline
        read.backgrounds = self._parts(read.backgrounds, edited.backgrounds, lambda part: type(read).background_class.copy_of(part), self._background)
        read.steps = self._parts(read.steps, edited.steps, lambda part: type(read).step_class.copy_of(part), self._step)
        self._examples(read.examples, edited.examples)

    def _background(self, read: Background, edited: Background) -> None:
        self._node(read, edited)
        read.steps = self._parts(read.steps, edited.steps, lambda part: type(read).step_class.copy_of(part), self._step)
        self._examples(read.examples, edited.examples)

    def _step(self, read: Step, edited: Step) -> None:
        read.identity, read.sequential_order = edited.identity, edited.sequential_order
        if (read.keyword, read.text) != (edited.keyword, edited.text):
            read.name, read.text, read.keyword = edited.name, edited.text, edited.keyword
        read.ands = self._parts(read.ands, edited.ands, lambda part: type(read).copy_of(part), self._step)

    def _increment(self, read: Increment, edited: Increment) -> None:
        self._node(read, edited)
        read.outcome, read.slicing_notes, read.decision_prompt = edited.outcome, edited.slicing_notes, edited.decision_prompt
        read.stories = [self._stories.get(id(story), story) for story in edited.stories]

    def _node(self, read: StoryNode, edited: StoryNode) -> None:
        read.name, read.identity, read.description_text = edited.name, edited.identity, edited.description_text

    def _declared_examples(self, read: Examples, edited: Examples) -> None:
        """read, the example rows a map or an epic declares, such as a scenarios file's ``## Examples`` tables, holding
        those edited holds; kept as read when edited holds none. The knowledge graph keeps such a row under each
        scenario that uses it, not under the map or epic that declares it, so the map shown from the graph holds none of
        them, and taking that as every row removed would drop the file's tables."""
        if len(edited):
            self._examples(read, edited)

    def _examples(self, read: Examples, edited: Examples) -> None:
        """read holding the examples edited holds: each matched one renamed and given the cells edited gives it, each
        read one no longer held taken off its scope, and each new one added."""
        held = list(read.values())
        matched = self._parts(held, list(edited.values()), lambda part: part.clone(), self._example)
        for gone in (example for example in held if not any(example is kept for kept in matched)):
            read.drop(gone)
            gone.parent = None
        for example in matched:
            if not any(example is each for each in read.values()):
                read[example.name] = example

    def _example(self, read: Example, edited: Example) -> None:
        read.identity = edited.identity
        if read.name != edited.name:
            read.scope.examples.rename(read, edited.name)
        if read.row != edited.row and isinstance(edited.value, dict):
            read.value = dict(edited.value)


def _said(part: StoryNode) -> object:
    """What a part says that names it among its siblings: a step its keyword and text, any other part its name."""
    return (part.keyword, part.text) if isinstance(part, Step) else part.name
