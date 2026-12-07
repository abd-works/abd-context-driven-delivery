"""StoryLink - a story, scenario, or step a screen shows."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional, Sequence, Union

from harness.graph.graph import Node
from harness.markdown.identity_mark import IDENTITY_SHAPE

from cdd_guidance.practices.stories.model.story_tree import StoryTree, WrittenStoryNodes, linked_node

# An association written as a markdown link: its key as the link's text, and the file and heading it is written at.
_WRITTEN_LINK = re.compile(r"^\[(?P<key>[^\]]+)\]\((?P<target>[^)\s]+)\)$")
# What separates a link target's file from the heading it names.
_HEADING_MARK = "#"
# What follows a step's scenario, its heading or its identity, in a link to the step: the step's place there, from 1.
_STEP_PLACE_MARK = "/step-"
_STEP_PLACE = re.compile(rf"^(?P<scenario>.+){re.escape(_STEP_PLACE_MARK)}(?P<place>[1-9][0-9]*)$")


class StoryLinkWithoutTarget(ValueError):  # id:cl-hvs6fs
    """A link to a story, a scenario or a step that names neither a file and heading nor the node's identity: a key
    alone, ``Story › Scenario``, or a markdown link to a file with no ``#heading``. No link between knowledge graph
    nodes is made by matching names, so such a link reaches no node and is refused, naming it."""

    def __init__(self, kind: str, written: str) -> None:
        super().__init__(
            f"The step link {written!r} names neither the identity the step carries nor its scenario, by a file and "
            f"heading or by an identity, and its place there: write it as a markdown link to the step's identity, "
            f"[key](#identity), or to its scenario and its place, [key](file#heading{_STEP_PLACE_MARK}1) or "
            f"[key](#identity{_STEP_PLACE_MARK}1)" if kind == "Step" else
            f"The {kind.lower()} link {written!r} names neither a file and heading nor an identity: write it as a "
            f"markdown link to the heading the {kind.lower()} is written at, [key](file#heading), or to its identity, "
            f"[key](#identity)"
        )
        self.kind = kind
        self.written = written


class StepPlaceOutOfRange(ValueError):  # id:cl-stp9lc
    """A link to a step whose place is past the last step of the scenario it names: it reaches no step, and is refused,
    naming it."""

    def __init__(self, written: str, steps: int) -> None:
        super().__init__(f"The step link {written!r} names a place past its scenario's last step: the scenario has {steps}")
        self.written = written


class StoryLink:  # id:cl-71g3kv
    """A story, scenario, or step a screen or a control serves.

    Once that Stories node is on the graph of the screen or control the link holds the node itself, so a story renamed
    after it is linked keeps its screens and the formats write its new name. Until then the link holds what the
    formats store: a markdown link whose text is the key (a story by its name, a scenario as ``Story › Scenario``, a
    step as ``Story › Scenario › Step``) and whose target is the file the story is written in with the heading of the
    story or scenario after ``#``, or, for a node no heading holds, ``#`` and the node's identity alone. A step has no
    heading of its own: its target is the identity it carries, else its scenario's target and then its place there,
    ``/step-2``. A link is followed
    to that heading, identity and place, never matched by its key or its words: one that names none is refused
    (*StoryLinkWithoutTarget*), and one whose place is past its scenario's last step (*StepPlaceOutOfRange*).
    """

    def __init__(self, kind: str, key: str = "", node: Optional[Node] = None) -> None:
        self.kind = kind
        self._key = key
        self.node = node
        # The file and heading the association was written with as a markdown link; none for one written by its key.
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
        text is the key and whose target names the file and heading the node is written at, or the node's identity.
        Anything else a format reads, a key alone or a link to a file with no heading, is refused
        (*StoryLinkWithoutTarget*)."""
        if not isinstance(shown, str):
            return cls(kind, node=shown)
        written = _WRITTEN_LINK.match(shown.strip())
        heading = written.group("target").partition(_HEADING_MARK)[2] if written is not None else ""
        if not heading or (kind == "Step" and _STEP_PLACE.match(heading) is None and not re.fullmatch(IDENTITY_SHAPE, written.group("target")[1:])):
            raise StoryLinkWithoutTarget(kind, shown)
        link = cls(kind, key=written.group("key").strip())
        link.target = written.group("target")
        return link

    @property
    def key(self) -> str:
        return StoryTree.key_of(self.node) if self.node is not None else self._key

    @property
    def identity(self) -> str:
        """The identity of the node the link names by its identity alone (``#st-4k2p9x``), a step's being its
        scenario's; empty for a link to a heading."""
        path, _mark, heading = self._headed_target.partition(_HEADING_MARK)
        return heading if not path and re.fullmatch(IDENTITY_SHAPE, heading) else ""

    @property
    def identity_target(self) -> str:
        """The step or node the link names by identity alone: its identity, with a step's place when it names its
        scenario's (``sc-4r82ex/step-2``); empty for a link through a file's heading."""
        if not self.identity:
            return ""
        return f"{self.identity}{_STEP_PLACE_MARK}{self._place}" if self._place else self.identity

    @property
    def _headed_target(self) -> str:
        """The target of the story or scenario the link names: its own, or a step's without its place."""
        placed = _STEP_PLACE.match(self.target) if self.kind == "Step" else None
        return placed.group("scenario") if placed is not None else self.target

    @property
    def _place(self) -> int:
        """The step's place in the scenario the link names, from 1; 0 for a link to a step by its own identity."""
        placed = _STEP_PLACE.match(self.target) if self.kind == "Step" else None
        return int(placed.group("place")) if placed is not None else 0

    @property
    def written(self) -> str:
        """The link as the formats write it: a markdown link to its target, the one it was read with, else the heading
        the node it holds is written at, else the node's identity. A link to a node with neither has nothing to write
        and is refused (*StoryLinkWithoutTarget*), since a key alone would reach no node when read back."""
        return f"[{self.key}]({self.target or self._target_of_node()})"

    def _target_of_node(self) -> str:
        """The heading the node is written at, else its identity; for a step, the identity it carries, else its
        scenario's heading or identity with the step's place there."""
        if self.kind == "Step" and self.node is not None and self.node.identity:
            return f"{_HEADING_MARK}{self.node.identity}"
        story_tree = StoryTree.of_graph(self.node.graph) if self.node is not None and self.node.practice is not None else None
        written = story_tree.written_nodes() if story_tree is not None else None
        headed = written.target_of(self.node) if written is not None else ""
        named = linked_node(self.node) if self.node is not None else None
        if not headed and named is not None and named.identity:
            headed = f"{_HEADING_MARK}{named.identity}"
        if not headed:
            raise StoryLinkWithoutTarget(self.kind, self.key)
        if self.kind != "Step":
            return headed
        place = written.place_of(self.node) if written is not None else named.steps.index(self.node) + 1
        return f"{headed}{_STEP_PLACE_MARK}{place}"

    def resolved_in(self, story_tree: Optional[StoryTree], written_in: Sequence[Path] = ()) -> Optional[Node]:
        """The node this link names in story_tree; the first node found is held from then on. The link's target names
        the node read from that file and heading, the target's path taken from each folder of written_in in turn, then
        from the folders the graph reads. A graph that reads no Stories (no story_tree) names none."""
        if self.node is None and story_tree is not None:
            self.node = self.found_in(story_tree.written_nodes(), written_in)
        return self.node

    def found_in(self, written: WrittenStoryNodes, written_in: Sequence[Path] = ()) -> Optional[Node]:
        """The node this link names, its target followed through written, the Stories nodes by the file each was read
        from, which a run of links shares: the node carrying its identity, else the node written at its heading; for a
        step, the step carrying its identity, else the step at its place in the scenario it names. A place past the scenario's last step is refused
        (*StepPlaceOutOfRange*)."""
        if self.kind == "Step" and not self._place:
            return written.node_with_identity("Step", self.identity)
        kind = "Scenario" if self.kind == "Step" else self.kind
        headed = (written.node_with_identity(kind, self.identity) if self.identity
                  else written.node_written_at(kind, self._headed_target, written_in))
        if self.kind != "Step" or headed is None:
            return headed
        steps = written.steps_of(headed)
        if self._place > len(steps):
            raise StepPlaceOutOfRange(self.written, len(steps))
        return steps[self._place - 1]
