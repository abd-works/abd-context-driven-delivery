"""StoryLink - a story, scenario, or step a screen shows."""

from __future__ import annotations

import re
from typing import Optional, Union

from harness.graph.graph import Node

from cdd_guidance.practices.stories.model.story_tree import StoryTree

# An association written as a markdown link: its key as the link's text, and the path of the node it names after ``#``.
_WRITTEN_LINK = re.compile(r"^\[(?P<key>[^\]]+)\]\(#(?P<path>[^)\s#]+)\)$")
# What ends a step's path: its place in its scenario, from 1.
_STEP_PLACE = re.compile(r"^(?P<scenario>.+)/step-(?P<place>[1-9][0-9]*)$")
# What a link's path holds below its story, for each kind of link, as a refusal shows it.
_PATH_BELOW_STORY = {"Story": "", "Scenario": "/scenario", "Step": "/scenario/step-1"}


class StoryLinkWithoutTarget(ValueError):  # id:cl-hvs6fs
    """A link to a story, a scenario or a step that names no path: a key alone, ``Story › Scenario``, or a markdown link
    to a file and a heading. No link between knowledge graph nodes is made by matching names or headings, so such a
    link reaches no node and is refused, naming it."""

    def __init__(self, kind: str, written: str) -> None:
        super().__init__(
            f"The {kind.lower()} link {written!r} names no path: write it as a markdown link to the {kind.lower()}'s "
            f"path, [key](#epic/story{_PATH_BELOW_STORY[kind]})"
        )
        self.kind = kind
        self.written = written


class StepPlaceOutOfRange(ValueError):  # id:cl-stp9lc
    """A link to a step whose place is past the last step of the scenario its path names: it reaches no step, and is
    refused, naming it."""

    def __init__(self, written: str, steps: int) -> None:
        super().__init__(f"The step link {written!r} names a place past its scenario's last step: the scenario has {steps}")
        self.written = written


class StoryLink:  # id:cl-71g3kv
    """A story, scenario, or step a screen or a control serves.

    Once that Stories node is on the graph of the screen or control the link holds the node itself, so a story renamed
    after it is linked keeps its screens and the formats write its new path. Until then the link holds what the formats
    store: a markdown link whose text is the key (a story by its name, a scenario as ``Story › Scenario``, a step as
    ``Story › Scenario › Step``) and whose target is ``#`` and the node's path (``Node.path``), a step's ending with its
    place in its scenario, ``/step-2``. A link is followed to that exact path, never matched by its key or its words: one
    that names no path is refused (*StoryLinkWithoutTarget*), and one whose place is past its scenario's last step
    (*StepPlaceOutOfRange*).
    """

    def __init__(self, kind: str, key: str = "", node: Optional[Node] = None) -> None:
        self.kind = kind
        self._key = key
        self.node = node
        # The path the association was written with; none for a link made from a node.
        self.target = ""
        # Where the screen is while it shows this step: the settings that place it, such as the page or an open sheet,
        # for the step group that ends on the step; an empty state keeps the screen as it opens. None for a link that
        # keeps no state, whose step group shows the state of the group before it.
        self.state: Optional[dict] = None
        # The state of each example row of an outline that differs from the step's own, by the row's name, such as the
        # row whose refusal opens an error page.
        self.example_states: dict = {}

    @property
    def keeps_state(self) -> bool:
        """Whether the link keeps a state for the step, or for any example row of it."""
        return self.state is not None or bool(self.example_states)

    def state_record(self) -> dict:
        """The link as the formats write a step with a state: ``{"step": key, "state": {...}, "examples": {...}}``,
        each part only when it keeps one."""
        record: dict = {"step": self.written}
        if self.state is not None:
            record["state"] = dict(self.state)
        if self.example_states:
            record["examples"] = {row: dict(state) for row, state in self.example_states.items()}
        return record

    @classmethod
    def from_shown(cls, kind: str, shown: Union[Node, str]) -> "StoryLink":
        """A link to the Stories node a screen or control serves, or to what a format read for it: a markdown link whose
        text is the key and whose target is ``#`` and the node's path. Anything else a format reads, a key alone or a
        link to a file's heading, is refused (*StoryLinkWithoutTarget*)."""
        if not isinstance(shown, str):
            return cls(kind, node=shown)
        written = _WRITTEN_LINK.match(shown.strip())
        if written is None:
            raise StoryLinkWithoutTarget(kind, shown)
        link = cls(kind, key=written.group("key").strip())
        link.target = written.group("path")
        return link

    @property
    def key(self) -> str:
        return StoryTree.key_of(self.node) if self.node is not None else self._key

    @property
    def path(self) -> str:
        """The path of the node the link names: the one it was read with, else the path of the node it holds."""
        return self.target or (self.node.path if self.node is not None else "")

    @property
    def written(self) -> str:
        """The link as the formats write it: a markdown link to the path of the node it names."""
        return f"[{self.key}](#{self.path})"

    def resolved_in(self, story_tree: Optional[StoryTree]) -> Optional[Node]:
        """The node this link names in story_tree; the first node found is held from then on. A graph that reads no
        Stories (no story_tree) names none."""
        if self.node is None and story_tree is not None:
            self.node = self.found_in(story_tree)
        return self.node

    def found_in(self, story_tree: StoryTree) -> Optional[Node]:
        """The node of this link's kind at its exact path in story_tree; none when no node is there. A step whose
        scenario is there but whose place is past the scenario's last step is refused (*StepPlaceOutOfRange*)."""
        found = story_tree.linked_at(self.kind, self.path)
        placed = _STEP_PLACE.match(self.path) if found is None and self.kind == "Step" else None
        scenario = story_tree.linked_at("Scenario", placed.group("scenario")) if placed is not None else None
        steps = story_tree.written_steps(scenario) if scenario is not None else []
        if scenario is not None and int(placed.group("place")) > len(steps):
            raise StepPlaceOutOfRange(self.written, len(steps))
        return found
